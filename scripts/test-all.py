#!/usr/bin/env python3
"""Master test runner for Golden Hour 2.0 Multi-Website Ecosystem."""

import os
import subprocess
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
test_dir = os.path.join(ROOT_DIR, "shared-backend", "tests")
print("=== Running Golden Hour 2.0 Multi-Website Ecosystem Tests ===")
res = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", test_dir, "-v"])
sys.exit(res.returncode)
