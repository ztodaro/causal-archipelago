"""B3 follow-up 3: dropouts versus survivors at matched DR3-era separation. Rule: B3-SEPARATION-SPEC-2026-12-04.md.

Usage: python b3_separation.py REPO B3DIR
"""
import importlib.util, json, sys
from pathlib import Path

import numpy as np

SEED = 20261206
NBOOT = 1000
NSTRATA = 5
MIN_PER_GROUP = 10
RAW = {'GALAH': 0.0472, 'APOGEE': 0.0343}


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def make_strata(key, mD, mS):
    """Quintile cuts over D, outer edges over D and S, then merge strata short of either group."""
    pool = mD | mS
    inner = list(np.quantile(key[mD], np.linspace(0, 1, NSTRATA + 1))[1:-1])
    edges = [float(key[pool].min())] + [float(x) for x in inner] + [float(key[pool].max())]
    while True:
        lab = np.clip(np.searchsorted(np.array(edges), key, side='right') - 1, 0, len(edges) - 2)
        nk = len(edges) - 1
        short = [k for k in range(nk) if ((pool & mD & (lab == k)).sum() < MIN_PER_GROUP
                                          or (pool & mS & (lab == k)).sum() < MIN_PER_GROUP)]
        if not short or nk == 1:
            return edges, lab
        k = short[0]
        drop = k + 1 if k == 0 else k   # merge first with next; otherwise with previous
        del edges[drop]


def stratified(d, name, tag, mD, mS, key, wmed, seed):
    tp, cp, n = d[f'{name}_{tag}_t_pairs'], d[f'{name}_{tag}_c_pairs'], d[f'{name}_{tag}_counts']
    td, cd = d[f'{name}_{tag}_t_d'], d[f'{name}_{tag}_c_d']
    starts = np.concatenate([[0], np.cumsum(n)[:-1]])
    edges, lab = make_strata(key, mD, mS)
    nk = len(edges) - 1
    groups = []
    for k in range(nk):
        for m in (mD, mS):
            sel = m & (lab == k)
            cidx = np.concatenate([np.arange(s, s + c) for s, c, ok in zip(starts, n, sel) if ok]) if sel.any() else np.array([], int)
            groups.append(dict(td=td[sel], cd=cd[cidx], tp=tp[sel], cp=cp[cidx]))
    nD = np.array([len(groups[2 * k]['td']) for k in range(nk)])
    w = nD / nD.sum()
    stars = np.unique(np.concatenate([np.concatenate([g['tp'].ravel(), g['cp'].ravel()]) for g in groups]))
    smap = {s: i for i, s in enumerate(stars)}
    for g in groups:
        g['ti'] = np.vectorize(smap.get)(g['tp']) if len(g['tp']) else np.zeros((0, 2), int)
        g['ci'] = np.vectorize(smap.get)(g['cp']) if len(g['cp']) else np.zeros((0, 2), int)

    def excess(g, cnt=None):
        if len(g['td']) == 0 or len(g['cd']) == 0:
            return None
        if cnt is None:
            return float(np.median(g['td']) - np.median(g['cd']))
        wt = cnt[g['ti'][:, 0]] * cnt[g['ti'][:, 1]]
        wc = cnt[g['ci'][:, 0]] * cnt[g['ci'][:, 1]]
        if wt.sum() == 0 or wc.sum() == 0:
            return None
        return wmed(g['td'], wt) - wmed(g['cd'], wc)

    def delta(cnt=None):
        tot = 0.0
        for k in range(nk):
            a, b = excess(groups[2 * k], cnt), excess(groups[2 * k + 1], cnt)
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
    per = []
    for k in range(nk):
        eD, eS = excess(groups[2 * k]), excess(groups[2 * k + 1])
        per.append(dict(stratum=k, edge_lo=round(edges[k], 3), edge_hi=round(edges[k + 1], 3),
                        n_D=len(groups[2 * k]['td']), n_S=len(groups[2 * k + 1]['td']),
                        excess_D=None if eD is None else round(eD, 4), excess_S=None if eS is None else round(eS, 4)))
    return dict(delta_sep=None if point is None else round(point, 4),
                delta_sep_CI=[round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)] if boots else None,
                n_boot_used=len(boots), n_boot_skipped=skipped, n_strata=nk,
                n_D=int(mD.sum()), n_S=int(mS.sum()), strata=per)


def reading(r, raw):
    if r['delta_sep_CI'] is None:
        return 'NO RESULT'
    lo, hi = r['delta_sep_CI']
    if lo > 0:
        return 'DR4 ADDS INFORMATION'
    if hi < 0:
        return 'REVERSED'
    return 'KNOWN TREND' if r['delta_sep'] <= 0.5 * raw else 'UNDETERMINED'


def main():
    repo, b3dir = sys.argv[1], Path(sys.argv[2])
    b3 = load(b3dir / 'b3_dr4.py', 'b3_dr4')
    dp = load(b3dir / 'dropout' / 'b3_dropout.py', 'b3_dropout')
    ns = b3.stamped_functions(repo)
    d = np.load(b3dir / 'b3_e1c_capture.npz')
    scored = json.loads((b3dir / 'b3_dr4_result.json').read_text())
    out = dict(spec='B3-SEPARATION-SPEC-2026-12-04.md', script_sha256=b3.sha(__file__),
               b3_dropout_sha256=b3.sha(b3dir / 'dropout' / 'b3_dropout.py'), surveys={})
    gate = True
    for name in ('GALAH', 'APOGEE'):
        oc = dp.outcomes(ns, d, b3dir, name)
        P, Vv = d[f'{name}_P'], d[f'{name}_Vv']
        sv = {}
        for tag in ('C4', 'C0'):
            tally = {k: int((oc[tag] == k).sum()) for k in ('survives', 'fails_dv', 'fails_dx', 'unmatched', 'no_astrometry')}
            ok = tally == scored['surveys'][name][tag]['outcome']
            gate = gate and ok
            tp = d[f'{name}_{tag}_t_pairs']
            dx = np.linalg.norm(P[tp[:, 0]] - P[tp[:, 1]], axis=1)
            dv = np.linalg.norm(Vv[tp[:, 0]] - Vv[tp[:, 1]], axis=1)
            D = np.isin(oc[tag], ['fails_dx', 'fails_dv'])
            S = oc[tag] == 'survives'
            r = dict(tally_matches_scored=ok,
                     median_dx_E1c=dict(D=round(float(np.median(dx[D])), 2), S=round(float(np.median(dx[S])), 2)),
                     median_dv_E1c=dict(D=round(float(np.median(dv[D])), 3), S=round(float(np.median(dv[S])), 3)),
                     by_dx=stratified(d, name, tag, D, S, dx, ns['wmed'], SEED),
                     dx_failures_only_by_dx=stratified(d, name, tag, oc[tag] == 'fails_dx', S, dx, ns['wmed'], SEED),
                     by_dv=stratified(d, name, tag, D, S, dv, ns['wmed'], SEED))
            if tag == 'C4':
                r['reading'] = reading(r['by_dx'], RAW[name])
            sv[tag] = r
        out['surveys'][name] = sv
    out['gate_passes'] = bool(gate)
    if not gate:
        out = dict(gate_passes=False, note='outcome tallies do not reproduce the scored B3 tallies; nothing reported')
    (b3dir / 'dropout' / 'b3_separation_result.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
