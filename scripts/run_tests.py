import os
import sys
import subprocess
from pathlib import Path

# Add backend directory to python path dynamically
root_dir = Path(__file__).resolve().parent.parent
backend_dir = root_dir / "backend"
sys.path.insert(0, str(backend_dir))
sys.path.insert(0, str(root_dir))

os.environ["PYTHONPATH"] = f"{backend_dir};{os.environ.get('PYTHONPATH', '')}"

print(f"Running AIOS test suite with Python path: {backend_dir}")

try:
    import pytest
    exit_code = pytest.main(["tests", "scripts/test_v2_migration.py", "-v"])
    sys.exit(exit_code)
except ImportError:
    print("pytest not found in environment. Attempting stdlib unittest runner...")
    import unittest
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
