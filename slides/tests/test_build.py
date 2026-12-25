import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402
from build import build_pages, check_numbers, check_texts, deck_problems  # noqa: E402

EP_DIR = HERE / "fixture-episode"
EP = json.loads((EP_DIR / "episode.json").read_text(encoding="utf-8"))
SRC = build.REPO / EP["source_folder"]


def with_body(ep, slide, lang, lines):
    ep = copy.deepcopy(ep)
    ep["slides"][slide]["body"] = {"en": ["A line."], "he": ["שורה."], lang: lines}
    return ep


def test_the_hebrew_deck_is_right_to_left_and_windows_are_not():
    pages = build_pages(EP, SRC, EP_DIR, "he")
    assert all('<html lang="he" dir="rtl">' in markup for _, markup in pages)
    assert '<figure class="window browser" dir="ltr">' in pages[1][1]


def test_the_english_deck_is_left_to_right():
    assert all('<html lang="en" dir="ltr">' in markup for _, markup in build_pages(EP, SRC, EP_DIR, "en"))


def test_both_decks_have_the_same_slides():
    en, he = build_pages(EP, SRC, EP_DIR, "en"), build_pages(EP, SRC, EP_DIR, "he")
    assert [kind for kind, _ in en] == [kind for kind, _ in he] == ["cover", "slide", "slide", "slide", "closing"]


def test_the_save_slide_shows_the_sentence_from_the_part_folder():
    he = (SRC / "ask-for-this.he.md").read_text(encoding="utf-8").strip()
    en = (SRC / "ask-for-this.md").read_text(encoding="utf-8").strip()
    assert he in build_pages(EP, SRC, EP_DIR, "he")[-2][1]
    assert en in build_pages(EP, SRC, EP_DIR, "en")[-2][1]


def test_each_slide_takes_the_colour_of_its_mood():
    pages = build_pages(EP, SRC, EP_DIR, "en")
    assert "mood-vibe" in pages[0][1] and "mood-kill" in pages[1][1] and "mood-save" in pages[3][1]


def test_a_number_missing_from_out_txt_is_reported_per_language():
    ep = with_body(EP, slide=1, lang="he", lines=["7 מתוך 100"])
    assert "7" in check_numbers(ep, SRC, "he")[0]
    assert check_numbers(ep, SRC, "en") == []


def test_the_fixture_has_no_number_or_text_problems():
    for lang in ("en", "he"):
        assert check_numbers(EP, SRC, lang) == [] and check_texts(EP, lang) == []


def test_unwrapped_english_in_a_hebrew_slide_is_reported_with_its_place():
    ep = with_body(EP, slide=0, lang="he", lines=["בלי user_id."])
    assert "slide 2" in check_texts(ep, "he")[0] and "user_id" in check_texts(ep, "he")[0]


def test_a_missing_language_stops_the_build_before_rendering():
    ep = copy.deepcopy(EP)
    del ep["slides"][0]["heading"]["he"]
    with pytest.raises(SystemExit, match="slide 2 heading.*he"):
        build_pages(ep, SRC, EP_DIR, "he")


def test_more_than_one_code_slide_is_refused():
    ep = copy.deepcopy(EP)
    for slide, func in ((0, "greet"), (1, "part")):
        ep["slides"][slide]["pictures"] = [{"type": "code", "file": "app.py", "func": func}]
    with pytest.raises(SystemExit, match="one code slide"):
        build_pages(ep, SRC, EP_DIR, "en")


def test_slide_count_outside_8_to_10_is_a_problem():
    assert "8 to 10" in deck_problems(build_pages(EP, SRC, EP_DIR, "en"))[0]      # the fixture has 5 pages


def test_the_text_shared_by_every_part_is_checked_too(monkeypatch):
    series = copy.deepcopy(build.SERIES)
    series["tagline"]["he"] = "מה נשבר עם AI"
    monkeypatch.setattr(build, "SERIES", series)
    assert "series tagline" in check_texts(EP, "he")[0] and "AI" in check_texts(EP, "he")[0]
