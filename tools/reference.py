"""Writes docs/REFERENCE.md: every function of the engine with its arguments and what it does, taken from the code.

    python tools/reference.py"""
import ast
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PARTS = [
    ("The choreography", "score scenes punch halt party midnight showtime comedy light"),
    ("The town and the islands, seen from a drone", "drone air flights places wire wire_fx"),
    ("Effects from the days of the Amiga", "demo"),
    ("Words", "say jola type glyphs"),
    ("Shapes and colours", "shapes props figs gags looks night"),
    ("The machine underneath", "show songs ears analysis stage ctl kernels newyear"),
]


def signature(f):
    a = ast.unparse(f.args)
    return f"{f.name}({a})"


def about(node):
    return " ".join((ast.get_docstring(node) or "").split())


def module(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = [f"### `{path.stem}`\n", about(tree) + "\n"]
    for n in tree.body:
        if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
            text = about(n)
            if text or path.stem not in ("kernels", "newyear"):           # the painters of the picture have hundreds of small helpers
                out.append(f"- `{signature(n)}`" + (f"  \n  {text}" if text else ""))
        elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
            out.append(f"- **class `{n.name}`** {about(n)}")
            for m in n.body:
                if isinstance(m, ast.FunctionDef) and (m.name == "__init__" or not m.name.startswith("_")):
                    text = about(m)
                    out.append(f"  - `{signature(m)}`" + (f"  \n    {text}" if text else ""))
    return "\n".join(out) + "\n"


def main():
    out = ["# Reference", "", "Every scene and helper of the engine, module by module (`engine/xmas/`). This page is written by `python tools/reference.py` from the comments in the code.", "",
           "`s` is always the score of a film (`score.Score`), `b0` and `b1` are bars of the song: a scene goes from bar `b0` to bar `b1`. `q` is a `Span`, a stretch of bars whose settings can be changed.", ""]
    done = set()
    for title, names in PARTS:
        out += [f"## {title}", ""]
        for name in names.split():
            path = REPO / "engine" / "xmas" / f"{name}.py"
            if path.exists():
                done.add(name)
                out.append(module(path))
    rest = [p.stem for p in sorted((REPO / "engine" / "xmas").glob("*.py")) if p.stem not in done and p.stem != "__init__"]
    if rest:
        out += ["## More", ""] + [module(REPO / "engine" / "xmas" / f"{n}.py") for n in rest]
    (REPO / "docs" / "REFERENCE.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("docs/REFERENCE.md is written")


if __name__ == "__main__":
    main()
