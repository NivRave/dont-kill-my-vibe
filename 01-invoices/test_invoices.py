import difflib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read_text(name: str) -> str:
    return (HERE / name).read_text(encoding="utf-8")


def test_before_every_user_reads_someone_elses_invoice():
    import before
    import main
    assert main.run(before.app) == {"own": 100, "others": 100}


def test_after_nobody_does_and_own_invoices_still_work():
    import after
    import main
    assert main.run(after.app) == {"own": 100, "others": 0}


def test_the_two_apps_differ_only_by_the_check():
    diff = difflib.unified_diff(read_text("before.py").splitlines(), read_text("after.py").splitlines(), n=0, lineterm="")
    changed = [line for line in diff if line[:1] in "+-" and line[:3] not in ("+++", "---")]
    code = [line for line in changed if not line[1:].lstrip().startswith(('"""', "#"))]
    assert all(line.startswith("+") for line in code) and 1 <= len(code) <= 3, changed


def test_out_txt_and_shots_match_a_fresh_run(tmp_path):
    import main
    run = subprocess.run([sys.executable, str(HERE / "main.py")], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert run.stdout == read_text("out.txt")
    for name in main.SHOTS:
        assert (tmp_path / "shots" / name).read_text(encoding="utf-8") == read_text(f"shots/{name}")


def test_output_lines_fit_a_slide():
    assert all(len(line) <= 64 and line.isascii() for line in read_text("out.txt").splitlines())


def test_the_shots_show_user_2_at_their_own_invoice_then_at_user_1s():
    import json
    own, kill, save = (json.loads(read_text(f"shots/{name}")) for name in ("own.json", "kill.json", "save.json"))
    assert (own["url"], own["status"]) == ("/invoices/2", 200) and "user 2" in own["body"]
    assert (kill["url"], kill["status"]) == ("/invoices/1", 200) and "user 1" in kill["body"]
    assert (save["url"], save["status"]) == ("/invoices/1", 404) and "user 1" not in save["body"]
