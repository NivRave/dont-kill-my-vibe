"""What fit.js reports, checked in a real browser. Skipped where no browser is installed."""
import copy
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402

EP_DIR = HERE / "fixture-episode"
EP = json.loads((EP_DIR / "episode.json").read_text(encoding="utf-8"))
SRC = build.REPO / EP["source_folder"]


@pytest.fixture(scope="module")
def page():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            chrome = os.environ.get("CHROME_PATH")
            browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        except Exception as error:      # no browser on this machine
            pytest.skip(f"no browser: {error}")
        yield browser.new_page(viewport={"width": build.PAGE_W, "height": build.PAGE_H})
        browser.close()


def problems_of(page, tmp_path, slide: dict, lang: str = "en") -> str:
    ep = copy.deepcopy(EP)
    ep["slides"] = [slide]
    source = tmp_path / "slide.html"
    source.write_text(build.build_pages(ep, SRC, EP_DIR, lang)[1][1], encoding="utf-8")
    page.goto(source.as_uri())
    page.wait_for_function("document.documentElement.dataset.ready === '1'")
    return page.evaluate("document.documentElement.dataset.problems")


def test_a_slide_left_mostly_empty_is_reported(page, tmp_path):
    slide = {"kind": "plain", "mood": "kill", "heading": "The kill", "lead": "One line and nothing else."}
    assert "empty" in problems_of(page, tmp_path, slide)


def test_a_full_slide_is_not_reported(page, tmp_path):
    slide = copy.deepcopy(EP["slides"][0])
    slide["body"] = ["A line of text that says one thing."] * 5
    slide["caption"] = "A caption under the picture."
    assert problems_of(page, tmp_path, slide) == ""


def test_text_that_reaches_the_footer_is_reported(page, tmp_path):
    slide = {"kind": "plain", "mood": "kill", "heading": "The kill", "body": ["A line of text that says one thing."] * 20}
    assert "footer" in problems_of(page, tmp_path, slide)
