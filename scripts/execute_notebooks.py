"""
Execute the notebooks top to bottom and save their outputs into the .ipynb files,
so GitHub shows tables and charts. Equivalent to "Restart & Run All" in Jupyter.

    python scripts/execute_notebooks.py            # all notebooks
    python scripts/execute_notebooks.py 03         # only notebooks whose name contains '03'

Uses jupyter nbconvert when available; otherwise a minimal built-in runner
(text, tables and images only).
"""

from __future__ import annotations

import ast
import base64
import contextlib
import io
import json
import shutil
import subprocess
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NB_DIR = ROOT / "notebooks"


CURRENT: list = []   # outputs of the cell being executed


def _shim_ipython() -> None:
    """Provide IPython.display.Image/display if IPython is not installed."""
    class Image:
        def __init__(self, filename, width=None):
            self.data = base64.b64encode(Path(filename).read_bytes()).decode()

    def display(obj):
        if isinstance(obj, Image):
            CURRENT.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": obj.data, "text/plain": ["<Image>"]}})
        else:
            CURRENT.append(_result(obj, display=True))

    mod = types.ModuleType("IPython.display")
    mod.Image, mod.display = Image, display
    pkg = types.ModuleType("IPython")
    pkg.display = mod
    pkg.get_ipython = lambda: None
    pkg.version_info = (8, 30, 0)
    sys.modules["IPython"], sys.modules["IPython.display"] = pkg, mod


def _result(obj, display=False, count=None) -> dict:
    data = {"text/plain": repr(obj).splitlines(keepends=True)}
    if hasattr(obj, "to_html"):
        data["text/html"] = obj.to_html(max_rows=30).splitlines(keepends=True)
    out = {"output_type": "display_data" if display else "execute_result", "metadata": {}, "data": data}
    if not display:
        out["execution_count"] = count
    return out


def run_builtin(path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot  # noqa: F401  (select the backend before the IPython shim exists)
    if "IPython" not in sys.modules:
        try:
            import IPython  # noqa: F401
        except ImportError:
            _shim_ipython()
    nb = json.loads(path.read_text(encoding="utf-8"))
    env: dict = {"__name__": "__main__"}
    count = 0
    cwd = Path.cwd()
    try:
        for cell in nb["cells"]:
            if cell["cell_type"] != "code":
                continue
            count += 1
            CURRENT.clear()
            outputs = CURRENT
            src = "".join(cell["source"])
            tree = ast.parse(src)
            last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                exec(compile(tree, str(path), "exec"), env)
                value = eval(compile(ast.Expression(last.value), str(path), "eval"), env) if last else None
            text = buf.getvalue()
            if text:
                outputs.insert(0, {"output_type": "stream", "name": "stdout",
                                   "text": text.splitlines(keepends=True)})
            if value is not None:
                outputs.append(_result(value, count=count))
            cell["outputs"], cell["execution_count"] = list(outputs), count
    finally:
        import os
        os.chdir(cwd)
    nb["metadata"]["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    path.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    pattern = sys.argv[1] if len(sys.argv) > 1 else ""
    for path in sorted(NB_DIR.glob("*.ipynb")):
        if pattern not in path.name:
            continue
        print("running", path.name)
        if shutil.which("jupyter"):
            subprocess.run(["jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                            str(path)], check=True, cwd=NB_DIR)
        else:
            run_builtin(path)


if __name__ == "__main__":
    main()
