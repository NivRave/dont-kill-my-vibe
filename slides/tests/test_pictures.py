import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pictures import browser_shot, highlight_python, localize_svg, python_function, terminal_lines  # noqa: E402


def test_python_function_includes_its_decorator(tmp_path):
    f = tmp_path / "a.py"
    f.write_text('x = 1\n\n@app.get("/i")\ndef get_invoice(i):\n    return i\n\ny = 2\n')
    assert python_function(f, "get_invoice") == '@app.get("/i")\ndef get_invoice(i):\n    return i'


def test_python_function_names_what_is_missing(tmp_path):
    f = tmp_path / "a.py"
    f.write_text("x = 1\n")
    with pytest.raises(SystemExit, match="a.py.*get_invoice"):
        python_function(f, "get_invoice")


def test_highlight_python_marks_keywords_and_strings():
    out = highlight_python('def f():\n    return "a<b"')
    assert '<span class="k">def</span>' in out and '<span class="s">a&lt;b</span>' in out


def test_highlight_python_can_mark_lines():
    lines = highlight_python("a = 1\nb = 2\nc = 3", mark=["b = 2"]).split("\n")
    assert [line.startswith('<span class="added">') for line in lines] == [False, True, False]


def test_highlight_python_refuses_a_mark_that_is_not_there():
    with pytest.raises(SystemExit, match="z = 9"):
        highlight_python("a = 1", mark=["z = 9"])


def test_terminal_lines_cuts_one_block(tmp_path):
    f = tmp_path / "out.txt"
    f.write_text("intro\n\nBEFORE: x\n----\n  worked: 100\n\nAFTER: y\n----\n  worked: 0\n")
    assert terminal_lines(f, "BEFORE:", "AFTER:") == ["BEFORE: x", "----", "  worked: 100"]


def test_browser_shot_shows_the_address_the_user_and_the_page(tmp_path):
    f = tmp_path / "kill.json"
    f.write_text(json.dumps({"url": "/invoices/1", "user": "user 2", "status": 200, "body": "<h1>Invoice 1</h1>"}))
    out = browser_shot(f)
    assert out.startswith('<figure class="window browser" dir="ltr">')
    assert "/invoices/1" in out and "user 2" in out and "<h1>Invoice 1</h1>" in out


def test_browser_shot_marks_a_refused_request(tmp_path):
    f = tmp_path / "save.json"
    f.write_text(json.dumps({"url": "/invoices/1", "user": "user 2", "status": 404, "body": "<h1>Not found</h1>"}))
    assert "status-404" in browser_shot(f)


def test_browser_shot_can_point_at_a_value(tmp_path):
    f = tmp_path / "kill.json"
    f.write_text(json.dumps({"url": "/i/1", "user": "user 2", "status": 200, "body": "<dd>user 1</dd>"}))
    assert '<dd><span class="hit">user 1</span></dd>' in browser_shot(f, highlight="user 1")
    with pytest.raises(SystemExit, match="user 9"):
        browser_shot(f, highlight="user 9")


def test_localize_svg_swaps_only_marked_text():
    svg = '<svg><text data-he="לקוח">Client</text><text>GET</text></svg>'
    assert localize_svg(svg, "he") == '<svg><text data-he="לקוח">לקוח</text><text>GET</text></svg>'
    assert localize_svg(svg, "en") == svg


def test_highlight_python_can_mark_a_run_of_lines_from_one_anchor():
    code = "if a:\n    return 1\nif b:\n    return 1\nreturn 2"
    lines = highlight_python(code, mark=[["if b:", 2]]).split("\n")
    assert [line.startswith('<span class="added">') for line in lines] == [False, False, True, True, False]
