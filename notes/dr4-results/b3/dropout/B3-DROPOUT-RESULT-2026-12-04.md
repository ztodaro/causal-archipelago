# B3 follow-up: dropouts versus survivors — result (4 December 2026)

Exploratory, under `B3-DROPOUT-SPEC-2026-12-04.md`, stamped at 20:35:40 UTC before the comparison was computed. It uses only the B3 data already pulled. It changes no B3 verdict.

Gate: the per-pair outcomes reproduce the scored B3 tallies exactly, in both surveys and both tiers.

## The pre-declared reading (orbit-matched comparison, C4)

| Survey | Dropouts' excess | Survivors' excess | Dropouts minus survivors | Reading |
| --- | --- | --- | --- | --- |
| GALAH | −0.030 [−0.061, +0.010], 252 pairs | −0.077 [−0.101, −0.041], 517 pairs | +0.047 [+0.002, +0.089] | **PURIFICATION** |
| APOGEE | −0.003 [−0.040, +0.036], 185 pairs | −0.037 [−0.054, −0.018], 639 pairs | +0.034 [−0.007, +0.076] | **UNDETERMINED** |

Excess is the median iron-abundance difference of the pairs minus that of their E1c control pairs, in dex. More negative means more alike.

In GALAH, the pairs DR4 dropped are no more alike than orbit-matched strangers, and clearly less alike than the survivors. The interval for the difference only just clears zero. In APOGEE the point estimates lean the same way (dropouts near zero, survivors not), but the difference is within the noise.

## Reported, not read

Against unmatched controls (C0), the dropouts still look related:

| Survey | Dropouts' excess | Survivors' excess | Dropouts minus survivors |
| --- | --- | --- | --- |
| GALAH | −0.068 [−0.098, −0.034] | −0.120 [−0.137, −0.096] | +0.053 [+0.011, +0.087] |
| APOGEE | −0.111 [−0.131, −0.089] | −0.105 [−0.121, −0.089] | −0.006 [−0.027, +0.016] |

- Most kinematic dropouts failed on separation: 198 of 252 in GALAH and 137 of 185 in APOGEE (C4). Splitting dx and dv failures changes nothing; the dv groups are too small to read.
- Dropouts are farther away than survivors. Median distance in C4: GALAH 433 pc against 346 pc; APOGEE 255 pc against 219 pc.
- Pairs lost for data reasons (no match or no DR4 astrometry) keep negative point estimates in both tiers, but two of their four intervals include zero (GALAH C4, APOGEE C0).

## What the pattern suggests

The two tiers together fit one picture. The dropouts look like stars that share an orbit but not a birth. They resemble each other more than random stars do (C0), but no more than other stars on the same orbit (C4). That is what chance pairs drawn from the same stream of field stars would look like.

If that holds, DR4 did remove fake pairs, at least in GALAH. It also explains why the unmatched comparison didn't move toward the orbit-matched one: the fakes carried orbit similarity, which C0 counts and C4 does not.

## What it does not show

- **Precision is not ruled out.** The dropouts are 15 to 25% farther away, so their abundances are probably noisier. Noise pulls any excess toward zero even for real pairs. Controls were matched on distance within 150 pc, temperature and gravity, which limits this but does not remove it.
- **The GALAH reading is marginal,** and APOGEE does not confirm it at 95%.
- **It is post hoc.** The rule was fixed before computing, but the question was chosen after seeing B3.

## The sharper next test

Both survey files carry per-star abundance errors and signal-to-noise (`e_fe_h` and `snr` in GALAH; `FE_H_ERR` and `SNR` in APOGEE). Matching dropouts and survivors on those, or weighting by them, would separate purity from precision. It needs its own spec, written before it runs.

Script: `b3_dropout.py`. Output: `b3_dropout_result.json`. Written by Claude (Anthropic); no second author has reviewed it.
