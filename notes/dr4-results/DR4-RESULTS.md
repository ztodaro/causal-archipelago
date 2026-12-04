# Gaia DR4 results

One section per item, in the order of `notes/dr4-freeze/DR4-RUN-SPEC-2026-12-02.md`. Each item is scored once under its frozen rule. Corrections are appended with a date and never replace a number. Each item's full result sits in its own file, which is hashed and timestamped when it is written and is not edited afterwards.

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

## B4 — not yet run
