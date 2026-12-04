"""B1 on Gaia DR4: radial velocities of the 22 R3 candidates against the
Crius 227 anchor prediction, with a chance rate from field stars.

Rule: notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md sections 1-3 and 6, and B1
in DR4-FREEZE-SPEC.md (with Amendment 4's caveat on the chance sample).

Decisions fixed in this script before any DR4 row is pulled
(the run spec leaves them open):
  * Field-star selection uses DR3 only: angular separation <= 10 deg,
    |parallax - parallax_c| <= 0.2 parallax_c, |bp_rp - bp_rp_c| <= 0.2 mag,
    radial_velocity not null. Bounds are inclusive.
  * Excluded from every field sample: the 22 candidates and the Crius 227
    members of the Moranta table (which are the 13 anchors).
  * Predicted velocity and tangential residual are computed exactly as the
    stamped predict_rv.py does, with astropy, from DR3 values.
  * The cut is the largest stamped rv_free_tangential_residual_kms among
    the 22 candidates. Conditional = residual <= cut.
  * "Consistent", for a candidate and for a field star alike: matched by
    the identity rule, DR4 radial_velocity not null, not a DR4-flagged
    binary (non-null non_single_star != 0), and |RV_DR4 - predicted| < 3.0.
    Anything else counts as not consistent and stays in the denominator.
  * p for a candidate = consistent / all of its conditional field stars.
    With fewer than 20, p is the pooled conditional rate: consistent /
    all, over the union of conditional field stars, each star once.
  * The count's chance distribution is Poisson-binomial over the 22 p.
    q95 = smallest k with CDF(k) >= 0.95; q05 = smallest k with CDF(k) >= 0.05.
    Tier: ABOVE if count > q95, BELOW if count < q05, else WITHIN.
  * The unconditional rate (residual > cut) is computed the same way and
    reported, not scored.

Usage
  python b1_dr4.py dr3pull   REPO OUTDIR      DR3 rows for candidates and field cones
  python b1_dr4.py prepare   REPO OUTDIR      field table + rehearsal on DR3 velocities
  python b1_dr4.py dr4pull   REPO OUTDIR      DR4 identity, gaia_source, flags
  python b1_dr4.py score     REPO OUTDIR      one scored run
"""
import csv, hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

PRED_SHA = 'd51ceb1240bea501411e7c2bac6e94e37e159c6871a6e77c60ce22bcf8192bc5'
PROV_SHA = '64576ac5c252623d4bbce029e81b6dc6c1a03c276f4b4c3ca28fcb07b252a93a'
MORANTA = '/mnt/user-data/uploads/projects/causal-archipelago/m3-pathfinder/vetting/data/catalog-updates/raw/moranta_table1.csv'
TAP = 'https://gea.esac.esa.int/tap-server/tap/sync'
CONE_DEG, PLX_TOL, COLOR_TOL = 10.0, 0.20, 0.2
CONSISTENT_KMS = 3.0
MIN_FIELD = 20


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def rcsv(p):
    return list(csv.DictReader(open(p, newline='')))


def wcsv(p, rows):
    with open(p, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def null(x):
    return x is None or str(x).strip() == '' or str(x).strip().lower() in ('null', 'nan')


def tap(out, adql, tries=5):
    out = Path(out)
    for k in range(tries):
        stamp = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        r = subprocess.run(['curl', '-sS', '-m', '300', '-o', str(out), '-w', '%{http_code}', TAP,
                            '--data-urlencode', 'REQUEST=doQuery', '--data-urlencode', 'LANG=ADQL',
                            '--data-urlencode', 'FORMAT=csv', '--data-urlencode', 'QUERY=' + adql],
                           capture_output=True, text=True)
        if r.stdout.strip() == '200':
            Path(str(out) + '.adql').write_text(adql + '\n')
            Path(str(out) + '.time').write_text(stamp + ' ' + TAP + '\n')
            print(f'{out.name}: {sum(1 for _ in open(out)) - 1} rows, sent {stamp}', flush=True)
            return
        print(f'{out.name}: HTTP {r.stdout.strip()} {r.stderr.strip()[:100]} (try {k + 1})', flush=True)
        time.sleep(30)
    raise SystemExit('pull failed: ' + out.name)


def stamped(repo):
    p = Path(repo) / 'notes/novelty-search'
    assert sha(p / 'r3-predictions.csv') == PRED_SHA
    assert sha(p / 'r3-prediction-provenance.json') == PROV_SHA
    cands = rcsv(p / 'r3-predictions.csv')
    prov = json.loads((p / 'r3-prediction-provenance.json').read_text())
    return cands, np.array(prov['mean_uvw_kms']), set(prov['anchor_ids'])


def excluded(cands, anchors):
    crius = {r['Gaia'].strip() for r in rcsv(MORANTA) if r['Crius'].strip() == '227'}
    return {c['source_id'] for c in cands} | anchors | crius, crius


def pred_and_resid(rows, centroid):
    """predicted_rv and rv_free_tangential_residual_kms, as predict_rv.py computes them."""
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    f = lambda k: np.array([float(r[k]) for r in rows])
    c = SkyCoord(ra=f('ra') * u.deg, dec=f('dec') * u.deg, distance=1000 / f('parallax') * u.pc,
                 pm_ra_cosdec=f('pmra') * u.mas / u.yr, pm_dec=f('pmdec') * u.mas / u.yr,
                 radial_velocity=np.zeros(len(rows)) * u.km / u.s).galactic
    n = c.cartesian.xyz.to_value(u.pc).T
    n = n / np.linalg.norm(n, axis=1)[:, None]
    pred = n @ centroid
    tan = c.velocity.d_xyz.to_value(u.km / u.s).T
    resid = np.linalg.norm(tan - (centroid - pred[:, None] * n), axis=1)
    return pred, resid


def angsep(ra1, dec1, ra2, dec2):
    a1, d1, a2, d2 = map(np.radians, (ra1, dec1, ra2, dec2))
    h = np.sin((d2 - d1) / 2) ** 2 + np.cos(d1) * np.cos(d2) * np.sin((a2 - a1) / 2) ** 2
    return np.degrees(2 * np.arcsin(np.minimum(1.0, np.sqrt(h))))


def pb_pmf(ps):
    pmf = np.zeros(len(ps) + 1)
    pmf[0] = 1.0
    for p in ps:
        pmf[1:] = pmf[1:] * (1 - p) + pmf[:-1] * p
        pmf[0] *= (1 - p)
    return pmf


def tier(count, ps):
    pmf = pb_pmf(ps)
    cdf = np.cumsum(pmf)
    q95 = int(np.argmax(cdf >= 0.95 - 1e-12))
    q05 = int(np.argmax(cdf >= 0.05 - 1e-12))
    t = 'ABOVE' if count > q95 else 'BELOW' if count < q05 else 'WITHIN'
    return dict(tier=t, count=int(count), expected=round(float(np.sum(ps)), 3), q05=q05, q95=q95,
                p_at_least=round(float(pmf[count:].sum()), 6), p_at_most=round(float(pmf[:count + 1].sum()), 6))


def chance(cands, field, consistent, which):
    """Per-candidate p from its own field stars, else the pooled rate."""
    members = {}
    for r in field:
        if r[which] == '1':
            members.setdefault(r['candidate'], set()).add(r['source_id'])
    union = set().union(*members.values()) if members else set()
    pooled_n = len(union)
    pooled_k = sum(1 for s in union if consistent.get(s, False))
    pooled = pooled_k / pooled_n if pooled_n else float('nan')
    per = []
    for c in cands:
        m = members.get(c['source_id'], set())
        k = sum(1 for s in m if consistent.get(s, False))
        own = len(m) >= MIN_FIELD
        per.append(dict(candidate=c['source_id'], n_field=len(m), k_consistent=k,
                        p=(k / len(m)) if own else pooled, source='own' if own else 'pooled'))
    return per, dict(pooled_n=pooled_n, pooled_k=pooled_k, pooled_rate=pooled)


def main():
    mode, repo, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    cands, centroid, anchors = stamped(repo)
    excl, crius = excluded(cands, anchors)
    d3 = out / 'dr3'
    d4 = out / 'dr4'
    if mode == 'dr3pull':
        d3.mkdir(exist_ok=True)
        cols = 'source_id, ra, dec, parallax, pmra, pmdec, radial_velocity, radial_velocity_error, bp_rp, phot_g_mean_mag'
        tap(d3 / '00_candidates_dr3.csv', f'SELECT {cols} FROM gaiadr3.gaia_source WHERE source_id IN (' +
            ','.join(c['source_id'] for c in cands) + ')')
        for c in cands:
            plx, col = float(c['parallax']), float(c['bp_rp'])
            tap(d3 / f"01_field_{c['source_id']}.csv",
                f"SELECT {cols} FROM gaiadr3.gaia_source WHERE 1 = CONTAINS(POINT('ICRS', ra, dec), "
                f"CIRCLE('ICRS', {c['ra']}, {c['dec']}, {CONE_DEG})) "
                f"AND parallax BETWEEN {plx * (1 - PLX_TOL)!r} AND {plx * (1 + PLX_TOL)!r} "
                f"AND bp_rp BETWEEN {col - COLOR_TOL!r} AND {col + COLOR_TOL!r} "
                f"AND radial_velocity IS NOT NULL")
        return
    if mode == 'prepare':
        assert len(crius) == 13 and crius == anchors, 'Moranta Crius 227 members differ from the anchors'
        cd3 = {r['source_id']: r for r in rcsv(d3 / '00_candidates_dr3.csv')}
        rows = [cd3[c['source_id']] for c in cands]
        pred, resid = pred_and_resid(rows, centroid)
        sp = np.array([float(c['predicted_rv']) for c in cands])
        sr = np.array([float(c['rv_free_tangential_residual_kms']) for c in cands])
        cut = float(sr.max())
        repro = dict(max_abs_pred_diff=float(np.abs(pred - sp).max()), max_abs_resid_diff=float(np.abs(resid - sr).max()))
        field = []
        for c in cands:
            fr = [r for r in rcsv(d3 / f"01_field_{c['source_id']}.csv") if r['source_id'] not in excl]
            if not fr:
                continue
            ra = np.array([float(r['ra']) for r in fr]); de = np.array([float(r['dec']) for r in fr])
            keep = angsep(float(c['ra']), float(c['dec']), ra, de) <= CONE_DEG
            fr = [r for r, k in zip(fr, keep) if k]
            p, res = pred_and_resid(fr, centroid)
            for r, pp, rr in zip(fr, p, res):
                field.append(dict(candidate=c['source_id'], source_id=r['source_id'], predicted_rv=repr(float(pp)),
                                  tangential_residual_kms=repr(float(rr)),
                                  conditional='1' if rr <= cut else '0', unconditional='0' if rr <= cut else '1',
                                  dr3_radial_velocity=r['radial_velocity']))
        wcsv(out / 'b1_field_stars.csv', field)
        # Rehearsal: the scoring path with DR3 velocities standing in for DR4.
        cons_c = {c['source_id']: abs(float(c['radial_velocity']) - float(c['predicted_rv'])) < CONSISTENT_KMS for c in cands}
        cons_f = {}
        for r in field:
            cons_f[r['source_id']] = abs(float(r['dr3_radial_velocity']) - float(r['predicted_rv'])) < CONSISTENT_KMS
        k = sum(cons_c.values())
        res = dict(script_sha256=sha(__file__), cut_kms=cut, reproduction=repro,
                   n_field_rows=len(field), n_field_unique=len({r['source_id'] for r in field}),
                   n_conditional_unique=len({r['source_id'] for r in field if r['conditional'] == '1'}),
                   rehearsal_dr3=dict(candidates_consistent=k))
        for which in ('conditional', 'unconditional'):
            per, pool = chance(cands, field, cons_f, which)
            res['rehearsal_dr3'][which] = dict(pool, n_own=sum(p['source'] == 'own' for p in per),
                                               **tier(k, [p['p'] for p in per]))
        known = sum(1 for c in cands if abs(float(c['radial_velocity']) - float(c['predicted_rv'])) < CONSISTENT_KMS)
        res['passes'] = bool(repro['max_abs_pred_diff'] < 1e-6 and repro['max_abs_resid_diff'] < 1e-6 and k == known)
        (out / 'b1_rehearsal.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    if mode == 'dr4pull':
        d4.mkdir(exist_ok=True)
        field = rcsv(out / 'b1_field_stars.csv')
        ids = sorted({c['source_id'] for c in cands} | {r['source_id'] for r in field}, key=int)
        for i in range(0, len(ids), 400):
            tap(d4 / f'01_dr3_neighbourhood_{i // 400:02d}.csv',
                'SELECT * FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN (' + ','.join(ids[i:i + 400]) + ')')
        dr4 = set()
        for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
            for r in rcsv(p):
                if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                    dr4.add(r['source_id'].strip())
        dr4 = sorted(dr4, key=int)
        for i in range(0, len(dr4), 400):
            tap(d4 / f'02_gaia_source_{i // 400:02d}.csv',
                'SELECT source_id, radial_velocity, radial_velocity_error, radial_velocity_origin, ra, dec, parallax '
                'FROM gaiadr4.gaia_source WHERE source_id IN (' + ','.join(dr4[i:i + 400]) + ')')
            tap(d4 / f'03_all_source_flags_{i // 400:02d}.csv',
                'SELECT source_id, non_single_star FROM gaiadr4.all_source_flags WHERE source_id IN (' +
                ','.join(dr4[i:i + 400]) + ')')
        return
    if mode == 'score':
        field = rcsv(out / 'b1_field_stars.csv')
        nb = {}
        for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
            for r in rcsv(p):
                if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                    nb.setdefault(r['dr3_source_id'].strip(), []).append(r['source_id'].strip())
        g = {r['source_id']: r for p in sorted(d4.glob('02_gaia_source_*.csv')) for r in rcsv(p)}
        fl = {r['source_id']: r for p in sorted(d4.glob('03_all_source_flags_*.csv')) for r in rcsv(p)}

        def judge(dr3_id, predicted):
            m = nb.get(dr3_id, [])
            if len(m) != 1:
                return dict(status='unmatched', consistent=False)
            s = m[0]
            row, f = g.get(s), fl.get(s)
            nss = None if (f is None or null(f.get('non_single_star'))) else int(float(f['non_single_star']))
            if row is None:
                return dict(status='unmatched', consistent=False, dr4_source_id=s)
            if nss is not None and nss != 0:
                return dict(status='flagged_binary', consistent=False, dr4_source_id=s, non_single_star=nss,
                            rv_dr4=row['radial_velocity'])
            if null(row['radial_velocity']):
                return dict(status='no_rv', consistent=False, dr4_source_id=s, non_single_star=nss)
            d = abs(float(row['radial_velocity']) - predicted)
            return dict(status='scored', consistent=bool(d < CONSISTENT_KMS), dr4_source_id=s, non_single_star=nss,
                        rv_dr4=row['radial_velocity'], rv_dr4_err=row['radial_velocity_error'], delta=round(d, 4))

        per_c = []
        for c in cands:
            j = judge(c['source_id'], float(c['predicted_rv']))
            per_c.append(dict(source_id=c['source_id'], cls=c['cls'], predicted_rv=c['predicted_rv'],
                              rv_dr3=c['radial_velocity'], **{k: j.get(k, '') for k in
                              ('status', 'consistent', 'dr4_source_id', 'non_single_star', 'rv_dr4', 'rv_dr4_err', 'delta')}))
        cons_f, stat_f = {}, {}
        for r in field:
            if r['source_id'] not in cons_f:
                j = judge(r['source_id'], float(r['predicted_rv']))
                cons_f[r['source_id']] = j['consistent']
                stat_f[r['source_id']] = j['status']
        k = sum(p['consistent'] is True for p in per_c)
        res = dict(script_sha256=sha(__file__), mode='DR4',
                   candidates=dict(n=len(per_c), consistent=k,
                                   status={s: sum(p['status'] == s for p in per_c) for s in
                                           ('scored', 'flagged_binary', 'no_rv', 'unmatched')}),
                   field_status={s: sum(v == s for v in stat_f.values()) for s in ('scored', 'flagged_binary', 'no_rv', 'unmatched')})
        for which in ('conditional', 'unconditional'):
            per, pool = chance(cands, field, cons_f, which)
            res[which] = dict(pool, n_own=sum(p['source'] == 'own' for p in per), **tier(k, [p['p'] for p in per]))
            if which == 'conditional':
                wcsv(out / 'b1_dr4_chance_per_candidate.csv', per)
        res['scored_tier'] = res['conditional']['tier']
        wcsv(out / 'b1_dr4_candidates.csv', per_c)
        (out / 'b1_dr4_result.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    raise SystemExit('unknown mode')


if __name__ == '__main__':
    main()
