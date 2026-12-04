"""B3 rehearsal check, written after b3_dr4.py's rehearsal and before any DR4 pull.

b3_dr4.py's rehearsal reproduced e1c_results.json byte for byte, but its own
path check failed on one reported number: APOGEE C0 clusters, 1,597 against
1,605. E1c's C0 counts clusters over every treatment pair (4,521 in APOGEE),
including the 60 that found no control; the path check counted only the
4,461 matched ones. GALAH matched all 1,288, so it agreed.

This check rebuilds the full treatment-pair list from the captured phase-space
arrays exactly as e1c_run.py does (cKDTree pairs within 25 pc, then dx < 20 pc
and dv < 3 km/s) and repeats the path check with C0 clusters counted that
way. The cluster count is reported by stats() and is not part of either B3
prediction; the DR4 score is left to b3_dr4.py unchanged.

Usage: python b3_check.py REPO OUTDIR
"""
import importlib.util, json, sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def main():
    repo, out = sys.argv[1], Path(sys.argv[2])
    spec = importlib.util.spec_from_file_location('b3_dr4', out / 'b3_dr4.py')
    b3 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b3)
    ns = b3.stamped_functions(repo)
    d = np.load(out / 'b3_e1c_capture.npz')
    stamped = json.loads((Path(repo) / 'e1-chemical-genealogy/e1c_results.json').read_text())
    res = dict(b3_dr4_sha256=b3.sha(out / 'b3_dr4.py'), capture_sha256=b3.sha(out / 'b3_e1c_capture.npz'), surveys={})
    ok = True
    for name in ('GALAH', 'APOGEE'):
        P, Vv, n_s = d[f'{name}_P'], d[f'{name}_Vv'], int(d[f'{name}_n_s'])
        pairs = cKDTree(P).query_pairs(25.0, output_type='ndarray')
        dx = np.linalg.norm(P[pairs[:, 0]] - P[pairs[:, 1]], axis=1)
        dv = np.linalg.norm(Vv[pairs[:, 0]] - Vv[pairs[:, 1]], axis=1)
        treat = pairs[(dx < 20) & (dv < 3)]
        ncl_all = ns['eff_clusters'](treat, n_s)
        matched = {tuple(map(int, x)) for x in d[f'{name}_C0_t_pairs']}
        all_set = {tuple(map(int, x)) for x in treat}
        sv = dict(n_treatment_all=int(len(treat)), n_matched_C0=len(matched),
                  matched_subset_of_all=matched <= all_set, C0_clusters_all=int(ncl_all),
                  stamped_C0_clusters=stamped['surveys'][name]['C0']['clusters'])
        st0, _, _ = b3.recompute(ns, d, name, 'C0', lambda a, b: True, 17)
        st4, _, _ = b3.recompute(ns, d, name, 'C4', lambda a, b: True, 1701)
        r0, r4 = stamped['surveys'][name]['C0'], stamped['surveys'][name]['C4']
        sv['C0_match'] = (st0['med_diff'] == r0['med_diff'] and st0['treat'] == r0['treat']
                          and st0['controls'] == r0['controls'] and ncl_all == r0['clusters'])
        sv['C4_match'] = (st4['med_diff'] == r4['med_diff'] and st4['treat'] == r4['treat']
                          and st4['controls'] == r4['controls'] and st4['clusters'] == r4['clusters'])
        ok = ok and sv['C0_match'] and sv['C4_match'] and sv['matched_subset_of_all']
        res['surveys'][name] = sv
    res['passes'] = bool(ok)
    (out / 'b3_check.json').write_text(json.dumps(res, indent=1) + '\n')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
