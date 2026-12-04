# B3 follow-up: did DR4 drop fake pairs, or reshuffle real ones? (spec, 4 December 2026)

Exploratory. Written after B3 was scored and before this comparison was computed. It uses only data already pulled and hashed for B3; nothing new is downloaded. It changes no B3 verdict.

## Question

About 40% of the E1c treatment pairs failed DR4 re-selection. If those pairs were chance alignments (unrelated stars that looked comoving through DR3 noise), they should be chemically no more alike than their controls. If they were real comoving pairs pushed just past the 20 pc or 3 km/s line by measurement noise, they should be about as alike as the survivors.

## Groups

For each survey, among the E1c C4 treatment pairs (S_min = 300 pc), with each pair's DR4 outcome exactly as `b3_dr4.py score` assigns it:

- **S, survivors:** pairs that pass dx < 20 pc and dv < 3 km/s with DR4.
- **D, kinematic dropouts:** pairs that fail dx or dv with DR4.
- **Data dropouts:** pairs with an unmatched star or a star without DR4 astrometry. Reported only.

Gate: the per-pair outcomes must reproduce the C0 and C4 tallies in `b3_dr4_result.json` exactly. If not, nothing is reported.

## Statistic

For a group, the excess is the stamped E1c statistic: median |d[Fe/H]| of its treatment pairs minus the median over the control pairs those treatment pairs received in E1c.

Δ = excess(D) − excess(S). A positive Δ means the dropouts are less alike than the survivors.

Intervals come from the stamped star-weighted bootstrap of `e1c_run.py` (`stats()`), 1,000 draws, extended to the difference. Each draw resamples the union of stars in both groups once, and both excesses are computed with the same weights. Seed 20261204.

## Reading (per survey, C4 tier)

| Δ interval | excess(D) interval | Reading |
| --- | --- | --- |
| excludes 0, Δ > 0 | includes 0 | **PURIFICATION**: dropouts look like unrelated stars |
| includes 0 | excludes 0 | **RESHUFFLING**: dropouts look like survivors |
| excludes 0, Δ > 0 | excludes 0 | **MIXED**: dropouts partly real |
| includes 0 | includes 0 | **UNDETERMINED**: too few pairs to tell |
| excludes 0, Δ < 0 | any | **REVERSED**: dropouts more alike than survivors |

## Also reported, not read

- The same comparison on the C0 tier.
- fails_dx and fails_dv dropouts separately.
- The data dropouts' excess.
- Median distance of the stars in each group, as a rough check on whether the survivors are simply better measured.

Script: `b3_dropout.py`. Both files are hashed and timestamped before it runs. Written by Claude (Anthropic).
