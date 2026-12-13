"""
Phase 1 - Environment check.

Run from the repo root with the virtual environment active:
    python scripts/check_env.py

Prints PASS/FAIL for Python version, each required package, the PostgreSQL
client, and git. Exit code 0 only if everything required passes.
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys

PACKAGES = {  # import name -> pip name
    "pandas": "pandas", "numpy": "numpy", "matplotlib": "matplotlib",
    "seaborn": "seaborn", "sklearn": "scikit-learn", "requests": "requests",
    "yaml": "pyyaml", "jobspy": "python-jobspy", "pytest": "pytest",
    "jupyterlab": "jupyterlab",
}

ok = True


def report(label: str, passed: bool, detail: str = "", required: bool = True) -> None:
    global ok
    tag = "PASS" if passed else ("FAIL" if required else "WARN")
    if not passed and required:
        ok = False
    print(f"[{tag}] {label:28} {detail}")


v = sys.version_info
report("Python >= 3.10", v >= (3, 10), f"{v.major}.{v.minor}.{v.micro}")
in_venv = sys.prefix != getattr(sys, "base_prefix", sys.prefix)
report("Virtual environment active", in_venv, sys.prefix, required=False)

for mod, pip_name in PACKAGES.items():
    try:
        m = importlib.import_module(mod)
        report(pip_name, True, getattr(m, "__version__", "installed"))
    except ImportError:
        report(pip_name, False, f"pip install {pip_name}")


def tool(cmd: str, required: bool) -> None:
    path = shutil.which(cmd)
    if not path:
        report(cmd, False, "not on PATH", required=required)
        return
    out = subprocess.run([cmd, "--version"], capture_output=True, text=True)
    report(cmd, True, (out.stdout or out.stderr).strip().splitlines()[0])


tool("git", required=True)
# PostgreSQL is optional until you load the database.
tool("psql", required=False)

print("\nAll required checks passed." if ok else "\nFix the FAIL lines above, then re-run.")
sys.exit(0 if ok else 1)
