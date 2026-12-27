# InSAR-STFormer 1.0.0

**First public research release.** The distribution version identifies the combined software, report and evidence. Its frozen Python package remains at 0.19.0 to preserve the implementation, dependency lock and execution fingerprints validated previously.

## Results retained

Both regions failed the all-controls rule. F.LM improved on F at four later origins on both metrics and lost 146 of 368 primary comparisons across all references. The research narrative reports these failures, the results against simpler methods and the limitations of the retrospective calendar. No new blind test was run.

## Changes since the private 0.19.0 review

- The [English](README.md) and [Chinese](README.zh.md) guides distinguish aggregate arithmetic, synthetic experiments and a replay of known dates. The [Chinese summary](research/SUMMARY.zh.md) covers the same examples as the [technical report](research/report.pdf).
- A [matched comparison table](research/tables/matched.csv) separates within-block MSE, total MSE and net MAE. It preserves per-seed gains and the archived spatial ranges. A [mean change plot](research/figures/bias.svg) shows product and forecast means on identical scoring sites. These are post-hoc views of the existing aggregates. The original results, three prior tables and decision rule are unchanged.
- Six vector plots and four tables can be regenerated with [the research builder](research/README.md). The [validation record](VALIDATION.md) separates prior hosted CPU checks from this release's offline checks.
- [AI disclosure](AI_USE.md) documents design, execution, analysis, writing and internal technical checks. Author-masked AI review has shared limitations. No external peer review or independent team replication is claimed.

## Scope and reuse

Only the frozen H4 path is distributed. Product archives, individual predictions, weights, historical run logs and the original custody mechanism are excluded. The earlier calendar and physically broader source containers limit operational claims. Spatial reserves remain excluded. See [sources](SOURCES.md), [rights](RIGHTS.md) and [how to cite this version](CITATION.md). This is an open research software release with a technical report. No journal publication is claimed.
