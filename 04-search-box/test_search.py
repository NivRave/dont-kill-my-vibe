import ast
import difflib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_text(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


def changed_code() -> list:
    """Every line that differs between the two apps, as (function it is in, line). The module docstring is left out."""
    sources = [read_text("before.py"), read_text("after.py")]
    before, after = (source.splitlines() for source in sources)
    inside_before, inside_after = (
        {n: node.name for node in ast.walk(ast.parse(source)) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
         for n in range(node.lineno - 1, node.end_lineno)} for source in sources)
    changed = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if tag != "equal":
            changed += [(inside_before.get(i), before[i]) for i in range(i1, i2)]
            changed += [(inside_after.get(j), after[j]) for j in range(j1, j2)]
    return [(name, line) for name, line in changed if not line.startswith('"""')]


def test_before_a_normal_search_finds_only_your_own_order():
    import before
    assert [order["owner_id"] for order in before.search_orders(2, "lamp")] == [2]


def test_before_the_odd_line_returns_every_customers_order():
    import before
    import main
    found = before.search_orders(2, main.ODD_LINE)
    assert len(found) == 100 and sum(order["owner_id"] != 2 for order in found) == 99


def test_after_the_odd_line_finds_nothing_and_lamp_still_works():
    import after
    import main
    assert after.search_orders(2, main.ODD_LINE) == []
    assert [order["owner_id"] for order in after.search_orders(2, "lamp")] == [2]


def test_after_treats_a_quote_as_text():
    import after
    assert after.search_orders(2, "'") == []


def test_the_two_apps_differ_only_in_search_orders():
    changed = changed_code()
    assert {name for name, _ in changed} == {"search_orders"} and len(changed) <= 8, changed


def test_out_txt_and_shots_match_a_fresh_run(tmp_path):
    import main
    run = subprocess.run([sys.executable, str(HERE / "main.py")], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert run.stdout == read_text("out.txt")
    for name in main.SHOTS:
        assert (tmp_path / "shots" / name).read_text(encoding="utf-8") == read_text(f"shots/{name}")


def test_output_lines_fit_a_slide():
    assert all(len(line) <= 64 and line.isascii() for line in read_text("out.txt").splitlines())


def test_the_shots_show_one_order_then_everyones_then_none():
    own, kill, save = (json.loads(read_text(f"shots/{name}")) for name in ("own.json", "kill.json", "save.json"))
    assert {seen["user"] for seen in (own, kill, save)} == {"user 2"}
    assert {seen["status"] for seen in (own, kill, save)} == {200}
    assert "<dd>1 order</dd>" in own["body"] and "user1@" not in own["body"]
    assert "<dd>100 orders</dd>" in kill["body"] and "user1@example.com" in kill["body"] and "and 97 more" in kill["body"]
    assert kill["url"] == save["url"] and "<dd>0 orders</dd>" in save["body"] and "@" not in save["body"]
