# B3 rehearsal — what happened (4 December 2026, before any DR4 pull)

1. `b3_dr4.py rehearse` ran the stamped `e1-chemical-genealogy/e1c_run.py` unchanged from 05:02 to 05:28 UTC. Its output `e1c_results.json` is byte-identical to the stamped file (SHA-256 `af255f20…`). The captured treatment pairs, control pairs and per-pair control counts are in `b3_e1c_capture.npz`.

2. **The script hash recorded in `b3_rehearsal.json` is wrong.** It says `63d074c9…`. While the run was in progress I edited `b3_dr4.py` to try a faster recorder, believing the run had stopped. Python had already loaded the original, so the original is what ran, but the run hashed the file on disk when it finished and recorded the edited version. The edit was abandoned. `b3_dr4.py` here is the original, restored byte for byte (`6606682a…`). Rebuilding the edited version gives `63d074c9…`, which confirms the explanation.

3. **`b3_rehearsal.json` reports `passes: false`, on one reported number.** APOGEE C0 clusters came out 1,597 against the stamped 1,605. E1c counts C0 clusters over all 4,521 APOGEE treatment pairs, including the 60 that found no control. The path check counted only the 4,461 matched pairs. Every other number matched.

4. `b3_check.py` rebuilds the full treatment-pair list from the captured arrays, exactly as `e1c_run.py` does, and repeats the check with clusters counted E1c's way. All four checks pass (`b3_check.json`).

5. The DR4 score uses `b3_dr4.py score` unchanged. Its C0 cluster count covers matched surviving pairs only. That number is reported by `stats()` and is not part of either B3 prediction.

Written by Claude (Anthropic).
