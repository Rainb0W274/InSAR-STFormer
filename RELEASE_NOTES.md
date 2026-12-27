# InSAR-STFormer 0.19.0 · candidate release notes

*When local gains vanish in 360-day InSAR displacement forecasts*

## What a reader can verify

A correction to the within-block forecast reduced its component of squared error in all four later windows. Final 360-day MAE improved in only two, one by about 0.000052 mm. The frozen candidate lost 146 of 368 required primary comparisons. Both regions failed the original criterion.

- [Technical report](research/report.pdf), [Chinese summary](research/SUMMARY.zh.md), [research history](research/evidence.csv), editable text and reproducible graphics.
- A standard-library report from bundled aggregate records. Full synthetic training and per-device comparison require no provider products.
- Separate CPU, non-reference Windows CUDA and reference profiles. The existing reference conditions for later windows are unchanged.
- A read-only GitHub Actions workflow for Windows, Linux and macOS. Linux includes an end-to-end synthetic run. See [what was actually verified](VALIDATION.md).

## Scope

The software targets a previously evaluated, fixed-archive research problem. The two regions use different displacement components. The later windows are already known. Spatial holdouts, real-time vintage claims and causal explanations are outside scope. The original software uses [MIT](LICENSE). Original research reports and figures use [CC BY 4.0](RIGHTS.md). [Provider attribution](SOURCES.md) remains separate. No raw products, point-level outputs or trained weights are distributed.

No publication, peer review, DOI registration or successful hosted CI run is claimed in this candidate.
