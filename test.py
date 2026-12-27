"""Run the offline checks in an isolated interpreter."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run  # sets the same numeric environment before importing the test modules

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(root/"tests"))
    if not suite.countTestCases():
        raise SystemExit("No tests found")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(int(not result.wasSuccessful() or bool(result.skipped)))
