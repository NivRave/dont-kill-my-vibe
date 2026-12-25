#!/usr/bin/env python3
"""Build both carousels for one part of Don't Kill My Vibe.

    python slides/build.py slides/episodes/01-invoices

Reads the episode's episode.json and writes:

  <part folder>/slides-en.pdf, slides-he.pdf   the carousels, one 1200 x 1500 px page per slide
  slides/out/<episode>/<lang>/slide-NN.jpg     every slide as an image, for checking by eye
  slides/out/<episode>/<lang>/slide-NN.html    the same slide as a web page, for inspecting it

Each page of a PDF is one flat image, the slide-NN.jpg you check. What you
look at in slides/out/ is exactly what a reader gets.

Code on a slide is cut from the part's Python files, terminal output from its
out.txt and browser pictures from its shots/, so a slide cannot show anything
the repo does not have.

The build exits with status 1 if it finds a problem: text in the wrong
language or with English left unmarked inside Hebrew, a character the fonts
do not have, a number that the program did not print, a picture that had to
shrink too far, text that reaches the footer, a slide left mostly empty, a font
that did not load, or a deck that is not 8 to 10 slides.

Needs: pip install -r slides/requirements.txt, then `playwright install chromium`
(or set CHROME_PATH to an installed Chrome). The fonts are in slides/fonts/.
"""
import html
import json
import math
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lang import LANGS, check_text, direction, inline, pick  # noqa: E402
from pictures import picture  # noqa: E402

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
TEMPLATES = HERE / "templates"
FONTS = HERE / "fonts"
SERIES = json.loads((HERE / "series.json").read_text(encoding="utf-8"))
PAGE_W, PAGE_H = 1200, 1500      # one slide, in px; 4:5
IMAGE_SCALE = 2                  # slides are rendered at 2400 x 3000 px
NUMBER = re.compile(r"\d+(?:\.\d+)?")
MOODS = ("vibe", "kill", "save")
TEXT_FIELDS = ("heading", "lead", "ask", "caption")


def fill(template: str, **values: str) -> str:
    text = (TEMPLATES / template).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{%s}}" % key, value)
    left = re.findall(r"\{\{\w+\}\}", text)
    if left:
        raise SystemExit(f"{template}: unfilled placeholders {left}")
    return text


def font_css() -> str:
    """@font-face rules for the fonts in slides/fonts/, so every machine renders the same text."""
    def face(family: str, file: str, extra: str) -> str:
        if not (FONTS / file).is_file():
            raise SystemExit(f"missing font: {FONTS / file}")
        return f'@font-face {{ font-family: "{family}"; src: url("{(FONTS / file).as_uri()}") format("woff2"); {extra} }}'
    return "\n".join([
        face("Rubik", "Rubik-latin.woff2", "font-weight: 300 900; unicode-range: U+0000-00FF, U+2000-206F;"),
        face("Rubik", "Rubik-hebrew.woff2", "font-weight: 300 900; unicode-range: U+0590-05FF, U+FB1D-FB4F;"),
        face("DejaVu Sans Mono", "DejaVuSansMono.woff2", "font-weight: 400;"),
    ])


def vibeline(mood: str, height: int) -> str:
    """The line under a heading. A full wave while the vibe is on; a wave that goes
    flat where it dies; a flat line that comes back to life where it is saved."""
    width, mid, amp = 1032, height / 2, height / 2 - 6
    alive = 1.0 if mood == "vibe" else 0.3 if height < 60 else 0.62
    cycles = (11.5 if height < 60 else 9) * alive
    end, steps, pts = width * alive, 240, []
    for i in range(steps + 1):
        x = end * i / steps
        fade = 1.0 if mood == "vibe" else min(1.0, (end - x) / 60)      # ease into the flat part
        y = mid - math.sin(2 * math.pi * cycles * i / steps) * amp * fade
        pts.append((x, y))
    if mood != "vibe":
        pts.append((width, mid))
    if mood == "save":                                                   # flat first, then the wave
        pts = [(width - x, y) for x, y in reversed(pts)]
    path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return f'<svg class="vibeline" viewBox="0 0 {width} {height}" preserveAspectRatio="none"><path d="{path}"/></svg>'


# --- text -----------------------------------------------------------------------------------------

def texts(ep: dict):
    """Every text field of the deck as (where, value): the text every part shares, then
    the episode's own. The cover is slide 1."""
    yield "series tagline", SERIES["tagline"]
    yield "closing heading", SERIES["closing"]["heading"]
    yield "closing body", SERIES["closing"]["body"]
    yield "title", ep["title"]
    yield "cover hook", ep["cover"]["hook"]
    yield "next", ep["next"]
    for n, slide in enumerate(ep["slides"], start=2):
        for field in TEXT_FIELDS:
            if field in slide:
                yield f"slide {n} {field}", slide[field]
        if "body" in slide:
            yield f"slide {n} body", slide["body"]


def lines_of(value, lang: str, where: str) -> list:
    picked = pick(value, lang, where)
    return picked if isinstance(picked, list) else [picked]


def check_texts(ep: dict, lang: str) -> list:
    """Language problems in every text field: see lang.check_text."""
    problems = []
    for where, value in texts(ep):
        shared = not isinstance(value, dict)
        for line in lines_of(value, lang, where):
            problems += check_text(line, lang, where, shared=shared)
    return problems


def check_numbers(ep: dict, src: Path, lang: str) -> list:
    """A number in slide text must be printed by the program or be a declared setting."""
    out_txt = src / "out.txt"
    printed = set(NUMBER.findall(out_txt.read_text(encoding="utf-8"))) if out_txt.is_file() else set()
    known = printed | {str(n) for n in ep.get("settings_numbers", [])} | {ep["part"], str(int(ep["part"]))}
    problems = []
    for where, value in texts(ep):
        for line in lines_of(value, lang, where):
            for number in NUMBER.findall(line):
                if number not in known:
                    problems.append(f'{where}: the number {number} is not in out.txt and not in "settings_numbers"')
    return problems


# --- slides ---------------------------------------------------------------------------------------

def slide_content(slide: dict, n: int, src: Path, ep_dir: Path, lang: str) -> str:
    """Everything between the heading and the footer of one content slide."""
    where = f"slide {n}"
    parts = []
    if "lead" in slide:
        parts.append(f'<p class="lead">{inline(pick(slide["lead"], lang, where + " lead"))}</p>')
    if slide["kind"] == "vibe":
        parts.append(f'<blockquote class="ask card">{inline(pick(slide["ask"], lang, where + " ask"))}</blockquote>')
    if slide["kind"] == "save":
        name = "ask-for-this.he.md" if lang == "he" else "ask-for-this.md"
        if not (src / name).is_file():
            raise SystemExit(f'{where}: the part folder has no {name}')
        sentence = (src / name).read_text(encoding="utf-8").strip()
        parts.append(f'<blockquote class="sentence card">{inline(sentence)}</blockquote>')
    if "body" in slide:
        items = "".join(f"<li>{inline(line)}</li>" for line in lines_of(slide["body"], lang, where + " body"))
        parts.append(f'<ul class="points">{items}</ul>')
    specs = slide.get("pictures") or ([slide["picture"]] if slide.get("picture") else [])
    parts += [picture(spec, src, ep_dir, lang) for spec in specs]
    if "caption" in slide:
        parts.append(f'<p class="caption">{inline(pick(slide["caption"], lang, where + " caption"))}</p>')
    return "\n  ".join(parts)


def build_pages(ep: dict, src: Path, ep_dir: Path, lang: str) -> list:
    """Every slide of one deck as (kind, markup): the cover, the content slides, the closing card."""
    code_slides = sum(any(spec["type"] == "code" for spec in slide.get("pictures", [])) for slide in ep["slides"])
    if code_slides > 1:
        raise SystemExit(f"a deck has at most one code slide; this one has {code_slides}")
    script = "<script>\n" + (TEMPLATES / "fit.js").read_text(encoding="utf-8") + "</script>"
    common = dict(lang=lang, dir=direction(lang), fonts=font_css(), script=script,
                  css=(TEMPLATES / "deck.css").read_text(encoding="utf-8"))
    wordmark = "<br>".join(html.escape(line, quote=False) for line in SERIES["wordmark"])
    total = len(ep["slides"]) + 2
    number = str(int(ep["part"]))

    pages = [("cover", fill(
        "cover.html", **common, wordmark=wordmark, vibeline=vibeline("kill", 90),
        tagline=inline(pick(SERIES["tagline"], lang, "series tagline")),
        tag=html.escape(SERIES["tag"] + number), title=inline(pick(ep["title"], lang, "title")),
        hook=inline(pick(ep["cover"]["hook"], lang, "cover hook")),
        author=html.escape(SERIES["author"]), repo=html.escape(SERIES["repo"])))]
    for n, slide in enumerate(ep["slides"], start=2):
        mood = {"vibe": "vibe", "save": "save"}.get(slide["kind"]) or slide.get("mood")
        if slide["kind"] not in ("vibe", "plain", "save") or mood not in MOODS:
            raise SystemExit(f'slide {n}: "kind" is vibe, plain or save, and a plain slide needs "mood": vibe, kill or save')
        pages.append(("slide", fill(
            "slide.html", **common, mood=mood, vibeline=vibeline(mood, 46),
            heading=inline(pick(slide["heading"], lang, f"slide {n} heading")),
            content=slide_content(slide, n, src, ep_dir, lang),
            series=html.escape(SERIES["name"] + " #" + number), number=f"{n} / {total}")))
    pages.append(("closing", fill(
        "closing.html", **common, wordmark=wordmark, vibeline=vibeline("vibe", 90),
        heading=inline(pick(SERIES["closing"]["heading"], lang, "closing heading")),
        body=inline(pick(SERIES["closing"]["body"], lang, "closing body")),
        next=inline(pick(ep["next"], lang, "next")), linkedin=html.escape(SERIES["linkedin"], quote=True),
        author=html.escape(SERIES["author"]), repo=html.escape(SERIES["repo"]))))
    return pages


def deck_problems(pages: list) -> list:
    if not 8 <= len(pages) <= 10:
        return [f"a deck has 8 to 10 slides; this one has {len(pages)}"]
    return []


def flat_html(title: str, lang: str, count: int, links: list) -> str:
    """A page with one full-size image per slide. The PDF is printed from it. A flat image has no
    links of its own, so each link of the closing card gets an invisible link on top of the image."""
    sheets = []
    for n in range(1, count + 1):
        spots = "".join(
            f'<a href="{html.escape(href, quote=True)}" style="left:{x:.1f}px;top:{y:.1f}px;width:{w:.1f}px;height:{h:.1f}px"></a>'
            for href, x, y, w, h in (links if n == count else []))
        sheets.append(f'<div class="sheet"><img src="slide-{n:02d}.jpg" alt="Slide {n}">{spots}</div>')
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>
  @page {{ size: {PAGE_W}px {PAGE_H}px; margin: 0; }}
  html, body {{ margin: 0; }}
  .sheet {{ position: relative; width: {PAGE_W}px; height: {PAGE_H}px; overflow: hidden; break-after: page; }}
  .sheet:last-child {{ break-after: auto; }}
  img {{ display: block; width: {PAGE_W}px; height: {PAGE_H}px; }}
  a {{ position: absolute; display: block; }}
</style></head>
<body>
{chr(10).join(sheets)}
</body></html>
"""


def main(episode_dir: str) -> int:
    from playwright.sync_api import sync_playwright

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")     # a problem line may quote Hebrew
    ep_dir = Path(episode_dir).resolve()
    ep = json.loads((ep_dir / "episode.json").read_text(encoding="utf-8"))
    if ep.get("format") != 3:
        raise SystemExit(f"{ep_dir.name}: episode.json is not format 3; see slides/README.md")
    src = REPO / ep["source_folder"]
    problems, decks = [], {}
    for lang in LANGS:                      # every text problem is found before anything is rendered
        problems += [f"{lang}: {p}" for p in check_texts(ep, lang) + check_numbers(ep, src, lang)]
        decks[lang] = build_pages(ep, src, ep_dir, lang)
        problems += [f"{lang}: {p}" for p in deck_problems(decks[lang])]

    with sync_playwright() as p:
        chrome = os.environ.get("CHROME_PATH")
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        page = browser.new_page(viewport={"width": PAGE_W, "height": PAGE_H}, device_scale_factor=IMAGE_SCALE)
        printer = browser.new_page(viewport={"width": PAGE_W, "height": PAGE_H})
        for lang, pages in decks.items():
            out = HERE / "out" / ep_dir.name / lang
            out.mkdir(parents=True, exist_ok=True)
            links = []
            for n, (kind, markup) in enumerate(pages, start=1):
                name = f"{lang} slide {n}"
                source = out / f"slide-{n:02d}.html"
                source.write_text(markup, encoding="utf-8")
                page.goto(source.as_uri())
                page.wait_for_function("document.documentElement.dataset.ready === '1'")
                failed = page.evaluate("[...document.fonts].filter(f => f.status === 'error').map(f => f.family)")
                if failed:
                    problems.append(f"{name}: font did not load: {', '.join(sorted(set(failed)))}")
                found = page.evaluate("document.documentElement.dataset.problems || ''")
                if found:
                    problems.append(f"{name}: {found}")
                if kind == "closing":
                    links = [link for link in page.evaluate(
                        "[...document.querySelectorAll('a[href]')].map(a => { const r = a.getBoundingClientRect();"
                        " return [a.href, r.x, r.y, r.width, r.height]; })") if link[0].startswith("http") and link[3]]
                    if len(links) < 2:
                        problems.append(f"{name}: the closing card should carry two links (GitHub and LinkedIn)")
                page.screenshot(path=str(out / f"slide-{n:02d}.jpg"), type="jpeg", quality=92)
            title = pick(ep["document_title"], lang, "document_title")
            flat = out / "flat.html"
            flat.write_text(flat_html(title, lang, len(pages), links), encoding="utf-8")
            printer.goto(flat.as_uri())
            printer.wait_for_function("[...document.images].every(i => i.complete && i.naturalWidth > 0)")
            pdf = src / f"slides-{lang}.pdf"
            printer.pdf(path=str(pdf), width=f"{PAGE_W}px", height=f"{PAGE_H}px", print_background=True)
            print(f"wrote {pdf.relative_to(REPO)} ({len(pages)} slides) and previews in {out.relative_to(REPO)}/")
        browser.close()

    for problem in problems:
        print("PROBLEM:", problem)
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.exit(main(sys.argv[1]))
