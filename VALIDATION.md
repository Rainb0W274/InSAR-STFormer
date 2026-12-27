# Validation record · 27 December 2026

## Research release 1.0.0

This edition changes research materials and the checks for the six figures and four tables. The 26-file runtime (Python package 0.19.0) and reference aggregates retain their hashes. Current checks cover the packaged summaries, matched loss identities, graphics and document integrity. No new training, provider download, temporal evaluation or hosted run was performed for this edition.

## Prior hosted comparison · synthetic data only

The expanded workflow was exercised on the previous private revision. Each CPU pair used the same 28 input requests and 140 arrays. Each comparison checked 6,912 training losses and 944 paired directions. The largest change below is an absolute difference in a method MAE across both artificial stages.

| CPU environments | Max absolute MAE difference, mm | Direction changes | Matching complete forecast digests |
|---|---:|---:|---:|
| Ubuntu 24.04 versus Windows 2025 | 0.000003385 | 0 / 944 | 0 / 8 |
| Ubuntu 24.04 versus macOS 15 | 0.101862 | 0 / 944 | 0 / 8 |
| Windows 2025 versus macOS 15 | 0.101861 | 0 / 944 | 0 / 8 |

The historical checks used x86-64 on Linux and Windows and arm64 on macOS. The project recalculated the comparisons from retained synthetic summaries. See [the six stage-level comparisons](ci/hosted-pairs.csv). These retain the unrounded maxima from the previous audit. The input logs are outside this distribution. Stable directions in this exercise offer no numerical tolerance for real observations.

## Version 0.19.0 · local synthetic portability

This version compares the same artificial histories, missingness and labels across three environments on **one physical machine**. None of the three runs opened real observations. Each completed 72 fits, 6,912 updates, 28 input requests and eight seals. All 140 logical input arrays matched in each pair. No pair matched all predictions for any complete origin. Exact forecast identity and agreement on the sign of an aggregate contrast are different checks.

| Execution | Python | PyTorch | Before naming change | InSAR-STFormer |
|---|---|---|---:|---:|
| Windows, CPU | 3.11.15 | 2.5.1+cpu | 341.59 s | 344.37 s |
| Ubuntu x86-64 under WSL2, CPU | 3.11.15 | 2.5.1+cpu | 182.87 s | 193.99 s |
| Windows, local RTX 4080, synthetic-cuda | 3.11.15 | 2.5.1+cu121 | 159.17 s | 167.01 s |

All three environments were rerun after the naming change. Within each environment the 6,912 loss values, eight group digests and score tables were identical to that environment's first run. The earlier runtime inventory digest was `9a580f33f1570eb95729ebe4932b3eaa5c14d8b5c49e25f970c7ad3bc83bf628`.

The processes overlapped in time. These timings include scoring and reflect contention. They are not a benchmark of the operating systems or accelerators.

| Environments compared | Largest absolute training loss difference | Largest method MAE difference, artificial development / later (mm) | Direction changes |
|---|---:|---:|---:|
| Windows CPU and WSL2 CPU | 0.00000190735 | 0.0000007333 / 0.0000010922 | 0 / 944 |
| Windows CPU and Windows CUDA | 0.124945 | 0.052599 / 0.088830 | 0 / 944 |
| WSL2 CPU and Windows CUDA | 0.124945 | 0.052599 / 0.088830 | 0 / 944 |

See [unrounded diagnostics](portability.csv). The largest CPU to CUDA MAE difference involved the shuffled graph control. This does not bound the error in a real comparison, in particular the 0.000052 mm gain discussed in the report. No threshold was fitted to these differences.

The runtime inventory SHA-256 was `a9d434852b0eb063a0c4d0bbe3145e6348069174be9c2278c436e88b1e3b3fa6`. The existing reference replay remains restricted to its prescribed GPU. Additional CUDA modes only support synthetic or development research. A non-reference GPU is subject to the installed build and driver compatibility. No second GPU model was tested.

All 40 local checks passed in both Windows profiles and Ubuntu CPU. Device rejection tests use mocks. CPU workflow commands were exercised locally and the YAML was checked with actionlint. The initial private GitHub Actions baseline passed its aggregate and unit checks on hosted Ubuntu 24.04, Windows 2025 and macOS 15. Only Ubuntu performed a complete synthetic fit in that baseline. The [expanded workflow](ci/README.md) runs all three. Verify status against the specific commit. This does not add measured time windows or independent external replication. The historical results below are explicitly from 0.18.0.

The InSAR-STFormer protocol envelope has SHA-256 `2043474c5c4f7240510b7e0258ed02f18195076d0de27f5d1475541f3c2b6906`. Renaming the identifier changed the file digest. The previous digest below identifies the historical design. Structural comparison excluded only the identifier, two product registration labels, and the protocol digest carried by the reference envelopes.

## Version 0.18.0 · original internal reconstruction

This was an internal reconstruction with project-level AI checks. No outside replication or peer review is implied. The original H4 blind experiment is closed. The spatial reserve remains excluded.

### Historical identity and environment

The reviewed 26-file runtime inventory has SHA-256 `0d6eb44ed108555e03d56767bbe0b1a72a87c66996ede55c5b52001ad7d96bda`. Its input is the UTF-8 compact JSON dictionary of POSIX paths to file SHA-256, sorted by key. It covers the 20 package Python modules, run.py, pyproject.toml, uv.lock, .python-version and both locked specifications. The original protocol SHA-256 is `4e9e3f65c97092075c3252d5940cbceceacfe620b64d8f9b412d3b2c60dfcaa5`.

The 0.18.0 end-to-end reconstruction ran from its separately extracted first release candidate. The second 0.18.0 package added documentation and an independent table reader. Training, prediction, data adapter, lock and historical reference files were identical in those two 0.18.0 candidates.

The measured reference platform was Windows AMD64, Python 3.11.15, uv 0.11.30, RTX 4080, NVIDIA driver 621.01, PyTorch 2.5.1+cu121, CUDA 12.1, cuDNN 90100, NumPy 2.4.4, SciPy 1.17.1, scikit-learn 1.7.1, h5py 3.14.0 and rasterio 1.4.3. The launcher fixed two numerical threads, deterministic algorithms and CUBLAS_WORKSPACE_CONFIG. Refer to the lock and runtime log for details. There is no general guarantee of binary equality across hardware or drivers.

| Original | Bytes | SHA-256 |
|---|---:|---|
| NCP | 271,938,251 | `872bed0894c9a58de59b3668b72c97d7ee620f55f10e4a34489b5105a9d0fb2d` |
| Marand | 282,575,385 | `e6524779b2e672e9e683a5a7c71edd5d65848038d867ef1ab24c0d1e9d9ff8fd` |

Both originals were downloaded again and verified. A stalled CEDA full-file request was replaced with checked byte ranges. The reference replay then used those verified files offline.

### Historical results and safeguards

- 32 checks completed without skips. They include future perturbations, core slice interception, time support, labels, graph sampling, forward residuals, scoring, tampering, file identity and stage order. An early synthetic run stopped because of conflicting log field names before model fitting. It was retained as a failed attempt and replaced with a new run after correction.
- Two clean CPU executions of the final runtime reproduced identical 6,912 training losses, eight forecast matrix digests and complete scoring tables. One used a fresh offline environment outside the source repository. In the GPU synthetic exercise the largest difference from CPU among method-level MAEs was 0.052599 mm in development and 0.088830 mm later. This comparison covers artificial inputs only.
- The real replay took about 180.49 seconds after installation and acquisition. Neural and traditional fitting together took 86.59 seconds for NCP and 62.38 seconds for Marand. These figures describe a single local run.
- All 78 events were checked, including 28 input requests and eight forecast seals. At each stage all 14,168 floating fields had maximum absolute difference zero against the archived aggregate record. All 4,688 remaining scalar fields agreed. The 472 primary and secondary directions per stage also agreed.
- After completion, the custodian compared the new historical point-order digests and four complete prediction digests with the original later-period receipts, each bound to 99 matrices. All four pairs matched. The original private receipts and arrays are outside this distribution. The public reader can independently check the aggregate agreement. The original chain of custody cannot be reconstructed from public summaries.
- The separate decimal check of the exported mean losses and paired differences found maximum discrepancies of 2e-15 mm and 1e-14 mm respectively for development and later periods. The small residuals come from reducing decimal representations of floating point values. No decision changed.

The later result remains 222 wins and 146 losses, with 80 losses in NCP and 66 in Marand. The conjunction failed in both regions. See [methods and limitations](METHODS.md) before interpreting the result.
