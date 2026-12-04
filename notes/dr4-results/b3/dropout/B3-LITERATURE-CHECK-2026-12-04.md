# B3 follow-ups: literature check (4 December 2026)

One lane: web search and reading of the papers below, by Claude (Anthropic). Under the project's own novelty rule this is not enough for a novelty claim. A search from a different model family is still required.

## Already published

- **Comoving-pair samples contain unrelated field pairs, and more of them at wider separation.** Kamdar et al. (2019, ApJL 884, L42) put the field-pair contamination of a 2–20 pc, Δv < 1.5 km/s selection at about 20% in simulation. Nelson et al. (2021, ApJ 921, 118) find far comoving pairs less homogeneous than close ones and attribute the tail to chance-alignment interlopers, estimating 73 ± 22% conatal. Yong et al. (2023, C3PO I) find a break near 10⁶ AU (about 5 pc): most pairs inside it are homogeneous, few outside it are, and they attribute the far pairs mainly to chance alignments.
- **A newer Gaia release reshuffles comoving-pair membership.** Nelson et al. (2021) moved from DR2 to eDR3 astrometry and report that some pairs then fell outside their velocity cut and that close-pair separations shrank. They do not report the chemistry of the pairs that left the cuts.
- **Stars on similar orbits have similar metallicities without shared birth.** Coronado et al. (2020, MNRAS 495, 4098) quantify this in action-angle space. It is the effect the C4 controls are built to remove.
- **No trend of homogeneity with velocity difference below 4 km/s** (Yong et al. 2023).

## Not found

- A chemical test of pairs that drop out when re-selected with a newer Gaia release.
- Any comoving-pair chemistry study using orbit-matched controls rather than random field pairs. Nelson et al. compare with random pairs matched in temperature and gravity.
- Anything using Gaia DR4, which is two days old.

## What this changes

The dropout finding probably restates a known trend. Most dropouts failed the 20 pc separation limit, so they were likely the widest pairs in DR3, and the literature already shows wide pairs are mostly chance alignments. The open question is whether DR4 status says anything beyond DR3 separation. A test that compares dropouts with survivors at matched DR3 separation answers it.

- **If the gap survives matching:** re-selection under a new release identifies contaminants that separation alone does not. A modest methods point at most.
- **If it vanishes:** the dropout result is the known separation trend, and the thread closes.

## References

- Kamdar, H. et al. 2019, "Stars that Move Together Were Born Together", ApJL 884, L42. arXiv:1904.02159
- Nelson, T. et al. 2021, "Distant Relatives: The Chemical Homogeneity of Comoving Pairs Identified in Gaia", ApJ 921, 118. arXiv:2104.12883
- Yong, D. et al. 2023, "C3PO: Towards a complete census of co-moving pairs of stars. I.", arXiv:2309.01546
- Coronado, J. et al. 2020, "From birth associations to field stars: mapping the small-scale orbit distribution in the Galactic disc", MNRAS 495, 4098. arXiv:2002.09496
