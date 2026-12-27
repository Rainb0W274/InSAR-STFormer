"""Rebuild all non-PDF research figures and tables without network or ML packages."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    with TemporaryDirectory() as tmp:
        dest = Path(tmp)/"rebuilt"
        subprocess.run([sys.executable, "-I", "-B", "-S", "-X", "utf8",
                        str(ROOT/"research/build.py"), "--out", str(dest)], check=True)
        for folder, pattern, count in (("figures", "*.svg", 5), ("tables", "*.csv", 3)):
            original = ROOT/"research"/folder
            expected = {p.name: p.read_bytes() for p in original.glob(pattern)}
            actual = {p.name: p.read_bytes() for p in (dest/folder).glob(pattern)}
            if len(expected) != count or expected != actual:
                raise ValueError(f"Rebuilt {folder} differ")
    print("Matched five vector figures and three tables byte for byte.")


if __name__ == "__main__":
    main()
