"""The pictures a slide can carry. Each is cut from the part's own files, so a
slide cannot show code, output or a page that the repo does not have.

    code      one whole function from a Python file
    terminal  lines of out.txt
    browser   a page a person saw, from a file main.py saved in shots/
    diagram   an .svg file in the episode folder
"""
import ast
import html
import json
import re
from pathlib import Path

from pygments import lex
from pygments.lexers import PythonLexer
from pygments.token import Comment, Keyword, Name, Number, String

LIGHTS = '<div class="lights"><i></i><i></i><i></i></div>'


def python_function(path: Path, name: str) -> str:
    """One whole function, with its decorators."""
    source = path.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            first = min([node.lineno] + [d.lineno for d in node.decorator_list])
            return "\n".join(source.splitlines()[first - 1:node.end_lineno])
    raise SystemExit(f"{path.name}: no function named {name!r}")


def highlight_python(code: str, mark=None) -> str:
    """Coloured markup, one output line per line of code. `mark` lists what to show
    as added: a string marks every line containing it, and [string, n] marks the
    first line containing it and the n - 1 lines after."""
    out = []
    for token, value in lex(code, PythonLexer()):
        cls = ("c" if token in Comment else "k" if token in Keyword else "s" if token in String
               else "m" if token in Number else "n" if token in Name and token not in Name.Builtin else "")
        pieces = [f'<span class="{cls}">{html.escape(p, quote=False)}</span>' if cls and p else html.escape(p, quote=False)
                  for p in value.split("\n")]
        out.append("\n".join(pieces))
    lines = "".join(out).rstrip("\n").split("\n")
    source = code.split("\n")
    for wanted in mark or []:
        text, count = (wanted, None) if isinstance(wanted, str) else wanted
        hits = [i for i, line in enumerate(source) if text in line]
        if not hits:
            raise SystemExit(f"code picture: no line contains the mark {text!r}")
        if count:                       # the first line with the text, and the lines after it
            hits = range(hits[0], min(hits[0] + count, len(lines)))
        for i in hits:
            lines[i] = f'<span class="added">{lines[i]}</span>'
    return "\n".join(lines)


def terminal_lines(path: Path, start: str, until) -> list:
    """Lines of real program output, from the first line containing `start` up to (not including)
    the first later line containing `until`. Blank lines are dropped from the end."""
    lines = path.read_text(encoding="utf-8").splitlines()
    first = next((i for i, line in enumerate(lines) if start in line), None)
    if first is None:
        raise SystemExit(f"{path.name}: no line contains {start!r}")
    last = len(lines)
    if until:
        last = next((i for i in range(first + 1, len(lines)) if until in lines[i]), None)
        if last is None:
            raise SystemExit(f"{path.name}: no line after {start!r} contains {until!r}")
    chunk = lines[first:last]
    while chunk and not chunk[-1].strip():
        chunk.pop()
    return chunk


def highlight_terminal(lines: list, highlight=None) -> str:
    if highlight and not any(highlight in line for line in lines):
        raise SystemExit(f"terminal picture: no line contains the highlight {highlight!r}")
    out = []
    for line in lines:
        text = html.escape(line, quote=False)
        text = re.sub(r"(?<![\w.#/])\d+(?:\.\d+)*", lambda m: f'<span class="num">{m.group(0)}</span>', text)
        if highlight and highlight in line:
            indent = len(text) - len(text.lstrip(" "))
            text = text[:indent] + f'<span class="hl">{text[indent:]}</span>'
        out.append(text)
    return "\n".join(out)


def browser_shot(path: Path, highlight=None) -> str:
    """A browser window around a page main.py saved: the address, who is signed in, and the page."""
    shot = json.loads(path.read_text(encoding="utf-8"))
    body = shot["body"]          # this repo's own output, used as markup
    if highlight:
        marked = re.sub(rf">({re.escape(html.escape(highlight, quote=False))})<", r'><span class="hit">\1</span><', body)
        if marked == body:
            raise SystemExit(f"{path.name}: the page has no value {highlight!r} to point at")
        body = marked
    return (f'<figure class="window browser" dir="ltr">'
            f'<div class="bar"><span class="dots"><i></i><i></i><i></i></span>'
            f'<span class="addr">localhost:8000{html.escape(shot["url"])}</span>'
            f'<span class="who">signed in as {html.escape(shot["user"])}</span></div>'
            f'<div class="page status-{int(shot["status"])}"><span class="status">{int(shot["status"])}</span>{body}</div></figure>')


def localize_svg(svg: str, lang: str) -> str:
    """For the Hebrew deck, a <text> with a data-he attribute shows that instead."""
    if lang != "he":
        return svg
    return re.sub(r'(<text\b[^>]*\bdata-he="([^"]*)"[^>]*>)[^<]*(</text>)', r"\1\2\3", svg)


def picture(spec: dict, src: Path, ep_dir: Path, lang: str) -> str:
    """The markup of one picture."""
    kind = spec["type"]
    if kind == "code":
        code = highlight_python(python_function(src / spec["file"], spec["func"]), spec.get("mark"))
        return f'<figure class="window code" dir="ltr">{LIGHTS}<pre>{code}</pre></figure>'
    if kind == "terminal":
        lines = terminal_lines(src / spec.get("file", "out.txt"), spec["from"], spec.get("until"))
        return f'<figure class="window terminal" dir="ltr">{LIGHTS}<pre>{highlight_terminal(lines, spec.get("highlight"))}</pre></figure>'
    if kind == "browser":
        return browser_shot(src / spec["file"], spec.get("highlight"))
    if kind == "diagram":
        svg = (ep_dir / spec["file"]).read_text(encoding="utf-8").strip()
        if not svg.startswith("<svg"):
            raise SystemExit(f'{spec["file"]}: a diagram file holds one <svg> element and nothing else')
        return f'<figure class="window diagram">{localize_svg(svg, lang)}</figure>'
    raise SystemExit(f"unknown picture type {kind!r}")
