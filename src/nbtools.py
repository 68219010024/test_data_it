"""Tiny tools to keep notebooks as plain '# %%' python files (easy to edit/test) and
turn them into .ipynb files that open in Jupyter / VS Code / Google Colab.

  python src/nbtools.py build   -> writes notebooks/*.ipynb from notebooks_src/*.py
  python src/nbtools.py run NAME -> runs notebooks_src/NAME.py top to bottom as a script (test without Jupyter)
"""
import json
import re
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "notebooks_src"
OUT = ROOT / "notebooks"


def parse_cells(text: str):
    cells, kind, buf = [], None, []

    def flush():
        if kind is None:
            return
        body = "\n".join(buf).strip("\n")
        if kind == "markdown":
            lines = [re.sub(r"^# ?", "", l) for l in body.split("\n")]
            body = "\n".join(lines)
        if body.strip():
            cells.append((kind, body))

    for line in text.split("\n"):
        m = re.match(r"^# %%(\s*\[markdown\])?\s*$", line)
        if m:
            flush()
            kind, buf = ("markdown" if m.group(1) else "code"), []
        else:
            buf.append(line)
    flush()
    return cells


def to_ipynb(cells):
    nb_cells = []
    for kind, body in cells:
        src = body.split("\n")
        src = [l + "\n" for l in src[:-1]] + [src[-1]]
        if kind == "markdown":
            nb_cells.append({"cell_type": "markdown", "metadata": {}, "source": src})
        else:
            nb_cells.append({"cell_type": "code", "execution_count": None, "metadata": {},
                             "outputs": [], "source": src})
    return {"cells": nb_cells,
            "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                         "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


def build():
    OUT.mkdir(exist_ok=True)
    for f in sorted(SRC.glob("*.py")):
        nb = to_ipynb(parse_cells(f.read_text(encoding="utf-8")))
        (OUT / f"{f.stem}.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
        print("built", f.stem, f"({len(nb['cells'])} cells)")


def run(name):
    import os
    os.chdir(OUT)  # notebooks run from the notebooks folder
    cells = parse_cells((SRC / f"{name}.py").read_text(encoding="utf-8"))
    ns = {"__name__": "__main__"}
    for i, (kind, body) in enumerate(cells):
        if kind != "code":
            continue
        # IPython magics are only meaningful inside Jupyter
        body = "\n".join(l for l in body.split("\n") if not l.lstrip().startswith("%"))
        try:
            exec(compile(body, f"{name}:cell{i}", "exec"), ns)
        except Exception:
            print(f"\n!!! ERROR in {name} cell {i}:\n{body[:600]}\n")
            traceback.print_exc()
            sys.exit(1)
    print(f"\n=== {name}: all {sum(1 for k, _ in cells if k == 'code')} code cells ran OK ===")


if __name__ == "__main__" and sys.argv[1] in ("build", "run"):
    if sys.argv[1] == "build":
        build()
    else:
        run(sys.argv[2])


# ---------------------------------------------------------------- execute with saved outputs
def execute(name):
    """Run every code cell like Jupyter does and store outputs inside the .ipynb:
    printed text, the value of the last line (tables shown as HTML), and matplotlib figures."""
    import ast
    import base64
    import contextlib
    import io
    import os
    os.chdir(OUT)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cells = parse_cells((SRC / f"{name}.py").read_text(encoding="utf-8"))
    nb = to_ipynb(cells)
    ns = {"__name__": "__main__"}
    count = 0
    for cell, (kind, body) in zip(nb["cells"], cells):
        if kind != "code":
            continue
        count += 1
        code = "\n".join(l for l in body.split("\n") if not l.lstrip().startswith("%"))
        outputs, buf = [], io.StringIO()
        last_val = None
        try:
            tree = ast.parse(code)
            last_expr = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
            with contextlib.redirect_stdout(buf):
                exec(compile(tree, f"{name}:cell{count}", "exec"), ns)
                if last_expr is not None:
                    last_val = eval(compile(ast.Expression(last_expr.value), f"{name}:cell{count}", "eval"), ns)
        except Exception:
            text = buf.getvalue()
            print(f"!!! ERROR in {name} cell {count}\n{code[:500]}")
            traceback.print_exc()
            sys.exit(1)
        text = buf.getvalue()
        if text:
            outputs.append({"output_type": "stream", "name": "stdout", "text": text.splitlines(True)})
        for num in plt.get_fignums():
            fig = plt.figure(num)
            png = io.BytesIO()
            fig.savefig(png, format="png", bbox_inches="tight", dpi=100)
            outputs.append({"output_type": "display_data", "metadata": {},
                            "data": {"image/png": base64.b64encode(png.getvalue()).decode(), "text/plain": ["<Figure>"]}})
        plt.close("all")
        if last_val is not None:
            data = {"text/plain": repr(last_val).splitlines(True)}
            if hasattr(last_val, "_repr_html_"):
                try:
                    html = last_val._repr_html_()
                    if html:
                        data["text/html"] = html.splitlines(True)
                except Exception:
                    pass
            outputs.append({"output_type": "execute_result", "execution_count": count, "metadata": {}, "data": data})
        cell["outputs"] = outputs
        cell["execution_count"] = count
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"=== {name}: executed {count} code cells, outputs saved to notebooks/{name}.ipynb ===")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "execute":
    execute(sys.argv[2])
