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


def test_before_one_at_a_time_sells_one_ticket():
    import before
    import main
    assert sorted(main.sell(before, together=False)) == [200] + [409] * 9


def test_before_at_the_same_moment_sells_ten_tickets_for_one_seat():
    import before
    import main
    assert main.sell(before, together=True) == [200] * 10
    assert before.tickets_sold(1) == 10 and before.seats_left(1) == -9


def test_after_sells_one_ticket_either_way():
    import after
    import main
    for together in (False, True):
        assert sorted(main.sell(after, together)) == [200] + [409] * 9
        assert after.tickets_sold(1) == 1 and after.seats_left(1) == 0


def test_after_refuses_before_charging(monkeypatch):
    import after
    import main
    charged, charge = [], after.charge

    async def counted(user_id):
        charged.append(user_id)
        await charge(user_id)

    monkeypatch.setattr(after, "charge", counted)
    main.sell(after, together=True)
    assert len(charged) == 1


def test_the_two_apps_differ_only_in_buy_and_take_seat():
    changed = changed_code()
    assert {name for name, _ in changed} == {"buy", "take_seat"} and len(changed) <= 8, changed


def test_out_txt_and_shots_match_a_fresh_run(tmp_path):
    import main
    run = subprocess.run([sys.executable, str(HERE / "main.py")], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert run.stdout == read_text("out.txt")
    for name in main.SHOTS:
        assert (tmp_path / "shots" / name).read_text(encoding="utf-8") == read_text(f"shots/{name}")


def test_output_lines_fit_a_slide():
    assert all(len(line) <= 64 and line.isascii() for line in read_text("out.txt").splitlines())


def test_the_shots_show_a_ticket_then_the_event_after_each_rush():
    own, kill, save = (json.loads(read_text(f"shots/{name}")) for name in ("own.json", "kill.json", "save.json"))
    assert (own["user"], own["status"]) == ("user 1", 200) and "<dd>Friday show</dd>" in own["body"]
    assert kill["url"] == save["url"] == "/events/1"
    assert "<dd>-9</dd>" in kill["body"] and "<dd>10</dd>" in kill["body"]
    assert "<dd>0</dd>" in save["body"] and "<dd>1</dd>" in save["body"]
