"""Prove that inconsistent but rehashed synthetic runs fail the offline checks."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import report
from ci.check import check_run


def challenge(run: Path) -> None:
    """Change one item at a time, only inside fresh scratch space."""
    check_run(run)
    original = {p.name: p.read_bytes() for p in run.iterdir()}
    cases = [
        ("complete.json", "mode", "replay"),
        ("environment.json", "python", "0.0"),
        ("environment.json", "threads", 999),
        ("sources.json", "synthetic", False),
        ("001-request.json", "support/support_to", "2999-01-01"),
        ("001-request.json", "support/last", 999),
        ("002-received.json", "n", 1),
        ("004-received.json", "observed", 1),
        ("004-received.json", "time", "2999-01-01T00:00:00+00:00"),
        ("complete.json", "seconds", -10),
        ("017-fitted.json", "fit_seconds", -1),
        ("test-windows.json", "0/stats/coverage/smallest_history_block", 299),
        ("003-request.json", "time", json.loads(original["environment.json"])["started"]),
        ("test-windows.json", "0/stats/methods/F.LM/within", -100),
        ("test-windows.json", "0/stats/primary/F.G/net/low", 999),
        ("test-windows.json", "0/stats/primary/F.G/net/signs/0", 7),
        ("test-windows.json", "0/stats/factorial", {}),
        ("test-windows.json", "0/stats/history", 1),
        ("test-decision.json", "conjunction", "indeterminate"),
        ("test-methods.csv", "missing", None),
        ("validation-contrasts.csv", "missing", None),
        ("test-contrasts.csv", "csv", None),
        ("078-audit.json", "missing", None),
    ]
    for name, key, value in cases:
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            data = original.copy()
            manifest = json.loads(data.pop("complete.json"))
            if value is None:
                if key == "missing":
                    del data[name]
                else:
                    data[name] += b"invalid,row\n"
            else:
                payload = manifest if name == "complete.json" else json.loads(data[name])
                target = payload
                *parents, field = key.split("/")
                for parent in parents:
                    target = target[int(parent) if parent.isdigit() else parent]
                if field.isdigit():
                    field = int(field)
                if target[field] == value:
                    raise AssertionError("No change in negative control")
                target[field] = value
                if name != "complete.json":
                    data[name] = json.dumps(payload).encode()
            manifest["files"] = {n: sha256(b).hexdigest() for n,b in data.items()}
            for n, raw in data.items():
                (base/n).write_bytes(raw)
            (base/"complete.json").write_text(json.dumps(manifest), encoding="utf8")
            try:
                report.build(base)
            except ValueError:
                continue
            raise AssertionError(f"Accepted inconsistent {name} / {key}")
    print(f"Rejected {len(cases)} individually rehashed contradictions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    challenge(parser.parse_args().run)
