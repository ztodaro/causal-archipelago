"""B2 on Gaia DR4: re-sieve of the 221 GOLD stars.

Rule: notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md sections 1-3 and 5,
B2 in DR4-FREEZE-SPEC.md, and the forecast in B2-B4-RESULTS.md.

Actions come from the stamped solar-siblings/e8_sieve.py (phase_space,
actions and its window constants). Its SHA-256 is checked before use.
The radial velocity is GALAH's, as frozen. DR4 supplies position,
parallax and proper motion only.

Usage
  python b2_dr4_score.py targets  REPO GALAH_CSV OUTDIR
      writes OUTDIR/b2_targets.csv (the 221 stars and their E8 values)
  python b2_dr4_score.py rehearse REPO GALAH_CSV OUTDIR
      feeds the E8 table's own astrometry through the scoring path as if
      it were a DR4 pull; must give 221 of 221 inside
  python b2_dr4_score.py score    REPO OUTDIR PULLDIR
      reads the raw DR4 pulls in PULLDIR and scores once
"""
import csv, hashlib, importlib.util, json, math, sys
from pathlib import Path

import numpy as np

E8_SIEVE_SHA = '36f2c90e552f0ce47b81b19d72bd29caa4bed5121ab56791944e482493271fcc'
E8_CAND_SHA = 'c521571cecc763b1426262ada4b6b63ff56d651295fa37ac8a29c1cc059c5790'
GALAH_SHA = '5b50329e6e5dd3ff36d2f7535cea520000928caf67ee09d51deee16cbe135da4'
CONE_ARCSEC = 2.0        # run spec section 2, blank-identifier stars
PLX_TOL = 0.20           # run spec section 2
FORECAST = (218, 221)    # B2-B4-RESULTS.md
ALARM_BELOW = 215        # B2-B4-RESULTS.md


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_sieve(repo):
    p = Path(repo) / 'solar-siblings' / 'e8_sieve.py'
    assert sha(p) == E8_SIEVE_SHA, 'e8_sieve.py is not the stamped file'
    spec = importlib.util.spec_from_file_location('e8_sieve_stamped', p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def inside_window(sv, ra, dec, plx, pmra, pmdec, rv):
    """Tier-2 window exactly as e8_sieve.run_galah applies it."""
    a = [np.array([float(x)]) for x in (ra, dec, plx, pmra, pmdec, rv)]
    pos, vel = sv.phase_space(*a)
    R, Lz, Jr, Jz = sv.actions(pos, vel)
    ok = (abs(Lz[0] - sv.LZ_SUN) <= sv.LZ_WIN) and (Jz[0] <= sv.JZ_MAX) and (Jr[0] <= sv.JR_MAX)
    return bool(ok), float(Lz[0]), float(Jr[0]), float(Jz[0])


def build_targets(repo, galah_csv):
    cand = Path(repo) / 'solar-siblings' / 'e8_candidates.csv'
    assert sha(cand) == E8_CAND_SHA, 'e8_candidates.csv is not the stamped file'
    assert sha(galah_csv) == GALAH_SHA, 'e8_galah_abund.csv does not match its provenance hash'
    gold = [(r['survey_id'].strip(), r['source_id'].strip())
            for r in csv.DictReader(open(cand)) if r['tier'].strip() == 'GOLD']
    want = {g[0] for g in gold}
    rows = {}
    for r in csv.DictReader(open(galah_csv)):
        ob = r['sobject_id'].strip()
        if ob in want and ob not in rows:
            rows[ob] = r
    out = []
    for ob, dr3 in gold:        # join on the GALAH observation id (B2-B4-SPEC Amendment 1)
        r = rows[ob]
        assert r['gaiadr3_source_id'].strip() == dr3, (ob, dr3)
        out.append(dict(sobject_id=ob, gaiadr3_source_id=dr3,
                        e8_ra=r['ra'], e8_dec=r['dec'], e8_parallax=r['parallax'],
                        e8_pmra=r['pmra'], e8_pmdec=r['pmdec'], rv_galah=r['rv_galah']))
    assert len(out) == 221 and len({t['sobject_id'] for t in out}) == 221
    return out


def write_csv(path, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def null(x):
    return x is None or str(x).strip() == '' or str(x).strip().lower() in ('null', 'nan')


def truthy(x):
    return str(x).strip().lower() in ('true', 't', '1')


def angsep_arcsec(ra1, dec1, ra2, dec2):
    a1, d1, a2, d2 = map(math.radians, (ra1, dec1, ra2, dec2))
    h = math.sin((d2 - d1) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((a2 - a1) / 2) ** 2
    return math.degrees(2 * math.asin(min(1.0, math.sqrt(h)))) * 3600.0


def score(sv, targets, neighbourhood, cone_rows, source_rows, flag_rows):
    """Apply the identity rule, the window and the binary screen. Pure function of its inputs."""
    nb = {}
    for r in neighbourhood:
        if truthy(r['probable_match']):
            nb.setdefault(r['dr3_source_id'].strip(), []).append(r['source_id'].strip())
    src = {r['source_id'].strip(): r for r in source_rows}
    flg = {r['source_id'].strip(): r for r in flag_rows}
    per = []
    for t in targets:
        rec = dict(sobject_id=t['sobject_id'], gaiadr3_source_id=t['gaiadr3_source_id'],
                   identity_route='', dr4_source_id='', status='', inside='', Lz='', Jr='', Jz='',
                   non_single_star='', flagged_binary='', n_candidates='')
        if t['gaiadr3_source_id']:
            rec['identity_route'] = 'dr3_neighbourhood'
            m = nb.get(t['gaiadr3_source_id'], [])
            rec['n_candidates'] = len(m)
            dr4 = m[0] if len(m) == 1 else None
        else:
            rec['identity_route'] = 'positional'
            ok = []
            for c in cone_rows.get(t['sobject_id'], []):
                if null(c['parallax']):
                    continue
                sep = angsep_arcsec(float(t['e8_ra']), float(t['e8_dec']), float(c['ra']), float(c['dec']))
                if sep <= CONE_ARCSEC and abs(float(c['parallax']) - float(t['e8_parallax'])) <= PLX_TOL * abs(float(t['e8_parallax'])):
                    ok.append(c['source_id'].strip())
            rec['n_candidates'] = len(ok)
            dr4 = ok[0] if len(ok) == 1 else None
        if dr4 is None:
            rec['status'] = 'unmatched'
            per.append(rec)
            continue
        rec['dr4_source_id'] = dr4
        g = src.get(dr4)
        if g is None:
            rec['status'] = 'unmatched'       # counterpart named but absent from gaia_source
            per.append(rec)
            continue
        f = flg.get(dr4)
        nss = None if (f is None or null(f.get('non_single_star'))) else int(float(f['non_single_star']))
        rec['non_single_star'] = '' if nss is None else nss
        rec['flagged_binary'] = bool(nss is not None and nss != 0)
        if any(null(g[k]) for k in ('ra', 'dec', 'parallax', 'pmra', 'pmdec')):
            rec['status'] = 'no_single_star_astrometry'
            per.append(rec)
            continue
        if float(g['parallax']) <= 0:
            rec['status'] = 'scored'
            rec['inside'] = False             # e8_sieve needs parallax > 0 for Tier 2
            per.append(rec)
            continue
        ok, Lz, Jr, Jz = inside_window(sv, g['ra'], g['dec'], g['parallax'], g['pmra'], g['pmdec'], t['rv_galah'])
        rec.update(status='scored', inside=ok, Lz=round(Lz, 2), Jr=round(Jr, 3), Jz=round(Jz, 3))
        per.append(rec)
    n = len(per)
    scored = [p for p in per if p['status'] == 'scored']
    ins = [p for p in scored if p['inside'] is True]
    summary = dict(
        n_targets=n,
        n_matched_with_astrometry=len(scored),
        n_unmatched=sum(p['status'] == 'unmatched' for p in per),
        n_no_single_star_astrometry=sum(p['status'] == 'no_single_star_astrometry' for p in per),
        n_inside_window=len(ins),
        n_outside_window=len(scored) - len(ins),
        forecast_interval=list(FORECAST), alarm_below=ALARM_BELOW,
        inside_forecast=bool(FORECAST[0] <= len(ins) <= FORECAST[1]),
        below_alarm=bool(len(ins) < ALARM_BELOW),
        n_flagged_binary_all=sum(p['flagged_binary'] is True for p in per),
        n_inside_and_not_flagged=sum(1 for p in ins if p['flagged_binary'] is not True),
        n_inside_with_null_flag=sum(1 for p in ins if p['non_single_star'] == ''),
        by_route={k: dict(n=sum(p['identity_route'] == k for p in per),
                          matched=sum(p['identity_route'] == k and p['status'] != 'unmatched' for p in per),
                          inside=sum(p['identity_route'] == k and p['inside'] is True for p in per))
                  for k in ('dr3_neighbourhood', 'positional')},
    )
    return summary, per


def read_csv(path):
    return list(csv.DictReader(open(path, newline='')))


def main():
    mode, repo = sys.argv[1], sys.argv[2]
    sv = load_sieve(repo)
    me = sha(__file__)
    if mode in ('targets', 'rehearse'):
        galah_csv, out = sys.argv[3], Path(sys.argv[4])
        out.mkdir(parents=True, exist_ok=True)
        targets = build_targets(repo, galah_csv)
        write_csv(out / 'b2_targets.csv', targets)
        if mode == 'targets':
            print('targets written:', len(targets), 'blank DR3 ids:', sum(1 for t in targets if not t['gaiadr3_source_id']))
            return
        # Stand-in pull: each star's own E8 astrometry, under a made-up DR4 identifier.
        nbh, cone, srcs, flgs = [], {}, [], []
        for i, t in enumerate(targets):
            fake = str(900000000000000000 + i)
            row = dict(source_id=fake, ra=t['e8_ra'], dec=t['e8_dec'], parallax=t['e8_parallax'],
                       pmra=t['e8_pmra'], pmdec=t['e8_pmdec'])
            srcs.append(row)
            flgs.append(dict(source_id=fake, non_single_star='0'))
            if t['gaiadr3_source_id']:
                nbh.append(dict(dr3_source_id=t['gaiadr3_source_id'], source_id=fake, probable_match='true'))
            else:
                cone[t['sobject_id']] = [row]
        summary, per = score(sv, targets, nbh, cone, srcs, flgs)
        # Planted faults: the path must notice each one.
        t0 = next(t for t in targets if t['gaiadr3_source_id'])
        nbh2 = nbh + [dict(dr3_source_id=t0['gaiadr3_source_id'], source_id='1', probable_match='true')]
        s2, _ = score(sv, targets, nbh2, cone, srcs, flgs)
        srcs3 = [dict(r, parallax='') if i == 5 else r for i, r in enumerate(srcs)]
        s3, _ = score(sv, targets, nbh, cone, srcs3, flgs)
        srcs4 = [dict(r, pmra=str(float(r['pmra']) + 400.0)) if i == 7 else r for i, r in enumerate(srcs)]
        s4, _ = score(sv, targets, nbh, cone, srcs4, flgs)
        flgs5 = [dict(r, non_single_star='2') if i == 9 else r for i, r in enumerate(flgs)]
        s5, _ = score(sv, targets, nbh, cone, srcs, flgs5)
        res = dict(script_sha256=me, mode='rehearsal on the E8 table astrometry', summary=summary,
                   planted=dict(ambiguous_identity_unmatched=s2['n_unmatched'],
                                null_parallax_no_astrometry=s3['n_no_single_star_astrometry'],
                                shifted_pm_inside=s4['n_inside_window'],
                                one_flag_set_inside_not_flagged=s5['n_inside_and_not_flagged']))
        res['passes'] = bool(summary['n_inside_window'] == 221 and s2['n_unmatched'] == 1
                             and s3['n_no_single_star_astrometry'] == 1 and s4['n_inside_window'] == 220
                             and s5['n_inside_and_not_flagged'] == 220)
        (out / 'b2_rehearsal.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    if mode == 'score':
        out, pull = Path(sys.argv[3]), Path(sys.argv[4])
        targets = read_csv(out / 'b2_targets.csv')
        nbh = read_csv(pull / '01_dr3_neighbourhood.csv')
        cone = {}
        for p in sorted(pull.glob('02_cone_*.csv')):
            cone[p.stem.replace('02_cone_', '')] = read_csv(p)
        srcs = read_csv(pull / '03_gaia_source.csv')
        for rows in cone.values():
            srcs.extend(rows)
        flgs = read_csv(pull / '04_all_source_flags.csv')
        summary, per = score(sv, targets, nbh, cone, srcs, flgs)
        write_csv(out / 'b2_dr4_per_star.csv', per)
        res = dict(script_sha256=me, mode='DR4', summary=summary)
        (out / 'b2_dr4_result.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    raise SystemExit('unknown mode')


if __name__ == '__main__':
    main()
