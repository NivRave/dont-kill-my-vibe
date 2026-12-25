import ast
import difflib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_text(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


def test_before_charges_whatever_price_the_page_sends():
    import before
    import main
    assert main.run(before, price=100) == 100 * 100


def test_before_works_when_everyone_is_honest():
    import before
    import main
    assert main.run(before, price=4000) == 100 * 4000


def test_after_charges_the_shops_price_whatever_is_sent():
    import after
    import main
    assert main.run(after, price=4000) == main.run(after, price=100) == 100 * 4000


def test_the_two_apps_differ_only_by_one_added_line():
    before, after = read_text("before.py").splitlines(), read_text("after.py").splitlines()
    ops = [op for op in difflib.SequenceMatcher(None, before, after, autojunk=False).get_opcodes() if op[0] != "equal"]
    ops = [op for op in ops if not (before[op[1]:op[2]] + after[op[3]:op[4]])[0].startswith('"""')]
    handler = next(node for node in ast.walk(ast.parse(read_text("after.py")))
                   if isinstance(node, ast.FunctionDef) and node.name == "create_order")
    [(tag, _, _, first, last)] = ops
    assert tag == "insert" and last - first == 1, ops
    assert handler.lineno <= first + 1 <= handler.end_lineno


def test_out_txt_and_shots_match_a_fresh_run(tmp_path):
    import main
    run = subprocess.run([sys.executable, str(HERE / "main.py")], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert run.stdout == read_text("out.txt")
    for name in main.SHOTS:
        assert (tmp_path / "shots" / name).read_text(encoding="utf-8") == read_text(f"shots/{name}")


def test_output_lines_fit_a_slide():
    assert all(len(line) <= 64 and line.isascii() for line in read_text("out.txt").splitlines())


def test_the_shots_show_the_real_price_then_the_buyers_then_the_real_one_again():
    own, kill, save = (json.loads(read_text(f"shots/{name}")) for name in ("own.json", "kill.json", "save.json"))
    assert (own["user"], kill["user"], save["user"]) == ("user 1", "user 2", "user 2")
    for seen, total in ((own, "$40.00"), (kill, "$1.00"), (save, "$40.00")):
        assert (seen["url"], seen["status"]) == ("/orders", 200)
        assert "<dd>1 x Headphones</dd>" in seen["body"] and f"<dd>{total}</dd>" in seen["body"]
