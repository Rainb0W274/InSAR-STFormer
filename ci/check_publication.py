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
        for folder, pattern, count in (("figures", "*.svg", 6), ("tables", "*.csv", 4)):
            original = ROOT/"research"/folder
            expected = {p.name: p.read_bytes() for p in original.glob(pattern)}
            actual = {p.name: p.read_bytes() for p in (dest/folder).glob(pattern)}
            if len(expected) != count or expected != actual:
                raise ValueError(f"Rebuilt {folder} differ")
    print("Matched six vector figures and four tables byte for byte.")


if __name__ == "__main__":
    main()
