# B3 follow-up 3: does DR4 dropout status mean more than wide separation? (spec, 4 December 2026)

Exploratory. Written after the literature check (`B3-LITERATURE-CHECK-2026-12-04.md`) and before any separation of dropouts or survivors was looked at. It uses only data already in the repository. It changes no earlier verdict.

## Question

The literature already shows that comoving pairs at wider separation are more often chance alignments. Most DR4 dropouts failed the 20 pc separation limit, so they may simply be the widest pairs. Compared with survivors at the same DR3-era separation, do dropouts still show less beyond-orbit chemical similarity?

## Separation of a pair

dx_E1c is the 3D separation of the two stars in E1c's own phase-space arrays (`b3_e1c_capture.npz`), which used the surveys' Gaia DR3 astrometry. dv_E1c is the matching velocity difference.

## Groups

As in the dropout test, on the C4 tier. **D** is the pairs that failed dx or dv with DR4; **S** is the survivors. Outcomes come from `b3_dropout.py` and must reproduce the scored B3 tallies.

## Strata

The five strata are cut at the quintiles of dx_E1c over D, with the outer edges extended to the minimum and maximum over D and S together. Any stratum with fewer than 10 pairs of D or of S is merged with its neighbour (the next stratum for the first, the previous one otherwise), repeating until none remains. The final strata are reported.

## Statistic

Δ_sep = Σ_k w_k (excess(D_k) − excess(S_k)), with w_k = n(D_k) / n(D). Each excess is the stamped E1c statistic, with each group's own E1c control pairs.

The interval comes from the same joint star-weighted bootstrap as the two earlier follow-ups: 1,000 draws, seed 20261206. A draw in which any group has zero weight is skipped and counted.

## Reading (per survey, C4 tier)

Δ_raw is the gap from the dropout test (GALAH +0.047, APOGEE +0.034).

| Δ_sep interval | Δ_sep point | Reading |
| --- | --- | --- |
| excludes 0, Δ_sep > 0 | — | **DR4 ADDS INFORMATION**: the gap survives at matched separation |
| includes 0 | at most ½ Δ_raw | **KNOWN TREND**: separation explains most of the gap |
| includes 0 | above ½ Δ_raw | **UNDETERMINED** |
| excludes 0, Δ_sep < 0 | — | **REVERSED** |

## Also reported, not read

- Median dx_E1c and dv_E1c of D and S.
- excess(S) in each stratum: whether survivors' similarity itself fades with separation, the known trend checked with orbit-matched controls.
- The same statistic using only the dx failures as D.
- The same statistic stratified on dv_E1c instead of dx_E1c.
- The C0 tier.

Script: `b3_separation.py`. Both files are hashed and timestamped before it runs. Written by Claude (Anthropic).
