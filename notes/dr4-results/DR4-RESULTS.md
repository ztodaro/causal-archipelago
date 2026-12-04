# Gaia DR4 results

One section per item, in the order of `notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md`. Each item is scored once under its frozen rule. Corrections are appended with a date and never replace a number. Each item's full result sits in its own file, which is hashed and timestamped when it is written and is not edited afterwards.

## Scorecard

| Item | Frozen prediction | Outcome |
| --- | --- | --- |
| J1749 | Amendment 5 closing rule for one star | Binary, blend or kinematic non-member (epoch scatter 6.64 km/s; mean velocity agrees) |
| B2 | 218 to 221 of 221 GOLD stars stay in the window | **Missed**: 203. Two left at the edge; 16 had no single-star DR4 astrometry or no match, 15 of them binaries |
| B1 | R3 candidates agree with the Crius 227 prediction above chance | **Held**: 16 of 22, against about 2.6 by chance |
| B3 | Orbit-matched excess at least as strong after DR4 re-selection | **Held** in GALAH and APOGEE |
| B3 | Unmatched excess moves toward the orbit-matched one | **Missed** in GALAH and APOGEE |
| B4-a | DR4 Newtonian anchor below 1.115 | **Held**: 1.022 |
| B4-a | DR4 ratio inside the Newtonian anchor, outside the MOND-scale one | **Held**: 1.017 [0.967, 1.062] |

Not scored: B3's purity number (withdrawn with E10b by Amendment 5) and B4-b (no DR4-selected wide-binary catalogue yet).

Every item was rehearsed on DR3 data and stamped before its DR4 pull. Every script, analysis and write-up here is by Claude (Anthropic) at the owner's instruction; no second author has reviewed them.

## J1749 — scored 4 December 2026

**Call: Binary, blend or kinematic non-member.**

The epoch radial-velocity RMS is 6.64 km/s over 42 valid transits, above the rule's 5.0 km/s line. The mean velocity agrees with the prediction (ΔRV 1.40 km/s) and DR4's binary flag is 0. On this star the rule cannot tell a companion from rotation or activity scatter.

Full result: `j1749/J1749-RESULT-2026-12-04.md`. Hashes: `j1749/J1749-RESULT-SHA256.txt`.

## B2 — scored 4 December 2026

**203 of 221 GOLD stars are inside the Tier-2 window with DR4 astrometry. The forecast of 218 to 221 missed, and the count is below the 215 line.**

Two stars left the window, both at the edge of the radial-action limit. Thirteen have no single-star astrometry in `gaia_source` and three are unmatched; DR4 treats 15 of those 16 as binaries. On the 205 stars that could be tested, 203 stayed inside (99.0%, against a forecast mean of 99.4%). Removing every star with a non-zero binary flag leaves 191.

Full result: `b2/B2-RESULT-2026-12-04.md`. Hashes: `b2/B2-RESULT-SHA256.txt`.

## B1 — scored 4 December 2026

**Tier: ABOVE chance. 16 of 22 R3 candidates have DR4 velocities within 3 km/s of the Crius 227 prediction; about 2.6 would be expected among motion-matched field stars.**

Of the 17 candidates DR4 could test, 16 agree; one misses by 0.003 km/s. The other five lack a DR4 velocity, a match or a clean binary flag. All 22 had DR3 velocities and 21 already agreed, so this confirms coherence at DR4 precision rather than testing it for the first time. The conditional chance rate rests on 17 field stars.

Full result: `b1/B1-RESULT-2026-12-04.md`. Hashes: `b1/B1-RESULT-SHA256.txt`.

## B3 — scored 4 December 2026

**Prediction 1 (the orbit-matched C4 excess is at least as negative in the DR4-surviving pairs) HOLDS in both surveys. Prediction 2 (the unmatched C0 excess moves toward C4) MISSES in both.**

GALAH C4 −0.0547 → −0.0771 and C0 −0.1011 → −0.1204; APOGEE C4 −0.0326 → −0.0374 and C0 −0.1034 → −0.1048. About 40% of pairs drop out, mostly at the 20 pc separation limit, where line-of-sight parallax noise dominates. Both statistics moved together, so the gap between them barely changed. The purity number is not scored (Amendment 5).

Full result: `b3/B3-RESULT-2026-12-04.md`. Hashes: `b3/B3-RESULT-SHA256.txt`.

## B4-a — scored 4 December 2026

**Both predictions hold. On the same 12,718 pairs, the DR4 ratio is 1.017 [0.967, 1.062], against a DR4 Newtonian anchor of 1.022 [0.978, 1.065] and a MOND-scale anchor of 1.222 [1.168, 1.274].**

On DR3 the ratio was 1.104, where the noise model said Newtonian gravity would put it. DR4's velocity errors in the decision bin are about a third of DR3's, and the ratio fell by about the amount the model predicted. The flicker-bin excess is gone too. This is a same-pairs rerun, not a new sealed test, and the triple-star model remains unvalidated. B4-b, a DR4-selected sample, is deferred.

Full result: `b4/B4-RESULT-2026-12-04.md`. Hashes: `b4/B4-RESULT-SHA256.txt`.
