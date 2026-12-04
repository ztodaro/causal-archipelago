# B3 follow-up 2: fake pairs or blurrier pairs? — result (4 December 2026)

Exploratory, under `B3-PRECISION-SPEC-2026-12-04.md`, stamped at 20:43:02 UTC before any error or signal-to-noise value was read. It changes no earlier verdict.

Gate: for every star, the survey row chosen as `load_survey()` chooses it reproduces the captured [Fe/H] exactly, and the outcome tallies reproduce the scored B3 tallies, in both surveys and both tiers. No pair was left out for a missing error.

## The pre-declared reading (C4 tier)

| Survey | Raw gap (dropout test) | Gap at matched precision | Reading |
| --- | --- | --- | --- |
| GALAH | +0.047 [+0.002, +0.089] | +0.043 [−0.003, +0.095] | **UNDETERMINED** |
| APOGEE | +0.034 [−0.007, +0.076] | +0.038 [−0.009, +0.081] | **UNDETERMINED** |

A positive gap means the dropped pairs are less chemically alike than the survivors, beyond what their shared orbits explain.

## The finding behind the reading

**The dropouts are not measured less precisely than the survivors.**

| | GALAH dropouts | GALAH survivors | APOGEE dropouts | APOGEE survivors |
| --- | --- | --- | --- | --- |
| Median pair error σ_pair (dex) | 0.0845 | 0.0848 | 0.0112 | 0.0104 |
| Median lower signal-to-noise of the pair | 59.7 | 59.8 | 126.8 | 132.4 |

The dropouts are 15 to 25% farther away, yet their spectra are as good as the survivors'. So matching on precision barely moves the gap: 0.047 to 0.043 in GALAH, 0.034 to 0.038 in APOGEE. Stratifying on signal-to-noise instead gives +0.049 [−0.002, +0.091] and +0.033 [−0.010, +0.084].

The reading is UNDETERMINED because stratifying adds noise. GALAH's interval, which only just cleared zero before, now only just includes it. The point estimates did not shrink.

## What this changes

- **Blur is unlikely to explain the gap.** The dropout test's main caveat was that the dropouts' chemistry might simply be measured worse. By the surveys' own errors and signal-to-noise, it is not.
- **The fake-pair reading is still not established at 95%** in either survey. Both point estimates say the dropped pairs show little or no similarity beyond what their orbits explain, and the survivors do. Neither interval excludes zero.
- **GALAH's quoted errors span a narrow range** (0.077 to 0.099 dex), so its σ strata separate weakly. The signal-to-noise strata, which span more, give the same answer.

## Reported, not read

- C0 tier at matched precision: GALAH +0.051 [+0.007, +0.090]; APOGEE −0.001 [−0.024, +0.018]. As in the dropout test, the APOGEE dropouts look as related as the survivors against random stars.
- By stratum (C4, σ_pair), survivors keep their excess in every stratum except APOGEE's noisiest fifth (−0.004). In both surveys the noisiest fifth of dropouts shows no similarity at all (+0.028 and +0.063).

## Where this leaves the thread

The dropped pairs look like stars that share an orbit but not a birth, and measurement blur doesn't explain that. Neither survey on its own has enough dropped pairs to make it firm. Pooling the two surveys, or using a DR4-selected comoving sample with more pairs, would. Either needs its own spec.

Script: `b3_precision.py`. Output: `b3_precision_result.json`. Written by Claude (Anthropic); no second author has reviewed it.
