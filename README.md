# InSAR-STFormer

[中文](README.zh.md) · [Technical report](research/report.pdf) · [Figures and tables](research/README.md) · [61 research records](research/evidence.csv) · [AI use](AI_USE.md) · [Citation](CITATION.md)

**When does a better local forecast reduce the error in 360-day displacement?** We used eight 90-day increments and site geometry to forecast the next four increments. We compared forecasts within the North China Plain and Marand, Iran. The products measure different displacement components, so we report them separately.

**The primary hypothesis failed in both regions.** The frozen candidate F.LM improved on its own residual ridge background in all eight comparisons. It beat only 4 of 46 references on both metrics at every later origin. Repeating the median historical increment yielded lower net mean absolute error (MAE) at three of the four origins.

| Later forecasts | Primary gains | Losses | Ties | All-controls criterion |
|---|---:|---:|---:|---|
| North China Plain · vertical estimate | 104 | 80 | 0 | Failed |
| Marand · descending line of sight | 118 | 66 | 0 | Failed |
| Both archives · four origins | 222 | 146 | 0 | Failed |

Each row of evidence compares one reference with F.LM at one origin on one metric. The two metrics are MAE of the 360-day sum and mean MAE of the four increments. The 368 comparisons reuse locations, methods and dates. They cannot be counted as independent trials. [All comparisons](research/tables/contrasts.csv) · [Frozen rule](METHODS.md)

## Why the local gains can disappear

![Changing the within-block source reduced within-block MSE four times. Net MAE improved only twice.](research/figures/overview.svg)

F.G and F.LM share a background and the same between-block forecast on all sites with complete histories. Changing the source of the local correction reduced both the within-block and total mean squared error at all four origins, averaged over seeds. Net MAE improved twice. Only the North China 2023 spatial resampling range lay entirely above zero. For North China 2024 the improvement was just 0.000052 mm and depended on which sites could be scored. Squared and absolute losses can rank the same forecasts differently. [Matched gains by seed and origin](research/tables/matched.csv)

In North China in 2024 the mean change at scored sites was −47.215 mm. F.LM forecast +22.353 mm. A redistribution that preserves a large mean error has little room to lower absolute error once most site errors point the same way. [Observed and forecast means](research/figures/bias.svg) · [Loss identities](research/DIAGNOSTICS.md)

InSAR-STFormer stands for *InSAR Spatiotemporal Transformer*. F.LM combines two neural corrections with ridge regression. Its message slots repeat each site's own history. Group statistics and geometry still enter the calculation. A separate neighbor substitution tests the identity of nearby sites. The primary result cannot establish that real neighbor messages improve prediction.

## Choose a starting point

| Goal | Inputs | What a successful run means |
|---|---|---|
| Audit the numbers below | Python standard library and supplied summaries | The arithmetic reproduces the recorded decisions, including failure of H4. |
| [Rebuild the graphics](research/README.md) | Same summaries and standard library | Vector charts and tables can be regenerated without observations. |
| [Run the full synthetic experiment](#start-with-no-observations) | Locked CPU environment | The readers, fitting and scoring work on generated data. |
| [Replay the known observations](#rebuild-from-the-registered-originals) | Original products and reference GPU environment | Checks the existing retrospective result. The temporal holdout has already been seen. |

**Research release 1.0.0** · Python package `insar_stformer` 0.19.0 · model `InSARSTFormer`. The release adds research materials while retaining the validated computation and dependency lock. [Version notes](RELEASE_NOTES.md) · [Validation history](VALIDATION.md) · [CI](ci/README.md)

## Check the result offline

For a quick inspection, use Python 3.11 with the standard library. The command below checks the method roster and seed averages, reconstructs all 944 comparisons across both stages and writes a bilingual chart to a new file. It uses the bundled summaries and performs no model training.

```sh
python -I -B report.py --html results.html
```

To inspect a completed run, use `python -I -B report.py --run runs/RUN_NAME --html rerun.html`. Keep the new page outside the recorded directory. The report is separate from the training program.

## Start with no observations

Use a fresh directory, [uv](https://docs.astral.sh/uv/) and a shell in this folder. Python 3.11.15 and dependencies are locked in the distribution. Initial installation needs network access or a populated uv cache. With a verified local Python 3.11 installation you can check the supplied archive inventory before training. The repository and the extracted distribution both include MANIFEST.json. A successful check verifies file consistency. Authenticate the checkout or distribution separately.

```sh
python -I -B verify.py
uv run --frozen --extra cpu python -I -B test.py
uv run --frozen --extra cpu python -I -B run.py
```

The last command is the complete synthetic experiment. It runs both readers, all fits, forecasts, masks and scoring on artificial two-product inputs. No provider downloads, weights, credentials, GPU or historical repository are needed. Use `uv run --offline --frozen` in place of `uv run --frozen` after installing the dependencies. Keep the CPU and CUDA installations separate if switching frequently. uv otherwise synchronizes the active environment to the selected extra.

## Compare synthetic runs across machines

For Windows NVIDIA devices compatible with the pinned cu121 build, use `synthetic-cuda` to run a non-reference artificial exercise. The distinct `portable-cuda` mode restricts real comparisons to the four development origins. These modes use a PyTorch allocator cap of 50% and abort on unsupported CUDA configurations. Neither can request later real outcomes.

```sh
uv run --frozen --extra cpu python -I -B run.py synthetic --out runs/cpu
uv run --frozen --extra cu121 python -I -B run.py synthetic-cuda --out runs/gpu
python -I -B -S -X utf8 compare.py runs/cpu runs/gpu --out comparison.json
```

Two complete synthetic directories can also be brought together on one machine. Compare only the same software version. The checker rejects mismatched runtime inventories, incomplete ledgers and unequal input arrays. It reports prediction digest matches, loss differences, absolute changes in both MAEs and paired direction changes. No hardware-specific threshold is fitted. [Measured results](VALIDATION.md) · [Portable comparison table](portability.csv)

## Rebuild from the registered originals

Read [the source notes](SOURCES.md) before downloading. The reference replay is intentionally narrow. Use Windows AMD64, NVIDIA GeForce RTX 4080, CUDA 12.1 / cuDNN 90100 as supplied by the locked PyTorch build, and a compatible driver. Use the same shell command from the clean package.

```sh
uv run --frozen --extra cu121 python -I -B run.py replay --download
```

This command obtains missing originals, checks both files, fits all methods from scratch, scores development and checks the complete registered comparison before allowing the four previously evaluated later origins. A discrepancy stops the strict replay. Dropping `--download` forbids provider downloads. No silent device fallback. The GPU calculation is limited to 12% of device memory through the PyTorch allocator.

| Goal | Command or arguments |
|---|---|
| Verify local originals without numeric dependencies | `python -I -B run.py sources --data downloads` |
| Fetch missing originals only | `python -I -B run.py sources --data downloads --download` |
| Reference GPU rehearsal without observations | `uv run --frozen --extra cu121 python -I -B run.py synthetic-gpu` |
| Stop after four real development origins | `uv run --frozen --extra cu121 python -I -B run.py development` |
| CPU development comparison, report deviations | `uv run --frozen --extra cpu python -I -B run.py portable --download` |
| Check a completed output inventory | `python -I -B verify.py --run runs/RUN_NAME` |

On other hardware, start with the CPU synthetic mode. The CPU lock covers Windows x86-64, Linux x86-64 and macOS arm64. Windows and Linux under WSL2 were exercised locally. Previous [hosted checks](ci/README.md) exercised all three CPU platforms, including Apple Silicon. CPU portable mode has no path to the later observations. Its numerical match must be read from the comparison report and cannot certify a reference GPU run.

The original archives require 554,513,636 bytes together, plus environment, cache, working memory and outputs. Allow several additional GB for the CUDA wheel and its cache. For offline use, keep these relative filenames, or pass an absolute canonical `--data` directory. No extraction is required.

```text
downloads/ncp/InSAR_Deformation.zip
downloads/marand/079D_05210_131313.cum.h5
```

Figshare uses an HTTPS redirect. CEDA uses checked 4 MiB ranges in batches of at most four concurrent requests. The downloader never overwrites an existing target. An interrupted download can leave an untrusted `.part` file. A subsequent invocation starts a fresh transfer. The data volume must allow local hard links for atomic publication, or supply the originals manually. No changing mirror or newer release is accepted.

## Inspect a run

Every run has a fresh UTC directory under `runs/` or a previously absent `--out` directory. Do not share an output or input directory between writers. Only a successful run creates `complete.json`. It records file hashes, elapsed seconds and per-stage agreement. An exception may leave `failed.json` and partial evidence. Retain that record and start a new directory.

- `environment.json`, `sources.json` and numbered event files bind versions, pre-read requests, received cohorts, fitted states, seals and scoring order.
- `ncp-losses.json` and `marand-losses.json` contain the 96 losses for every neural fit.
- For each stage, `*-methods.csv` contains the 204 method summaries. `*-contrasts.csv` has 368 primary and 104 secondary contrasts. Positive values favor the first method.
- `*-windows.json` retains seed losses, coverage, decomposition and resampling summaries. `*-decision.json` gives the conjunction. `*-comparison.json` audits the bundled reference in real modes.
- `matched` is software agreement. A conjunction of `fail` is the scientific result. Synthetic conjunctions are exercises only. Repeated outcomes do not create new independent data.

No point histories, per-site identifiers, model weights or raw arrays are distributed or saved by the training command. Keep local receipts private until reviewed. The checksum file detects accidental changes relative to its recorded contents. Verify the archive digest through a trusted channel for provenance.

## Scope, AI disclosure and reuse

The complete frozen H4 training and evaluation path is included. Early searches, retired pipelines and the original blind custody process are outside this distribution. The code admits only the prescribed core samples. Whole-file transfers and decompression can cover a wider area. Upstream inversion, product release timing and reference choice limit interpretation. These archived same-area comparisons cannot establish real-time skill or transfer to unseen regions.

OpenAI Codex and AI subagents contributed substantially to design, code, execution, analysis, plotting, internal review and writing. Figures are computed from recorded summaries. External peer review and independent team replication remain outstanding. [Full disclosure](AI_USE.md)

Original software uses [MIT](LICENSE). Original text of the report and figures use [CC BY 4.0](RIGHTS.md). [Source products](SOURCES.md) retain their own terms. Cite the [research release](CITATION.md) and the original data products separately.
