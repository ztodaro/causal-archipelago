# B3 follow-up 2: fake pairs or blurrier pairs? (spec, 4 December 2026)

Exploratory. Written after the dropout test (`B3-DROPOUT-RESULT-2026-12-04.md`) and before any measurement error or signal-to-noise value was read. It uses only data already in the repository. It changes no earlier verdict.

## Question

In the dropout test, pairs that failed DR4 re-selection showed no beyond-orbit chemical similarity, while survivors did. The dropouts are farther away, so their abundances may be measured less precisely, and noise pulls any similarity toward zero. Does the gap between dropouts and survivors survive when they are compared at the same measurement precision?

## Precision of a pair

For each star, the measurement error of [Fe/H] is taken from the same survey row that `e1c_run.py`'s `load_survey()` kept: the valid row with the highest signal-to-noise, the first such row on ties. The error columns are `e_fe_h` in `e1b_galah.csv` and `FE_H_ERR` in `e1b_apogee.csv`.

The pair's precision is σ_pair = √(e₁² + e₂²).

Gate: for every star in the captured E1c arrays, the row chosen this way must give exactly the captured [Fe/H]. If it does not, nothing is reported. Pairs whose σ_pair is not finite are left out and counted.

## Groups

As in the dropout test, on the C4 tier. **D** is the pairs that failed dx or dv with DR4; **S** is the survivors. Outcomes come from `b3_dropout.py` and must reproduce the scored tallies.

## Statistic

The D and S pairs together are split into five strata at the quintiles of σ_pair. Within each stratum, excess(D_k) and excess(S_k) are computed as in E1c, each group with its own E1c control pairs.

Δ_adj = Σ_k w_k (excess(D_k) − excess(S_k)), with w_k = n(D_k) / n(D).

This compares the dropouts with survivors measured as precisely as they are. The interval comes from the same joint star-weighted bootstrap as the dropout test: 1,000 draws, seed 20261205. A draw in which any stratum's group has zero weight is skipped and counted.

## Reading (per survey, C4 tier)

The raw gap from the dropout test is Δ_raw (GALAH +0.047, APOGEE +0.034).

| Δ_adj interval | Δ_adj point | Reading |
| --- | --- | --- |
| excludes 0, Δ_adj > 0 | — | **FAKE PAIRS**: the gap survives at matched precision |
| includes 0 | at most ½ Δ_raw | **BLUR**: matching precision removes most of the gap |
| includes 0 | above ½ Δ_raw | **UNDETERMINED**: the gap persists but is within the noise |
| excludes 0, Δ_adj < 0 | — | **REVERSED** |

## Also reported, not read

- Median σ_pair and median signal-to-noise of D and S.
- excess(S) in each precision stratum: how much survivors' similarity fades as measurements get blurrier.
- The same Δ_adj with strata built on the pair's lower signal-to-noise instead of σ_pair.
- The C0 tier.

Script: `b3_precision.py`. Both files are hashed and timestamped before it runs. Written by Claude (Anthropic).
