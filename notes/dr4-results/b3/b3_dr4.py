"""B3 on Gaia DR4: re-selection of the E1c comoving pairs, direction only.

Rule: notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md section 7, B3 in
DR4-FREEZE-SPEC.md, Amendment 4 (retention caveat) and Amendment 5 (the
numerical purity prediction is withdrawn with E10b).

Decisions fixed here before any DR4 row is pulled:
  * Rehearsal runs the stamped e1-chemical-genealogy/e1c_run.py unchanged
    (SHA-256 checked) under a profiler hook that only records: the
    arguments of each stats() call, and how many control pairs each matched
    treatment pair received. Its output must equal the stamped
    e1c_results.json byte for byte.
  * Each star's survey radial velocity is recovered from the stamped run's
    own phase-space arrays as rv = v . r_hat (exact; rotation preserves dot
    products).
  * A treatment pair survives if both stars match by the identity rule,
    both have DR4 parallax > 0 and proper motion, and with DR4 ra, dec,
    parallax, pmra, pmdec and the survey rv it still has dx < 20 pc and
    dv < 3 km/s, using the stamped phase_space(). Anything else does not
    survive; unmatched and no-astrometry pairs are counted apart.
  * C0 and C4 (S_min = 300 pc) are recomputed on surviving treatment pairs
    with exactly the control pairs each received in E1c. No control is
    rebuilt; no tolerance recomputed. The stamped stats() and
    eff_clusters() are used, with fresh generators seeded 17 (C0) and
    1701 (C4) for the bootstrap.
  * Prediction 1, per survey: C4_new <= C4_E1c (GALAH -0.0547, APOGEE
    -0.0326) HOLDS; otherwise MISSES, with E1c's value inside or outside
    the new 95% interval.
  * Prediction 2, per survey: C0 moves toward the C4 value, i.e.
    C0_new > C0_E1c (GALAH -0.1011, APOGEE -0.1034) HOLDS; otherwise MISSES.
    Whether C0_new passes beyond C4_E1c, and its position against the new
    C4, are reported.

Usage
  python b3_dr4.py rehearse REPO OUTDIR
  python b3_dr4.py dr4pull  REPO OUTDIR
  python b3_dr4.py score    REPO OUTDIR
"""
import ast, csv, hashlib, json, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

E1C_SHA = 'b276f7185589fd3cfc39567afba388e05c7ca7a1a21c958db2e9c7f3326213cd'
E1C_RES_SHA = 'af255f205d260ba723b961f0629920db0b47485afba464db5db8d63920520b6d'
E1C = {'GALAH': dict(C0=-0.1011, C4=-0.0547), 'APOGEE': dict(C0=-0.1034, C4=-0.0326)}
TAP = 'https://gea.esac.esa.int/tap-server/tap/sync'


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


def stamped_functions(repo):
    """Exec only the stamped definitions of phase_space, wmed, stats and eff_clusters."""
    p = Path(repo) / 'e1-chemical-genealogy/e1c_run.py'
    assert sha(p) == E1C_SHA
    tree = ast.parse(p.read_text())
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('phase_space', 'wmed', 'stats', 'eff_clusters')]
    assert len(keep) == 4
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components
    from scipy.stats import mannwhitneyu
    AG = np.array([[-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
                   [0.4941094278755837, -0.4448296299600112, 0.7469822444972189],
                   [-0.8676661490190047, -0.1980763734312015, 0.4559837761750669]])
    ns = dict(np=np, sparse=sparse, connected_components=connected_components, mannwhitneyu=mannwhitneyu,
              AG=AG, KAPPA=4.740470446)
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(p), 'exec'), ns)
    return ns


def rehearse(repo, out):
    script = str(Path(repo) / 'e1-chemical-genealogy/e1c_run.py')
    assert sha(script) == E1C_SHA
    cap = {}
    counts = {}

    def hook(frame, event, arg):
        if event == 'c_call':
            if getattr(arg, '__name__', None) != 'append':
                return
            code = frame.f_code
            if code.co_filename != script:
                return
            loc = frame.f_locals
            if code.co_name == '<module>' and arg.__self__ is loc.get('t_d'):
                counts.setdefault((loc['name'], 'C0'), []).append(len(loc['pick']))
            elif code.co_name == 'run_tier' and arg.__self__ is loc.get('td'):
                counts.setdefault((frame.f_globals['name'], f"T{loc['tier']}_S{int(loc['S'])}"), []).append(len(loc['got']))
        elif event == 'call' and frame.f_code.co_name == 'stats' and frame.f_code.co_filename == script:
            up = frame.f_back
            g = up.f_globals
            key = (g['name'], 'C0') if up.f_code.co_name == '<module>' else (g['name'], f"T{up.f_locals['tier']}_S{int(up.f_locals['S'])}")
            loc = frame.f_locals
            cap[key] = dict(t_d=np.array(loc['t_d']), c_d=np.array(loc['c_d']),
                            t_pairs=np.array(loc['t_pairs']), c_pairs=np.array(loc['c_pairs']))
            if key[1] == 'C0':
                cap[(g['name'], 'arrays')] = dict(ids=np.array(g['ids']), P=g['P'].copy(), Vv=g['Vv'].copy(),
                                                  feh=g['feh'].copy(), n_s=int(g['n_s']))

    code = compile(Path(script).read_text(), script, 'exec')
    sys.setprofile(hook)
    try:
        exec(code, {'__name__': '__main__', '__file__': script})
    finally:
        sys.setprofile(None)
    same = sha('/root/ca/fresh/e1c/e1c_results.json') == E1C_RES_SHA
    save = {}
    for name in ('GALAH', 'APOGEE'):
        a = cap[(name, 'arrays')]
        save[f'{name}_ids'] = a['ids'].astype(str)
        save[f'{name}_P'] = a['P']
        save[f'{name}_Vv'] = a['Vv']
        save[f'{name}_feh'] = a['feh']
        save[f'{name}_n_s'] = np.array(a['n_s'])
        for tag, key in (('C0', 'C0'), ('C4', 'T4_S300')):
            c = cap[(name, key)]
            n = np.array(counts[(name, key)])
            assert len(n) == len(c['t_d']) and n.sum() == len(c['c_d'])
            for k in ('t_d', 'c_d', 't_pairs', 'c_pairs'):
                save[f'{name}_{tag}_{k}'] = c[k]
            save[f'{name}_{tag}_counts'] = n
    np.savez_compressed(out / 'b3_e1c_capture.npz', **save)
    return same


def recompute(ns, d, name, tag, survive, seed):
    tp, cp, n = d[f'{name}_{tag}_t_pairs'], d[f'{name}_{tag}_c_pairs'], d[f'{name}_{tag}_counts']
    td, cd = d[f'{name}_{tag}_t_d'], d[f'{name}_{tag}_c_d']
    starts = np.concatenate([[0], np.cumsum(n)[:-1]])
    keep = np.array([survive(int(a), int(b)) for a, b in tp], dtype=bool)
    cidx = np.concatenate([np.arange(s, s + k) for s, k, ok in zip(starts, n, keep) if ok]) if keep.any() else np.array([], int)
    tps = [tuple(map(int, x)) for x in tp[keep]]
    cps = [tuple(map(int, x)) for x in cp[cidx]]
    ncl = ns['eff_clusters'](np.array(tps), int(d[f'{name}_n_s']))
    st = ns['stats'](td[keep], cd[cidx], tps, cps, ncl, np.random.default_rng(seed))
    return st, int(keep.sum()), int(len(tp))


def main():
    mode, repo, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    d4 = out / 'dr4'
    if mode == 'rehearse':
        same = rehearse(repo, out)
        ns = stamped_functions(repo)
        d = np.load(out / 'b3_e1c_capture.npz')
        stamped = json.loads((Path(repo) / 'e1-chemical-genealogy/e1c_results.json').read_text())
        res = dict(script_sha256=sha(__file__), e1c_output_identical=same, path_check={})
        ok = same
        for name in ('GALAH', 'APOGEE'):
            for tag, ref, seed in (('C0', 'C0', 17), ('C4', 'C4', 1701)):
                st, ns_, nt = recompute(ns, d, name, tag, lambda a, b: True, seed)
                r = stamped['surveys'][name][ref]
                match = (st['med_diff'] == r['med_diff'] and st['treat'] == r['treat']
                         and st['controls'] == r['controls'] and st['clusters'] == r['clusters'])
                ok = ok and match
                res['path_check'][f'{name}_{tag}'] = dict(recomputed=st, stamped_med_diff=r['med_diff'], match=match)
        res['passes'] = bool(ok)
        (out / 'b3_rehearsal.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    if mode == 'dr4pull':
        d4.mkdir(exist_ok=True)
        d = np.load(out / 'b3_e1c_capture.npz')
        ids = set()
        for name in ('GALAH', 'APOGEE'):
            sid = d[f'{name}_ids']
            for tag in ('C0', 'C4'):
                for a, b in d[f'{name}_{tag}_t_pairs']:
                    ids.add(str(sid[a])); ids.add(str(sid[b]))
        ids = sorted(ids, key=int)
        (out / 'b3_dr3_ids.txt').write_text('\n'.join(ids) + '\n')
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
                'SELECT source_id, ra, dec, parallax, pmra, pmdec, astrometry_origin FROM gaiadr4.gaia_source '
                'WHERE source_id IN (' + ','.join(dr4[i:i + B]) + ')')
        return
    if mode == 'score':
        ns = stamped_functions(repo)
        d = np.load(out / 'b3_e1c_capture.npz')
        nb = {}
        for p in sorted(d4.glob('01_dr3_neighbourhood_*.csv')):
            for r in csv.DictReader(open(p, newline='')):
                if str(r['probable_match']).strip().lower() in ('true', 't', '1'):
                    nb.setdefault(r['dr3_source_id'].strip(), []).append(r['source_id'].strip())
        g = {r['source_id']: r for p in sorted(d4.glob('02_gaia_source_*.csv')) for r in csv.DictReader(open(p, newline=''))}
        nul = lambda x: x is None or str(x).strip() == '' or str(x).strip().lower() in ('null', 'nan')
        res = dict(script_sha256=sha(__file__), mode='DR4', surveys={})
        for name in ('GALAH', 'APOGEE'):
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

            why = {}

            def survive(a, b):
                sa, sb = state(a), state(b)
                if sa[0] != 'ok' or sb[0] != 'ok':
                    k = 'unmatched' if 'unmatched' in (sa[0], sb[0]) else 'no_astrometry'
                    why[(a, b)] = k
                    return False
                dx = float(np.linalg.norm(sa[1] - sb[1])); dv = float(np.linalg.norm(sa[2] - sb[2]))
                ok = dx < 20 and dv < 3
                why[(a, b)] = 'survives' if ok else ('fails_dv' if dx < 20 else 'fails_dx')
                return ok

            sv = {}
            for tag, seed in (('C0', 17), ('C4', 1701)):
                why.clear()
                st, nsurv, nt = recompute(ns, d, name, tag, survive, seed)
                tally = {k: sum(v == k for v in why.values()) for k in ('survives', 'fails_dv', 'fails_dx', 'unmatched', 'no_astrometry')}
                sv[tag] = dict(stats=st, n_treatment_e1c=nt, n_surviving=nsurv, outcome=tally)
            c4n, c0n = sv['C4']['stats']['med_diff'], sv['C0']['stats']['med_diff']
            lo, hi = sv['C4']['stats']['boot_CI']
            ref = E1C[name]
            p1 = 'HOLDS' if c4n <= ref['C4'] else ('MISSES, E1c value inside new interval' if lo <= ref['C4'] <= hi
                                                    else 'MISSES, E1c value outside new interval')
            p2 = 'HOLDS' if c0n > ref['C0'] else 'MISSES'
            sv['prediction_1_C4_at_least_as_negative'] = p1
            sv['prediction_2_C0_moves_toward_C4'] = p2
            sv['C0_new_beyond_C4_E1c'] = bool(c0n > ref['C4'])
            sv['C0_new_minus_C4_new'] = round(c0n - c4n, 4)
            res['surveys'][name] = sv
        (out / 'b3_dr4_result.json').write_text(json.dumps(res, indent=1) + '\n')
        print(json.dumps(res, indent=1))
        return
    raise SystemExit('unknown mode')


if __name__ == '__main__':
    main()
