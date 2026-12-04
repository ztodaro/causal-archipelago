"""B4-a on Gaia DR4: the unsealed E2b primary sample, re-measured with DR4.

Rule: notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md section 8 (B4-a), B4 in
DR4-FREEZE-SPEC.md, Amendments 3 to 5. This is a same-pairs rerun of pairs
already unsealed on DR3, not a new sealed sample.

Decisions fixed here before any DR4 row is pulled:
  * Pairs: the 13,233 bound & R < 0.01 pairs of the stamped e2b_cal.py
    selection, obtained by running that stamped file unchanged. Membership
    is not re-selected. A pair with an unmatched or no-astrometry
    component is dropped and counted.
  * DR4 supplies parallax, proper motion, their errors and radial
    velocity. Everything else is the DR3 catalogue's: G magnitudes,
    angular separation theta, and the sky positions.
  * Recomputed from DR4, exactly as e2b_cal.py does: masses (Mamajek
    M_G->mass from DR3 G and DR4 parallax), sepAU = theta*3600*1000/Plx1,
    dmean, v_circ, g_N, and e_vtp from the four DR4 proper-motion errors.
  * Anchors: e2b_inject.py's forward model as written in the stamped
    e2b_perspective.py anchors() (template = the stamped DR3
    calibration-region vtp, 400 draws, seed 2026), with DR4 e_vtp,
    DR4 bin membership and DR4 theta/v_circ. The statistical perspective
    term (sigma_vr = 25 km/s, frozen in B2-B4) is added only for pairs with
    no DR4 radial velocity. The anchors are written and committed before
    any velocity difference is computed.
  * Velocity difference: with vt_i = KAPPA * pm_i * dmean (the E2b common
    distance), dv = |relative_tangential(ra1, dec1, ra2, dec2, vt1, vt2, v_r)|
    from e2b_perspective_v2.py. v_r is the inverse-variance mean of the
    components' DR4 radial velocities; with none, v_r = 0, which removes the
    basis turn and leaves the perspective term the anchor models.
  * Statistics: e2b_unseal.py's ratio and flicker medians with its
    10,000-draw bootstrap (seed 424242), and its verdict() rule.
  * Prediction (i): the DR4 Newton primary anchor's central value < 1.115.
    Prediction (ii): verdict() gives "newton: not excluded" and "mond:
    EXCLUDED" for the DR4 primary ratio. Whether the point estimate lies
    inside the Newton anchor interval is reported beside it.
  * Reported, not scored: the flicker median against DR4 flicker anchors;
    the ratio without pairs having a DR4-flagged binary component; the
    number of pairs corrected per pair.

Usage
  python b4_dr4.py rehearse REPO OUTDIR
  python b4_dr4.py dr4pull  REPO OUTDIR
  python b4_dr4.py anchors  REPO OUTDIR
  python b4_dr4.py score    REPO OUTDIR
"""
import csv, hashlib, importlib.util, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

CAL_SHA = '6aa4611d26da2905cd49f32547133eef6abd14c3a69da875a3423880e5b29330'
PERSP_SHA = 'cfb446ccc25b6b486bc5666e91cef3a4a5842a57ae48e116c7d01152aad52125'
V2_SHA = '0447ab523696564d59399672deb5a9214ecc8dcc40d94efe29bca86c3c000443'
CALARR = '/root/ca/e2b/e2b_cal_arrays.npz'
TAP = 'https://gea.esac.esa.int/tap-server/tap/sync'
G_SI, MSUN, AU, A0 = 6.674e-11, 1.989e30, 1.495978707e11, 1.2e-10
KAPPA = 4.740470446e-3
AU_PC_RAD = 4.848136811e-6
SIGMA_VR = 25.0
DR3_NEWTON = 1.115


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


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


def run_stamped_cal(repo):
    p = Path(repo) / 'e2-wide-binaries/e2b_cal.py'
    assert sha(p) == CAL_SHA
    ns = {'__name__': '__main__', '__file__': str(p)}
    exec(compile(p.read_text(), str(p), 'exec'), ns)
    return ns


def load_v2(repo):
    p = Path(repo) / 'notes/dr4-freeze/e2b_perspective_v2.py'
    assert sha(p) == V2_SHA
    spec = importlib.util.spec_from_file_location('e2b_perspective_v2', p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def derived(plx1, plx2, e_pmra1, e_pmra2, e_pmdec1, e_pmdec2, g1, g2, theta_deg, m_of):
    """e2b_cal.py's per-pair quantities, without any proper-motion difference."""
    m1, _ = m_of(g1, plx1)
    m2, _ = m_of(g2, plx2)
    Mtot = m1 + m2
    dmean = 0.5 * (1000.0 / plx1 + 1000.0 / plx2)
    sep = theta_deg * 3600.0 * (1000.0 / plx1)
    vcirc = np.sqrt(G_SI * Mtot * MSUN / (sep * AU)) / 1000.0
    gN = G_SI * Mtot * MSUN / (sep * AU) ** 2
    e_dmu = np.sqrt(e_pmra1 ** 2 + e_pmra2 ** 2 + e_pmdec1 ** 2 + e_pmdec2 ** 2) / np.sqrt(2)
    e_vtp = KAPPA * e_dmu * dmean / vcirc
    theta = (sep / dmean) * AU_PC_RAD
    return dict(Mtot=Mtot, dmean=dmean, sep=sep, vcirc=vcirc, gN=gN, e_vtp=e_vtp, theta=theta)


def bins(gN, keep):
    hi = keep & (gN > 10 * A0) & (gN < 100 * A0)
    lo = keep & (gN > 0.1 * A0) & (gN < A0)
    fl = keep & (gN > 0.1 * A0) & (gN < 0.3 * A0)
    return lo, hi, fl


def anchors(tmpl, lo, hi, fl, e_vtp, theta, vcirc, pmask, sigma_vr, nmc=400, seed=2026):
    """The stamped e2b_perspective.anchors() forward model; perspective only where pmask."""
    rng = np.random.default_rng(seed)
    ilo, ihi, ifl = np.where(lo)[0], np.where(hi)[0], np.where(fl)[0]

    def draw(idx, boost):
        vt = rng.choice(tmpl, idx.size) * boost
        ph = rng.uniform(0, 2 * np.pi, idx.size)
        p = (rng.normal(0, sigma_vr, idx.size) * theta[idx] / vcirc[idx] * pmask[idx]) if sigma_vr > 0 else 0.0
        return np.hypot(vt * np.cos(ph) + rng.normal(0, e_vtp[idx]) + p, vt * np.sin(ph) + rng.normal(0, e_vtp[idx]))

    out = {}
    for lab, boost in (('newton', 1.0), ('mond', 1.2)):
        rat, flm = [], []
        for _ in range(nmc):
            ol = draw(ilo, boost); oh = draw(ihi, 1.0); of = draw(ifl, boost)
            rat.append(np.median(ol) / np.median(oh)); flm.append(np.median(of))
        rat, flm = np.array(rat), np.array(flm)
        out[lab] = dict(primary_ratio=[round(float(np.median(rat)), 4), round(float(np.percentile(rat, 2.5)), 4), round(float(np.percentile(rat, 97.5)), 4)],
                        flicker_median=[round(float(np.median(flm)), 4), round(float(np.percentile(flm, 2.5)), 4), round(float(np.percentile(flm, 97.5)), 4)])
    return out


def ratio_ci(vtp, lo, hi, rng):
    """e2b_unseal.py ratio_ci, verbatim logic."""
    ilo, ihi = np.where(lo)[0], np.where(hi)[0]
    ratio = float(np.median(vtp[ilo]) / np.median(vtp[ihi]))
    rs = np.empty(10000)
    for k in range(10000):
        rs[k] = np.median(vtp[rng.choice(ilo, ilo.size)]) / np.median(vtp[rng.choice(ihi, ihi.size)])
    return dict(n_low=int(ilo.size), n_high=int(ihi.size), median_low=round(float(np.median(vtp[ilo])), 4),
                median_high=round(float(np.median(vtp[ihi])), 4), RATIO=round(ratio, 4),
                CI95=[round(float(np.percentile(rs, 2.5)), 4), round(float(np.percentile(rs, 97.5)), 4)])


def flicker_ci(vtp, fl, rng):
    i = np.where(fl)[0]
    ms = np.empty(10000)
    for k in range(10000):
        ms[k] = np.median(vtp[rng.choice(i, i.size)])
    return dict(n=int(i.size), MEDIAN=round(float(np.median(vtp[i])), 4),
                CI95=[round(float(np.percentile(ms, 2.5)), 4), round(float(np.percentile(ms, 97.5)), 4)])


def verdict(ci, anch):
    """e2b_unseal.py verdict(), verbatim logic; anch = dict(newton=[c,lo,hi], mond=[c,lo,hi])."""
    lo95, hi95 = ci
    out = []
    for h in ('newton', 'mond'):
        c, alo, ahi = anch[h]
        out.append(f"{h}: {'EXCLUDED' if (hi95 < alo or lo95 > ahi) else 'not excluded'}")
    return '; '.join(out)


def dv_basis(v2, ra1, dec1, ra2, dec2, pmra1, pmdec1, pmra2, pmdec2, dmean, vr):
    out = np.empty(len(ra1))
    for i in range(len(ra1)):
        vt1 = KAPPA * dmean[i] * np.array([pmra1[i], pmdec1[i]])
        vt2 = KAPPA * dmean[i] * np.array([pmra2[i], pmdec2[i]])
        d = v2.relative_tangential(np.radians(ra1[i]), np.radians(dec1[i]), np.radians(ra2[i]), np.radians(dec2[i]), vt1, vt2, vr[i])
        out[i] = float(np.hypot(d[0], d[1]))
    return out


def main():
    mode, repo, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    d4 = out / 'dr4'
    if mode == 'rehearse':
        ns = run_stamped_cal(repo)
        d, bound, primary, m_of = ns['d'], ns['bound'], ns['primary'], ns['m_of']
        z = np.load(CALARR)
        keep = bound & primary
        q = derived(d['Plx1'].values, d['Plx2'].values, d['e_pmRA1'].values, d['e_pmRA2'].values,
                    d['e_pmDE1'].values, d['e_pmDE2'].values, d['Gmag1'].values, d['Gmag2'].values, d['theta'].values, m_of)
        path = {k: float(np.max(np.abs(q[k] / z[k] - 1))) for k in ('gN', 'e_vtp', 'vcirc', 'dmean', 'Mtot')}
        path['sep_vs_catalog_sepAU_max_rel'] = float(np.max(np.abs(q['sep'] / z['sep'] - 1)))
        tmpl = z['vtp'][keep & ~z['sealed'] & (z['gN'] > 10 * A0)]
        lo, hi, fl = bins(z['gN'], keep)
        th = (z['sep'] / z['dmean']) * AU_PC_RAD
        a0 = anchors(tmpl, lo, hi, fl, z['e_vtp'], th, z['vcirc'], np.ones(len(keep), bool), 0.0)
        a25 = anchors(tmpl, lo, hi, fl, z['e_vtp'], th, z['vcirc'], np.ones(len(keep), bool), SIGMA_VR)
        stamped = json.loads((Path(repo) / 'notes/dr4-freeze/b4_perspective.json').read_text())
        anchor_match = (a0 == stamped['anchors_no_perspective_reproduction'] and a25 == stamped['anchors_perspective_sigma25'])
        # Same pairs, DR3 values, the basis-correct difference with v_r = 0 (reported only).
        v2 = load_v2(repo)
        dd = d[keep].reset_index(drop=True)
        vtp_b = dv_basis(v2, dd['RA_ICRS'].values, dd['DE_ICRS'].values, dd['RA2deg'].values, dd['DE2deg'].values,
                         dd['pmRA1'].values, dd['pmDE1'].values, dd['pmRA2'].values, dd['pmDE2'].values,
                         z['dmean'][keep], np.zeros(int(keep.sum()))) / z['vcirc'][keep]
        lo_k, hi_k, fl_k = (x[keep] for x in (lo, hi, fl))
        raw_check = ratio_ci(z['vtp'][keep], lo_k, hi_k, np.random.default_rng(424242))
        basis_dr3 = ratio_ci(vtp_b, lo_k, hi_k, np.random.default_rng(424242))
        sepchk = np.degrees(np.arccos(np.clip(np.sin(np.radians(dd['DE_ICRS'])) * np.sin(np.radians(dd['DE2deg'])) +
                            np.cos(np.radians(dd['DE_ICRS'])) * np.cos(np.radians(dd['DE2deg'])) *
                            np.cos(np.radians(dd['RA_ICRS'] - dd['RA2deg'])), -1, 1)))
        pairs = dd[['Source1', 'Source2', 'RA_ICRS', 'DE_ICRS', 'RA2deg', 'DE2deg', 'Gmag1', 'Gmag2', 'theta', 'R']].copy()
        pairs.to_csv(out / 'b4_pairs.csv', index=False, lineterminator='\n')
        np.save(out / 'b4_template_dr3.npy', tmpl)
        res = dict(script_sha256=sha(__file__), n_pairs=int(keep.sum()),
                   derived_max_rel_diff=path, anchors_reproduce_stamped=bool(anchor_match),
                   raw_ratio_reproduces_unsealed=raw_check, theta_position_max_rel=float(np.max(np.abs(sepchk / dd['theta'] - 1))),
                   dr3_basis_correct_ratio_reported_only=basis_dr3,
                   template_n=int(tmpl.size))
        res['passes'] = bool(anchor_match and raw_check['RATIO'] == 1.1036 and raw_check['CI95'] == [1.0628, 1.1644]
                             and max(path.values()) < 1e-12)
        (out / 'b4_rehearsal.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    if mode == 'dr4pull':
        d4.mkdir(exist_ok=True)
        pairs = list(csv.DictReader(open(out / 'b4_pairs.csv')))
        ids = sorted({p['Source1'] for p in pairs} | {p['Source2'] for p in pairs}, key=int)
        B = 1000
        for i in range(0, len(ids), B):
            tap(d4 / f'01_dr3_neighbourhood_{i // B:02d}.csv',
                'SELECT * FROM gaiadr4.dr3_neighbourhood WHERE dr3_source_id IN (' + ','.join(ids[i:i + B]) + ')')
        dr4 = set()
        for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
            for r in csv.DictReader(open(p, newline='')):
                if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                    dr4.add(r['source_id'].strip())
        dr4 = sorted(dr4, key=int)
        for i in range(0, len(dr4), B):
            tap(d4 / f'02_gaia_source_{i // B:02d}.csv',
                'SELECT source_id, ra, dec, parallax, parallax_error, pmra, pmra_error, pmdec, pmdec_error, '
                'radial_velocity, radial_velocity_error, astrometry_origin FROM gaiadr4.gaia_source '
                'WHERE source_id IN (' + ','.join(dr4[i:i + B]) + ')')
            tap(d4 / f'03_all_source_flags_{i // B:02d}.csv',
                'SELECT source_id, non_single_star FROM gaiadr4.all_source_flags WHERE source_id IN (' + ','.join(dr4[i:i + B]) + ')')
        return
    # ---- shared DR4 assembly (no velocity difference) ----
    pairs = list(csv.DictReader(open(out / 'b4_pairs.csv')))
    nb = {}
    for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
        for r in csv.DictReader(open(p, newline='')):
            if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                nb.setdefault(r['dr3_source_id'].strip(), []).append(r['source_id'].strip())
    g = {r['source_id']: r for p in sorted(d4.glob('02_gaia_source_*.csv')) for r in csv.DictReader(open(p, newline=''))}
    fl_ = {r['source_id']: r for p in sorted(d4.glob('03_all_source_flags_*.csv')) for r in csv.DictReader(open(p, newline=''))}
    nul = lambda x: x is None or str(x).strip() == '' or str(x).strip().lower() in ('null', 'nan')
    need = ('parallax', 'pmra', 'pmdec', 'pmra_error', 'pmdec_error')
    status, rows = [], []
    for p in pairs:
        st, rr = 'ok', []
        for s in (p['Source1'], p['Source2']):
            m = nb.get(s, [])
            if len(m) != 1:
                st = 'unmatched'
                break
            r = g.get(m[0])
            if r is None or any(nul(r[k]) for k in need) or float(r['parallax']) <= 0:
                st = 'no_astrometry' if st == 'ok' else st
                break
            rr.append(r)
        status.append(st)
        rows.append(rr if st == 'ok' else None)
    status = np.array(status)
    ok = status == 'ok'
    f = lambda j, k: np.array([float(rows[i][j][k]) if ok[i] else np.nan for i in range(len(pairs))])
    col = lambda k: np.array([float(p[k]) for p in pairs])
    stamped_cal = run_stamped_cal(repo)
    q = derived(f(0, 'parallax'), f(1, 'parallax'), f(0, 'pmra_error'), f(1, 'pmra_error'), f(0, 'pmdec_error'),
                f(1, 'pmdec_error'), col('Gmag1'), col('Gmag2'), col('theta'), stamped_cal['m_of'])
    rv, erv = np.full(len(pairs), np.nan), np.full(len(pairs), np.nan)
    nflag = np.zeros(len(pairs), bool)
    for i in range(len(pairs)):
        if not ok[i]:
            continue
        vals = [(float(r['radial_velocity']), float(r['radial_velocity_error'])) for r in rows[i]
                if not nul(r['radial_velocity']) and not nul(r['radial_velocity_error']) and float(r['radial_velocity_error']) > 0]
        if vals:
            w = np.array([1 / e ** 2 for _, e in vals])
            rv[i] = float(np.sum(w * np.array([v for v, _ in vals])) / w.sum())
            erv[i] = float(1 / np.sqrt(w.sum()))
        for r in rows[i]:
            fr = fl_.get(r['source_id'])
            if fr is not None and not nul(fr['non_single_star']) and int(float(fr['non_single_star'])) != 0:
                nflag[i] = True
    has_rv = np.isfinite(rv)
    lo, hi, fl = bins(np.where(ok, q['gN'], np.nan), ok)
    tmpl = np.load(out / 'b4_template_dr3.npy')
    if mode == 'anchors':
        a = anchors(tmpl, lo, hi, fl, np.where(ok, q['e_vtp'], 0.0), np.where(ok, q['theta'], 0.0),
                    np.where(ok, q['vcirc'], 1.0), ~has_rv, SIGMA_VR)
        res = dict(script_sha256=sha(__file__), template_sha256=sha(out / 'b4_template_dr3.npy'),
                   pairs=dict(total=len(pairs), ok=int(ok.sum()), unmatched=int((status == 'unmatched').sum()),
                              no_astrometry=int((status == 'no_astrometry').sum()),
                              with_dr4_rv=int((ok & has_rv).sum()), without_dr4_rv=int((ok & ~has_rv).sum()),
                              with_flagged_binary_component=int((ok & nflag).sum())),
                   bins=dict(decision=int(lo.sum()), calibration=int(hi.sum()), flicker=int(fl.sum()),
                             decision_with_rv=int((lo & has_rv).sum()), calibration_with_rv=int((hi & has_rv).sum())),
                   median_e_vtp=dict(decision=round(float(np.median(q['e_vtp'][lo])), 4),
                                     calibration=round(float(np.median(q['e_vtp'][hi])), 4)),
                   anchors=a,
                   prediction_i_newton_below_1p115=bool(a['newton']['primary_ratio'][0] < DR3_NEWTON))
        (out / 'b4_dr4_anchors.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    if mode == 'score':
        recorded = (out / 'B4-ANCHORS-SHA256.txt').read_text().split()[0]
        assert sha(out / 'b4_dr4_anchors.json') == recorded, 'anchors file is not the committed one'
        A = json.loads((out / 'b4_dr4_anchors.json').read_text())['anchors']
        v2 = load_v2(repo)
        idx = np.where(ok)[0]
        vtp = np.full(len(pairs), np.nan)
        vr = np.where(has_rv, rv, 0.0)
        vtp[idx] = dv_basis(v2, f(0, 'ra')[idx], f(0, 'dec')[idx], f(1, 'ra')[idx], f(1, 'dec')[idx],
                            f(0, 'pmra')[idx], f(0, 'pmdec')[idx], f(1, 'pmra')[idx], f(1, 'pmdec')[idx],
                            q['dmean'][idx], vr[idx]) / q['vcirc'][idx]
        anch_p = dict(newton=A['newton']['primary_ratio'], mond=A['mond']['primary_ratio'])
        anch_f = dict(newton=A['newton']['flicker_median'], mond=A['mond']['flicker_median'])
        rng = np.random.default_rng(424242)
        prim = ratio_ci(vtp, lo, hi, rng)
        prim['vs_anchors'] = verdict(prim['CI95'], anch_p)
        flick = flicker_ci(vtp, fl, rng)
        flick['vs_anchors'] = verdict(flick['CI95'], anch_f)
        nb_mask = ~nflag
        var = ratio_ci(vtp, lo & nb_mask, hi & nb_mask, np.random.default_rng(424242))
        var['vs_anchors_all_pair_anchors'] = verdict(var['CI95'], anch_p)
        n_c, n_l, n_h = A['newton']['primary_ratio']
        res = dict(script_sha256=sha(__file__), anchors_sha256=recorded, PRIMARY=prim, SECONDARY_flicker=flick,
                   variant_no_flagged_binary_component=var,
                   prediction_i=dict(newton_anchor=A['newton']['primary_ratio'], dr3_newton=DR3_NEWTON,
                                     holds=bool(n_c < DR3_NEWTON)),
                   prediction_ii=dict(verdict=prim['vs_anchors'],
                                      holds=prim['vs_anchors'] == 'newton: not excluded; mond: EXCLUDED',
                                      point_inside_newton_interval=bool(n_l <= prim['RATIO'] <= n_h)))
        with open(out / 'b4_dr4_pairs.csv', 'w', newline='') as fh:
            w = csv.writer(fh, lineterminator='\n')
            w.writerow(['Source1', 'Source2', 'status', 'gN_over_a0', 'vcirc', 'e_vtp', 'has_rv', 'v_r', 'flagged_binary_component', 'vtp'])
            for i, p in enumerate(pairs):
                w.writerow([p['Source1'], p['Source2'], status[i],
                            '' if not ok[i] else f"{q['gN'][i] / A0:.6g}", '' if not ok[i] else f"{q['vcirc'][i]:.6g}",
                            '' if not ok[i] else f"{q['e_vtp'][i]:.6g}", bool(has_rv[i]),
                            '' if not has_rv[i] else f'{rv[i]:.4f}', bool(nflag[i]), '' if not ok[i] else f'{vtp[i]:.6g}'])
        (out / 'b4_dr4_result.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    raise SystemExit('unknown mode')


if __name__ == '__main__':
    main()
