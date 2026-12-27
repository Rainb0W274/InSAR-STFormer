# Two checks on the interpretation of net MAE

These are post-hoc views of fixed forecast errors. We adapted the [quantity and allocation definitions of Pontius, chapters 8 and 9](https://doi.org/10.1007/978-3-030-70765-1). The observations within each stratum are four increments at the same site. The original geography of the site is irrelevant to these two identities.

For one forecast origin, one run and the common scored population let E be the sum of the four signed forecast errors at each site. Errors are prediction minus observation. Define A as mean absolute E, b as mean E and P as mean absolute error per step. All terms are in mm.

- R = A − |b|. This equals twice the smaller of the site averages of the positive part of E and the positive part of −E. It is the gap above the lower bound for fixed scored bias.
- T = 4P − A. This measures cancellation within each site when summing the four errors. It vanishes if every site's errors all have one sign within that site.
- 4P = |b| + R + T. The terms correspond to quantity, allocation across sites and allocation within sites after multiplying the mean per-step quantities by four. Neither R nor T identifies a physical source. Geographic blocks enter a separate MSE decomposition.

For a reference minus a candidate, net gain is the difference in absolute bias plus the difference in R. Equivalently it is four times the step gain minus the difference in T. Do not sum those two expressions. Every calculation precedes seed averaging. A single-run reference has the same mean as repeating it for each candidate seed.

| File | Interpretation |
|---|---|
| [matched.csv](tables/matched.csv) | Four later origins, F.G minus F.LM. The scoring counts, spatial ranges and fields for seeds 42, 123 and 2026 accompany the mean gains. The within, between and regional gains add to the total MSE gain in mm². The separate net MAE gain is in mm. The observed mean is minus the bias of zero change. The F.LM mean adds its bias to that observed mean. Means refer to scored sites. |
| [runs.csv](tables/runs.csv) | One row per original method-run and origin, 396 total. Blank seed denotes an unlabeled single run, 43 denotes boosting. The other runs use 42, 123 and 2026. four_step_mm is 4P. |
| [pairs.csv](tables/pairs.csv) | Each of 184 primary and 52 secondary net pairs once within its family. Sixteen net comparisons belong to both. All differences are reference minus candidate. four_step_gain_mm is 4∆P. R_difference_mm and T_difference_mm are changes in cancellation, with no inherent preference. |

All three spatial terms use the same population within an origin. Even when the total MSE improvement equals the within-block improvement, MAE can increase. At Marand 2022 the two squared measures improved by 0.667558 mm² on average. Only one seed improved on either squared measure. The average net MAE gain was negative. Block resampling reweights scored errors without training a new model. It cannot bound the gain in a new year.

For NCP 2024 the F.G to F.LM change has ∆R of zero at reported precision. The net gain of 0.0000521 mm matches the change in mean absolute bias. Both forecasts preserve the full history mean. Only 18,941 of 18,956 histories contributed to scoring. A zero-sum correction on the original population need not sum to zero on the scored subset. No omitted site's actual future value is known from this argument.

For Marand 2022, the direct ridge reference to F.LM change gives 4∆P of +0.663603 mm and ∆T of +7.422305 mm. Thus net gain is −6.758702 mm. Full history coverage of this score makes the two sources of apparent improvement distinct.

The [builder](build.py) recomputes the two identities in 42-digit decimal arithmetic from serialized per-run values before averaging. Very small negative remainders within the 1e-9 mm arithmetic tolerance are retained. This precision is a calculation convention and gives no claim of instrument accuracy. The [comparison table](tables/contrasts.csv) records the original full-precision floating gains, split by role. Its low_mm and high_mm fields are the original within-origin spatial sensitivity quantiles. The number of blocks whose gain exceeds the numerical threshold is reported separately from the number of scored blocks.
