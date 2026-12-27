# Continuous integration for InSAR-STFormer

[Workflow](../.github/workflows/ci.yml) · [Offline audit](check.py) · [Research protocol](../METHODS.md)

Place the extracted project at the repository root. The workflow is configured for pull requests, pushes to `main` or `master`, and manual dispatch. It does not create a release. Its presence in a source archive says nothing about the status of remote runs.

| GitHub-hosted image | Architecture | Bundled aggregates | Locked CPU unit tests | Full synthetic fit and audit |
|---|---|---|---|---|
| ubuntu-24.04 | x86-64 | Yes | Yes | Yes |
| windows-2025 | x86-64 | Yes | Yes | No |
| macos-15 | Apple Silicon | Yes | Yes | No |

These are scheduled checks. Consult individual job logs for the observed outcome. Runner image updates, dependency availability and numerical libraries can vary. Passing a synthetic check does not imply identical floating-point results across machines.

## Run the checks locally

Use an isolated source directory with uv 0.11.30. Run commands from the project root. The Python and wheel installation steps require a network connection or a prepared cache. The remaining uv commands use offline mode. The aggregate check runs before installing the ML stack.

```sh
uv python install 3.11.15
uv run --managed-python --offline --no-project --python 3.11.15 python -I -B -S -X utf8 ci/check.py
uv sync --managed-python --python 3.11.15 --locked --no-install-project --no-build --extra cpu
uv run --offline --no-sync python -I -B -X utf8 test.py
```

The following two commands are the additional Linux job steps. For a repeat on a local machine, choose a new output directory and pass that same path to the audit.

```sh
uv run --offline --no-sync python -I -B -X utf8 run.py synthetic --out runs/ci
uv run --offline --no-sync python -I -B -S -X utf8 ci/check.py --run runs/ci
```

- The first audit checks the bundled seed summaries. It expects 318 wins and 50 losses in development, followed by 222 wins and 146 losses in the later observations. The original hypothesis failed in both regions. The code checks whether the recorded outcomes can be reconstructed.
- The unit runner fails on missing tests, skipped checks or failures. The full synthetic workflow issues 28 artificial input requests. Its audit verifies the run inventory, runtime fingerprints, 72 loss traces of 96 updates, cohort identity, forecast seals, joint sealing before labels and all 944 primary and secondary contrasts. Synthetic outcomes have no required winner.
- The audit CLI accepts only completed CPU synthetic runs. The local Python function `check_run(path, allow_synthetic_cuda=True)` additionally accepts the two synthetic CUDA modes for device comparisons. It still rejects all measured-data modes. Each synthetic stage must retain its artificial identity.

## Scope and maintenance

The jobs request read-only repository contents, disable persisted checkout credentials and disable the shared uv cache. No project secrets, deployment token, provider observations, runtime artifacts or model weights are required. Only the checked-in aggregate summaries and generated synthetic examples are evaluated. No remote cache or artifact upload step is configured. GitHub still retains normal workflow logs. Review changes to actions, dependencies and workflows before approving external contributions.

The workflow uses [actions/checkout v7.0.1](https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1) and [astral-sh/setup-uv v10.4.2](https://github.com/astral-sh/setup-uv/commit/36300bab3f61b84e19f32b6bd26b7897f3c7e951) pinned to full commit IDs. On updates, check the action release, the [bundled uv checksums](https://github.com/astral-sh/setup-uv/blob/36300bab3f61b84e19f32b6bd26b7897f3c7e951/src/download/checksum/known-checksums.json), [runner platforms](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and [uv setup guidance](https://docs.astral.sh/uv/guides/integration/github/). Validate the workflow locally with `actionlint -no-color .github/workflows/ci.yml`. A local lint check cannot certify a hosted run.
