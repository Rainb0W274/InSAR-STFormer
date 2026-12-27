# InSAR-STFormer · When local gains vanish in 360-day InSAR displacement forecasts

**InSAR-STFormer** stands for *InSAR Spatiotemporal Transformer*. The Python package is `insar_stformer` and the neural model is `InSARSTFormer`. The evaluated candidate F.LM combines neural and regression components.

[Technical report](research/report.pdf) · [Research ledger](research/evidence.csv) · [Figures and tables](research/README.md) · [CI](ci/README.md) · [Version notes](RELEASE_NOTES.md)

![Within-block error decreased at all four origins while net MAE increased at two.](research/figures/overview.svg)

A model can improve the local pattern while leaving the regional mean wrong. In this matched comparison, the local component improved in all four later windows. Net MAE improved twice. One improvement was just 0.000052 mm, with 3 of 36 blocks exceeding the gain threshold. The other 33 include possible ties. The report explains how averaging and cancellation affect the result.

[中文操作说明](README.zh.md) · [Verification results](VALIDATION.md) · [Experimental design](METHODS.md) · [Sources and terms](SOURCES.md) · [Attribution and release status](CITATION.md)

**Research question.** When can a better local forecast fail to improve a 360-day displacement forecast? Refit the frozen candidate F.LM, 46 primary controls and four additional probes. Evaluate two development and two later origins in each of two regions.

**Original finding.** F.LM improved 222 of 368 primary comparisons on the later origins and lost 146. Neither region met the predeclared all-controls requirement. A correct reproduction of this negative result should finish successfully. The later outcomes are already known. No new blind or spatial test is conducted.

## Check the result on any laptop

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

On other hardware, start with the CPU synthetic mode. The CPU lock covers Windows x86-64, Linux x86-64 and macOS arm64. Windows and Linux under WSL2 were exercised locally. The [CI workflow](ci/README.md) also targets Apple Silicon. CPU portable mode has no path to the later observations. Its numerical match must be read from the comparison report and cannot certify a reference GPU run.

The original archives require 554,513,636 bytes together, plus environment, cache, working memory and outputs. The CUDA wheel and its cached copy require several additional GB. Use these relative filenames for an offline mirror, or pass an absolute canonical `--data` directory. No extraction is required.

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

This release candidate contains the entire **frozen H4 training and evaluation path**. Earlier development searches, retired pipelines and the original blind custody mechanism are outside its scope. [MIT](LICENSE) covers the original software. The original report and figures use [CC BY 4.0](RIGHTS.md). No archival DOI or public release is claimed.
