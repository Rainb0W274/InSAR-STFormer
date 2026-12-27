# When local gains vanish in 360-day InSAR displacement forecasts

[Technical report](report.pdf) · [Editable text](report.md) · [中文摘要](SUMMARY.zh.md) · [Research ledger](evidence.csv) · [Methods](../METHODS.md) · [Data attribution](../SOURCES.md)

**The candidate beat its own background at all four later origins on both metrics. It also lost 146 of 368 required comparisons.** In a matched substitution, block-centered training lowered both average within-block and total squared error at each origin. Net absolute error improved twice. At the second North China Plain origin, the improvement was only 0.0000521 mm and 3 of 36 blocks exceeded the gain threshold. The other 33 can include ties.

![Within-block squared error fell at all four origins while net MAE increased at two.](figures/overview.svg)

## Evidence in order

The [61-row ledger](evidence.csv) records the original leakage audit, product changes, exploratory hypotheses and corrections, design freeze, later time evaluation, post-hoc calculations and internal reproduction. Preserve phase identifiers as text. Its first 58 rows reproduce the earlier historical ledger. References beginning with `docs/` are internal document identifiers. Early experiments do not all have underlying tables in this distribution. The later entries refer to files in this package.

| What to examine | Figure or table |
|---|---|
| How do sample means and errors interact? | [Figure 5](figures/bias.svg) · [Matched gains by origin and seed](tables/matched.csv) |
| Which terms were fixed before the later evaluation? | [Four development alternatives](figures/01_design.svg) |
| Which comparisons failed? | [All 368 primary gains](figures/02_primary.svg) |
| Did the local learner or neighbor substitution help? | [104 secondary gains](figures/03_secondary.svg) |
| What fraction of net squared error came from bias? | [Bias and squared-error components](figures/04_errors.svg) |
| What do the unrounded gains and spatial resamples show? | [Both stages, 944 rows](tables/contrasts.csv) |
| Can absolute errors be separated by source of cancellation? | [396 method runs](tables/runs.csv) · [236 pairs](tables/pairs.csv) · [Definitions](DIAGNOSTICS.md) |

Each stage has 368 primary and 104 secondary cells. Of the latter, 32 also appear in the primary family. Resampling quantiles describe the composition of a given spatial sample. The product components, reused sites and overlapping histories preclude treating these totals as independent observations.

## Rebuild the figures and tables

From the extracted **package root**, use Python 3.11 or 3.12. Choose a new output directory outside the package. The default command uses only the standard library. It checks the three aggregate input digests, every paired direction, the seed reductions and the loss identities. It draws the six SVGs, writes the four CSVs and copies the editable report and Chinese summary. It reads no individual measurements and makes no network requests.

```sh
python -I -B -X utf8 research/build.py --out ../insar-stformer-figures
```

For the PDF, use a separate environment. This example uses uv outside the training project. The first installation requires the packages or a local cache. The typesetter uses the Bitstream Vera fonts that ship with ReportLab. The reference render used Python 3.12.16.

```sh
uv run --no-project --python 3.12 --with-requirements research/requirements.txt python -I -B -X utf8 research/build.py --out ../insar-stformer-report --pdf
```

The PDF contains selectable vector figures. The Markdown narrative, historical ledger and bibliography are maintained separately from the numeric builder. See [AI use](../AI_USE.md) for the roles of AI tools in research, analysis, plotting and writing. Changing PDF libraries or font rendering can change byte-level hashes. The SVGs are self-contained and use the viewer's local fonts.

## Scope

The full model path and hardware restrictions are described in the [software guide](../README.md). The [internal reconstruction](../VALIDATION.md) reused already known dates. The original blind evaluation is closed. The spatial reserves remain excluded. Product processing and release timing are limitations. External replication and peer review remain outstanding.

The original report and figures use [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the author printed on the report and indicate changes. The code uses MIT. Original products and third-party works retain their own terms. Contains public sector information licensed under the Open Government Licence v3.0.
