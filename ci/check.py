"""Audit the supplied aggregates or a completed artificial CPU run, using only Python."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import report
import verify


def need(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def check_tables(run: Path | None) -> None:
    """Recalculate all contrasts with the standalone Decimal reader, without ML imports."""
    with redirect_stdout(StringIO()):
        page = report.build(run)
    need(page.count('class="bar"') == 16, "Incomplete eight-origin report")
    if run is None:
        for wins, losses in [(318, 50), (222, 146)]:
            need(f"{wins} wins · {losses} losses · 0 ties" in page, "Historical totals changed")
    print("Checked two stages, 792 seed summaries and 944 contrasts.")


def check_run(run: Path, *, allow_synthetic_cuda: bool = False) -> None:
    """Check a completed synthetic run or raise on missing or inconsistent evidence.

    The optional Python-only flag permits both artificial CUDA variants for local
    device comparisons. All real-data modes are excluded regardless of this flag.
    """
    run = run.resolve(strict=True)

    mode = json.loads((run/"complete.json").read_bytes())["mode"]
    allowed = {"synthetic"}
    if allow_synthetic_cuda is True:
        allowed.update({"synthetic-gpu", "synthetic-cuda"})
    need(mode in allowed, "Expected an artificial run")
    verify.check(run, "complete.json")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument("--run", type=Path, help="completed synthetic CPU run from this checkout")
    args = cli.parse_args()
    if args.run is not None:
        check_run(args.run)
        print("Checked 6,912 loss values, 28 artificial input receipts and eight forecast seals.")
    check_tables(args.run)
