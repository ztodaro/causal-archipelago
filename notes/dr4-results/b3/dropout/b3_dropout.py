"""B3 follow-up: chemistry of DR4 dropouts versus survivors. Rule: B3-DROPOUT-SPEC-2026-12-04.md.

Usage: python b3_dropout.py REPO B3DIR
"""
import csv, importlib.util, json, sys
from pathlib import Path

import numpy as np

SEED = 20261204
NBOOT = 1000


def load_b3(b3dir):
    spec = importlib.util.spec_from_file_location('b3_dr4', Path(b3dir) / 'b3_dr4.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def outcomes(ns, d, b3dir, name):
    """Per-pair DR4 outcome, the same logic as b3_dr4.py score."""
    d4 = Path(b3dir) / 'dr4'
    nb = {}
    for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
        for r in csv.DictReader(open(p, newline='')):
            if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                nb.setdefault(r['dr3_source_id'].strip(), []).append(r['source_id'].strip())
    g = {r['source_id']: r for p in sorted(d4.glob('02_gaia_source_*.csv')) for r in csv.DictReader(open(p, newline=''))}
    nul = lambda x: x is None or str(x).strip() == '' or str(x).strip().lower() in ('null', 'nan')
    sid, P, Vv = d[f'{name}_ids'], d[f'{name}_P'], d[f'{name}_Vv']
    rv = np.einsum('ij,ij->i', Vv, P) / np.linalg.norm(P, axis=1)
    cache = {}

    def state(i):
        if i in cache:
            return cache[i]
        m = nb.get(str(sid[i]), [])
        if len(m) != 1:
            cache[i] = ('unmatched', None, None)
        elif m[0] not in g or any(nul(g[m[0]][k]) for k in ('ra', 'dec', 'parallax', 'pmra', 'pmdec')) or float(g[m[0]]['parallax']) <= 0:
            cache[i] = ('no_astrometry', None, None)
        else:
            r = g[m[0]]
            f = lambda k: np.array([float(r[k])])
            pos, vel = ns['phase_space'](f('ra'), f('dec'), f('parallax'), f('pmra'), f('pmdec'), np.array([rv[i]]))
            cache[i] = ('ok', pos[0], vel[0])
        return cache[i]

    def outcome(a, b):
        sa, sb = state(a), state(b)
        if sa[0] != 'ok' or sb[0] != 'ok':
            return 'unmatched' if 'unmatched' in (sa[0], sb[0]) else 'no_astrometry'
        dx = float(np.linalg.norm(sa[1] - sb[1])); dv = float(np.linalg.norm(sa[2] - sb[2]))
        return 'survives' if (dx < 20 and dv < 3) else ('fails_dv' if dx < 20 else 'fails_dx')

    res = {}
    for tag in ('C0', 'C4'):
        res[tag] = np.array([outcome(int(a), int(b)) for a, b in d[f'{name}_{tag}_t_pairs']])
    return res


def group(d, name, tag, mask):
    tp, cp, n = d[f'{name}_{tag}_t_pairs'], d[f'{name}_{tag}_c_pairs'], d[f'{name}_{tag}_counts']
    td, cd = d[f'{name}_{tag}_t_d'], d[f'{name}_{tag}_c_d']
    starts = np.concatenate([[0], np.cumsum(n)[:-1]])
    cidx = np.concatenate([np.arange(s, s + k) for s, k, ok in zip(starts, n, mask) if ok]) if mask.any() else np.array([], int)
    return td[mask], cd[cidx], tp[mask], cp[cidx]


def compare(ns, d, name, tag, mA, mB):
    """excess(A), excess(B) and A minus B, with one star-weighted bootstrap over the union of their stars."""
    A, B = group(d, name, tag, mA), group(d, name, tag, mB)
    stars = np.unique(np.concatenate([A[2].ravel(), A[3].ravel(), B[2].ravel(), B[3].ravel()]))
    smap = {s: k for k, s in enumerate(stars)}
    idx = lambda x: np.vectorize(smap.get)(x) if len(x) else np.zeros((0, 2), int)
    Ai, Bi = (idx(A[2]), idx(A[3])), (idx(B[2]), idx(B[3]))
    rng = np.random.default_rng(SEED)
    ea, eb, dd = [], [], []
    wmed = ns['wmed']
    for _ in range(NBOOT):
        cnt = np.bincount(rng.integers(0, len(stars), len(stars)), minlength=len(stars))
        w = [cnt[x[:, 0]] * cnt[x[:, 1]] for x in (Ai[0], Ai[1], Bi[0], Bi[1])]
        if min(x.sum() for x in w) == 0:
            continue
        a = wmed(A[0], w[0]) - wmed(A[1], w[1])
        b = wmed(B[0], w[2]) - wmed(B[1], w[3])
        ea.append(a); eb.append(b); dd.append(a - b)
    ci = lambda v: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]
    pt = lambda G: round(float(np.median(G[0]) - np.median(G[1])), 4)
    return dict(n_A=int(mA.sum()), n_B=int(mB.sum()), excess_A=pt(A), excess_A_CI=ci(ea),
                excess_B=pt(B), excess_B_CI=ci(eb), delta=round(pt(A) - pt(B), 4), delta_CI=ci(dd),
                n_boot_used=len(dd))


def reading(c):
    dlo, dhi = c['delta_CI']
    elo, ehi = c['excess_A_CI']
    d_ex = not (dlo <= 0 <= dhi)
    e_ex = not (elo <= 0 <= ehi)
    if d_ex and c['delta'] < 0:
        return 'REVERSED'
    if d_ex and not e_ex:
        return 'PURIFICATION'
    if not d_ex and e_ex:
        return 'RESHUFFLING'
    if d_ex and e_ex:
        return 'MIXED'
    return 'UNDETERMINED'


def main():
    repo, b3dir = sys.argv[1], Path(sys.argv[2])
    b3 = load_b3(b3dir)
    ns = b3.stamped_functions(repo)
    d = np.load(b3dir / 'b3_e1c_capture.npz')
    scored = json.loads((b3dir / 'b3_dr4_result.json').read_text())
    out = dict(spec='B3-DROPOUT-SPEC-2026-12-04.md', b3_dr4_sha256=b3.sha(b3dir / 'b3_dr4.py'),
               script_sha256=b3.sha(__file__), surveys={})
    gate = True
    for name in ('GALAH', 'APOGEE'):
        oc = outcomes(ns, d, b3dir, name)
        sv = {}
        for tag in ('C0', 'C4'):
            tally = {k: int((oc[tag] == k).sum()) for k in ('survives', 'fails_dv', 'fails_dx', 'unmatched', 'no_astrometry')}
            ok = tally == scored['surveys'][name][tag]['outcome']
            gate = gate and ok
            S = oc[tag] == 'survives'
            D = np.isin(oc[tag], ['fails_dx', 'fails_dv'])
            X = np.isin(oc[tag], ['unmatched', 'no_astrometry'])
            r = dict(tally=tally, tally_matches_scored=ok, kinematic_dropouts_vs_survivors=compare(ns, d, name, tag, D, S))
            r['fails_dx_vs_survivors'] = compare(ns, d, name, tag, oc[tag] == 'fails_dx', S)
            r['fails_dv_vs_survivors'] = compare(ns, d, name, tag, oc[tag] == 'fails_dv', S)
            r['data_dropouts_vs_survivors'] = compare(ns, d, name, tag, X, S)
            P = d[f'{name}_P']
            tp = d[f'{name}_{tag}_t_pairs']
            dist = lambda m: round(float(np.median(np.linalg.norm(P[np.unique(tp[m].ravel())], axis=1))), 1) if m.any() else None
            r['median_distance_pc'] = dict(survivors=dist(S), kinematic_dropouts=dist(D), data_dropouts=dist(X))
            if tag == 'C4':
                r['reading'] = reading(r['kinematic_dropouts_vs_survivors'])
            else:
                r['reading_reported_only'] = reading(r['kinematic_dropouts_vs_survivors'])
            sv[tag] = r
        out['surveys'][name] = sv
    out['gate_passes'] = bool(gate)
    if not gate:
        out = dict(gate_passes=False, note='per-pair outcomes do not reproduce the scored B3 tallies; nothing reported',
                   tallies={n: {t: out['surveys'][n][t]['tally'] for t in ('C0', 'C4')} for n in out['surveys']})
    (b3dir / 'dropout' / 'b3_dropout_result.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
