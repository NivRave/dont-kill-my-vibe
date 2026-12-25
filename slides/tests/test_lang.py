import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lang import check_text, direction, inline, pick  # noqa: E402


def test_pick_returns_the_language_asked_for():
    assert pick({"en": "The kill", "he": "ההרג"}, "he", "slide 3 title") == "ההרג"


def test_pick_gives_a_plain_string_to_both_decks():
    assert pick("Vibe killer #1", "he", "cover tag") == "Vibe killer #1"


def test_pick_gives_a_plain_list_to_both_decks():
    assert pick(["a", "b"], "he", "slide 2 body") == ["a", "b"]


def test_pick_names_the_missing_language():
    with pytest.raises(SystemExit, match="slide 3 title.*he"):
        pick({"en": "The kill"}, "he", "slide 3 title")


def test_direction():
    assert (direction("en"), direction("he")) == ("ltr", "rtl")


def test_backticks_become_an_isolated_code_chip():
    assert inline("בלי `user_id`.") == 'בלי <bdi dir="ltr" class="code">user_id</bdi>.'


def test_braces_become_an_isolated_plain_run():
    assert inline("{100%} מהבקשות") == '<bdi dir="ltr">100%</bdi> מהבקשות'


def test_bold_and_markup_characters():
    assert inline("a **b** <c>") == "a <b>b</b> &lt;c&gt;"


def test_unwrapped_latin_in_hebrew_is_a_problem():
    assert "user_id" in check_text("בלי user_id.", "he", "slide 3")[0]


def test_wrapped_latin_in_hebrew_is_fine():
    assert check_text("בלי `user_id` אחרי {login}.", "he", "slide 3") == []


def test_a_number_with_a_symbol_in_hebrew_must_be_wrapped():
    assert "100%" in check_text("100% מהבקשות", "he", "slide 3")[0]
    assert check_text("{100%} מהבקשות, 100 מתוך 100.", "he", "slide 3") == []


def test_hebrew_letters_in_the_english_deck_are_a_problem():
    assert check_text("The kill ההרג", "en", "slide 3")


def test_a_hebrew_field_without_hebrew_letters_is_a_problem():
    assert check_text("{The kill}", "he", "slide 3")


@pytest.mark.parametrize("bad", ["→", "🎉", "הַ"])
def test_characters_the_fonts_lack_are_a_problem(bad):
    assert any(c in check_text(f"x {bad}", "en", "slide 3")[0] for c in bad)
