"""B3 follow-up 2: dropouts versus survivors at matched precision. Rule: B3-PRECISION-SPEC-2026-12-04.md.

Usage: python b3_precision.py REPO B3DIR
"""
import csv, importlib.util, json, sys
from pathlib import Path

import numpy as np

SEED = 20261205
NBOOT = 1000
NSTRATA = 5
RAW = {'GALAH': 0.0472, 'APOGEE': 0.0343}
COLS = {'GALAH': dict(path='e1b_galah.csv', id='gaiadr3_source_id', snr='snr', feh='fe_h', err='e_fe_h',
                      need=('ra', 'dec', 'parallax', 'pmra', 'pmdec', 'rv', 'snr', 'teff', 'logg', 'fe_h')),
        'APOGEE': dict(path='e1b_apogee.csv', id='GAIAEDR3_SOURCE_ID', snr='SNR', feh='FE_H', err='FE_H_ERR',
                       need=('GAIAEDR3_RA', 'GAIAEDR3_DEC', 'GAIAEDR3_PARALLAX', 'GAIAEDR3_PMRA', 'GAIAEDR3_PMDEC',
                             'VHELIO_AVG', 'SNR', 'TEFF', 'LOGG', 'FE_H'))}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def star_errors(repo, name, ids, feh):
    """The row load_survey() keeps for each id: valid, highest SNR, first on ties."""
    c = COLS[name]
    want = set(str(x) for x in ids)
    best = {}
    for r in csv.DictReader(open(Path(repo) / 'e1-chemical-genealogy/data' / c['path'])):
        i = r[c['id']].strip()
        if i not in want:
            continue
        try:
            row = [float(r[k]) for k in c['need']]
        except ValueError:
            continue
        if not all(np.isfinite(row)):
            continue
        snr = float(r[c['snr']])
        if i not in best or snr > best[i][0]:
            try:
                err = float(r[c['err']])
            except ValueError:
                err = float('nan')
            best[i] = (snr, float(r[c['feh']]), err)
    snr = np.array([best[str(i)][0] for i in ids])
    f = np.array([best[str(i)][1] for i in ids])
    err = np.array([best[str(i)][2] for i in ids])
    return snr, err, bool(np.array_equal(f, feh))


def stratified(ns, d, name, tag, mD, mS, key, wmed, seed):
    """Delta_adj over strata of `key` (one value per treatment pair), joint star-weighted bootstrap."""
    tp, cp, n = d[f'{name}_{tag}_t_pairs'], d[f'{name}_{tag}_c_pairs'], d[f'{name}_{tag}_counts']
    td, cd = d[f'{name}_{tag}_t_d'], d[f'{name}_{tag}_c_d']
    starts = np.concatenate([[0], np.cumsum(n)[:-1]])
    pool = (mD | mS) & np.isfinite(key)
    edges = np.quantile(key[pool], np.linspace(0, 1, NSTRATA + 1))
    stratum = np.clip(np.searchsorted(edges, key, side='right') - 1, 0, NSTRATA - 1)
    groups = []
    for k in range(NSTRATA):
        for lab, m in (('D', mD), ('S', mS)):
            sel = pool & m & (stratum == k)
            cidx = np.concatenate([np.arange(s, s + c) for s, c, ok in zip(starts, n, sel) if ok]) if sel.any() else np.array([], int)
            groups.append(dict(k=k, lab=lab, td=td[sel], cd=cd[cidx], tp=tp[sel], cp=cp[cidx]))
    nD = np.array([len(g['td']) for g in groups if g['lab'] == 'D'])
    w = nD / nD.sum()
    stars = np.unique(np.concatenate([np.concatenate([g['tp'].ravel(), g['cp'].ravel()]) for g in groups]))
    smap = {s: i for i, s in enumerate(stars)}
    for g in groups:
        g['ti'] = np.vectorize(smap.get)(g['tp']) if len(g['tp']) else np.zeros((0, 2), int)
        g['ci'] = np.vectorize(smap.get)(g['cp']) if len(g['cp']) else np.zeros((0, 2), int)

    def excess(g, cnt=None):
        if cnt is None:
            return float(np.median(g['td']) - np.median(g['cd']))
        wt = cnt[g['ti'][:, 0]] * cnt[g['ti'][:, 1]]
        wc = cnt[g['ci'][:, 0]] * cnt[g['ci'][:, 1]]
        if wt.sum() == 0 or wc.sum() == 0:
            return None
        return wmed(g['td'], wt) - wmed(g['cd'], wc)

    def delta(cnt=None):
        tot = 0.0
        for k in range(NSTRATA):
            gD, gS = groups[2 * k], groups[2 * k + 1]
            a, b = excess(gD, cnt), excess(gS, cnt)
            if a is None or b is None:
                return None
            tot += w[k] * (a - b)
        return tot

    point = delta()
    rng = np.random.default_rng(seed)
    boots, skipped = [], 0
    for _ in range(NBOOT):
        cnt = np.bincount(rng.integers(0, len(stars), len(stars)), minlength=len(stars))
        v = delta(cnt)
        if v is None:
            skipped += 1
        else:
            boots.append(v)
    per = [dict(stratum=k, edge_lo=round(float(edges[k]), 4), edge_hi=round(float(edges[k + 1]), 4),
                n_D=len(groups[2 * k]['td']), n_S=len(groups[2 * k + 1]['td']),
                excess_D=round(excess(groups[2 * k]), 4) if len(groups[2 * k]['td']) else None,
                excess_S=round(excess(groups[2 * k + 1]), 4) if len(groups[2 * k + 1]['td']) else None)
           for k in range(NSTRATA)]
    return dict(delta_adj=round(point, 4),
                delta_adj_CI=[round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)],
                n_boot_used=len(boots), n_boot_skipped=skipped, n_D=int((pool & mD).sum()), n_S=int((pool & mS).sum()),
                n_left_out_nonfinite=int(((mD | mS) & ~np.isfinite(key)).sum()), strata=per)


def reading(r, raw):
    lo, hi = r['delta_adj_CI']
    if lo > 0:
        return 'FAKE PAIRS'
    if hi < 0:
        return 'REVERSED'
    return 'BLUR' if r['delta_adj'] <= 0.5 * raw else 'UNDETERMINED'


def main():
    repo, b3dir = sys.argv[1], Path(sys.argv[2])
    b3 = load(b3dir / 'b3_dr4.py', 'b3_dr4')
    dp = load(b3dir / 'dropout' / 'b3_dropout.py', 'b3_dropout')
    ns = b3.stamped_functions(repo)
    d = np.load(b3dir / 'b3_e1c_capture.npz')
    scored = json.loads((b3dir / 'b3_dr4_result.json').read_text())
    out = dict(spec='B3-PRECISION-SPEC-2026-12-04.md', script_sha256=b3.sha(__file__),
               b3_dropout_sha256=b3.sha(b3dir / 'dropout' / 'b3_dropout.py'), surveys={})
    gate = True
    for name in ('GALAH', 'APOGEE'):
        ids, feh = d[f'{name}_ids'], d[f'{name}_feh']
        snr, err, feh_ok = star_errors(repo, name, ids, feh)
        oc = dp.outcomes(ns, d, b3dir, name)
        sv = dict(feh_rows_reproduce_capture=feh_ok)
        gate = gate and feh_ok
        for tag in ('C4', 'C0'):
            tally = {k: int((oc[tag] == k).sum()) for k in ('survives', 'fails_dv', 'fails_dx', 'unmatched', 'no_astrometry')}
            gate = gate and tally == scored['surveys'][name][tag]['outcome']
            tp = d[f'{name}_{tag}_t_pairs']
            sig = np.sqrt(err[tp[:, 0]] ** 2 + err[tp[:, 1]] ** 2)
            minsnr = np.minimum(snr[tp[:, 0]], snr[tp[:, 1]])
            D = np.isin(oc[tag], ['fails_dx', 'fails_dv'])
            S = oc[tag] == 'survives'
            r = dict(tally_matches_scored=tally == scored['surveys'][name][tag]['outcome'],
                     median_sigma_pair=dict(D=round(float(np.nanmedian(sig[D])), 4), S=round(float(np.nanmedian(sig[S])), 4)),
                     median_min_snr=dict(D=round(float(np.nanmedian(minsnr[D])), 1), S=round(float(np.nanmedian(minsnr[S])), 1)),
                     by_sigma=stratified(ns, d, name, tag, D, S, sig, ns['wmed'], SEED),
                     by_snr=stratified(ns, d, name, tag, D, S, -minsnr, ns['wmed'], SEED))
            if tag == 'C4':
                r['reading'] = reading(r['by_sigma'], RAW[name])
            sv[tag] = r
        out['surveys'][name] = sv
    out['gate_passes'] = bool(gate)
    if not gate:
        out = dict(gate_passes=False, note='gate failed; nothing reported',
                   feh_ok={n: out['surveys'][n]['feh_rows_reproduce_capture'] for n in out['surveys']})
    (b3dir / 'dropout' / 'b3_precision_result.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
