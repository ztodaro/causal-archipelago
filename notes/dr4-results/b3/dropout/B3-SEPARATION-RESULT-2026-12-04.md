# B3 follow-up 3: separation-matched result (4 December 2026)

Exploratory, under `B3-SEPARATION-SPEC-2026-12-04.md`, stamped at 20:50:09 UTC before the comparison was computed. It changes no earlier verdict.

Gate: the outcome tallies reproduce the scored B3 tallies in both surveys and both tiers. In every comparison all five strata kept at least 10 pairs per group, so none was merged.

## The pre-declared reading (C4 tier)

| Survey | Raw gap | Gap at matched DR3-era separation | Half of raw | Reading |
| --- | --- | --- | --- | --- |
| GALAH | +0.047 | +0.025 [−0.031, +0.088] | 0.024 | **UNDETERMINED** |
| APOGEE | +0.034 | +0.030 [−0.020, +0.089] | 0.017 | **UNDETERMINED** |

GALAH sits on the line: matching on separation cut the gap almost exactly in half (0.0249 against a threshold of 0.0236). One step lower and the reading would have been KNOWN TREND. In APOGEE, matching barely changed the gap, but its interval was wide to begin with.

## What separation does

The dropouts were the wider pairs, as the literature led us to expect. Median DR3-era separation: 16.9 pc for dropouts against 12.4 pc for survivors in GALAH, and 17.3 against 13.4 pc in APOGEE. Their velocity differences were also slightly larger (2.4 against 2.0 km/s).

Among survivors, beyond-orbit similarity fades with separation in GALAH:

| GALAH separation (pc) | 0.2–12.3 | 12.3–15.7 | 15.7–17.6 | 17.6–19.0 | 19.0–20.0 |
| --- | --- | --- | --- | --- | --- |
| Survivors' excess | −0.096 | −0.045 | −0.063 | −0.046 | −0.008 |

APOGEE shows no clear trend (−0.053, −0.021, +0.007, −0.050, −0.051). With orbit-matched controls, GALAH reproduces the published finding that wider comoving pairs are less often related; APOGEE does not clearly show it.

## Reported, not read

- Only the dx failures as dropouts: GALAH +0.021 [−0.035, +0.082]; APOGEE +0.030 [−0.027, +0.105].
- Stratified on velocity difference instead: GALAH +0.020 [−0.038, +0.072]; APOGEE +0.025 [−0.028, +0.074].
- C0 tier, by separation: GALAH +0.033 [−0.010, +0.081]; APOGEE −0.008 [−0.027, +0.013].

## Where the three follow-ups leave the thread

1. The pairs DR4 dropped show less beyond-orbit chemical similarity than the survivors. The point estimates agree in both surveys, but the difference is never firm at 95%.
2. Measurement precision does not explain it: dropouts and survivors are measured equally well.
3. Separation explains about half of it in GALAH and little in APOGEE. In both, what remains is within the noise.

What survives is a lean, not a finding. Published work already establishes that wider comoving pairs are more often chance alignments (`B3-LITERATURE-CHECK-2026-12-04.md`). Whether a new Gaia release flags contaminants beyond what separation already says cannot be settled with these samples. A much larger comoving sample selected on DR4 itself could settle it. On present evidence it would be a methods footnote, not a discovery.

Script: `b3_separation.py`. Output: `b3_separation_result.json`. Written by Claude (Anthropic); no second author has reviewed it.
