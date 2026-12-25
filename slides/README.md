# Slides

Templates, fonts and the build script for the carousels of Don't Kill My Vibe. One command writes a part's two carousels, English and Hebrew.

Everything here is shared by all parts. A part adds only its own folder under `episodes/`.

## Setup

```bash
pip install -r slides/requirements.txt
playwright install chromium
```

The fonts are in `fonts/`, so nothing has to be installed on the machine.

## Build one part

```bash
python slides/build.py slides/episodes/01-invoices
```

| Written | What it is |
| :--- | :--- |
| `NN-topic/slides-en.pdf`, `slides-he.pdf` | The carousels: one 1200 x 1500 px page per slide. Each page is one flat image |
| `slides/out/NN-topic/en/slide-01.jpg` ... | Every slide as a 2400 x 3000 px image. These are the images in the PDF. Look at each one |
| `slides/out/NN-topic/en/slide-01.html` ... | The same slide as a web page. Open it in a browser to inspect it |

`slides/out/` is not committed.

The PDF holds pictures of the slides, not live text. LinkedIn turns every page into a picture anyway, and with flat images what you check in `slides/out/` is exactly what a reader sees. The two links on the closing card stay clickable: the build lays an invisible link over each one.

The build exits with status 1 and prints a line starting with `PROBLEM:` when:

- a text field has English letters, or a number glued to a symbol, inside Hebrew without the marks described below.
- the English text has Hebrew letters in it, or the Hebrew text has no Hebrew.
- a text has a character the fonts are not known to draw, such as an emoji or an arrow.
- a number in slide text is neither in the part's `out.txt` nor listed under `settings_numbers`.
- a picture had to shrink too far to fit, or its text became too small to read.
- text or a picture reaches the footer, or leaves the slide sideways.
- a slide is left mostly empty: more than 360 px free above the footer. The emptiest slide of Part 01 leaves 347.
- a font did not load.
- the deck is not 8 to 10 slides, or the closing card lost its two links.

It stops before rendering when a text field has one language missing, or when the deck has more than one code slide.

## The look

Every slide takes the colour of the moment: yellow while the vibe is on, red where it dies, green where it is saved. The line under each heading says the same thing: a wave, a wave that goes flat, a flat line that comes back to life.

| Slide | Template | Colour |
| :--- | :--- | :--- |
| Cover | `templates/cover.html` | Yellow |
| Content slides | `templates/slide.html` | Set by the slide |
| Closing card | `templates/closing.html` | Yellow |

`templates/deck.css` holds the whole look. `templates/fit.js` runs in every slide: it sizes code and terminal text so the longest line fills its window, and shrinks pictures that are too tall. `series.json` holds the text that is the same in every part.

## Two languages

One set of templates serves both decks. Direction comes from `dir` on `<html>`, and the stylesheet uses logical positions, so the Hebrew deck is the mirror of the English one. Code, terminal and browser windows stay left to right in both.

A text field in `episode.json` is `{"en": "...", "he": "..."}`. A plain string is used as it is in both decks.

Marks inside a text:

| Mark | Shows as | Use it for |
| :--- | :--- | :--- |
| `**text**`, `*text*` | Bold, italic | |
| `` `user_id` `` | A small code chip | An identifier, a request, a file name |
| `{login}` | Plain text | English words, or a number with a symbol such as `{100%}`, inside a Hebrew sentence |

The last two are laid out left to right as one unit. Without them, a Hebrew sentence that ends in an English word gets its full stop on the wrong side. A bare number such as 100 needs no mark.

## episode.json

```json
{
  "format": 3,
  "part": "01",
  "title": {"en": "Anyone can read anyone's invoices", "he": "..."},
  "source_folder": "01-invoices",
  "document_title": {"en": "...", "he": "..."},
  "cover": {"hook": {"en": "...", "he": "..."}},
  "next": {"en": "Next: ...", "he": "..."},
  "settings_numbers": [],
  "slides": [ ... ]
}
```

- `title` is the vibe killer in the builder's words. It goes on the cover.
- `document_title` becomes the title of each PDF.
- `next` is the line on the closing card about the next part.
- `settings_numbers` lists numbers that may appear in slide text although the program does not print them. The part's own number is always allowed.

One content slide:

```json
{
  "kind": "plain",
  "mood": "kill",
  "heading": {"en": "The kill", "he": "..."},
  "lead": {"en": "User 2 opens invoice 1. The app hands it over.", "he": "..."},
  "body": {"en": ["A line.", "Another line."], "he": ["...", "..."]},
  "pictures": [{"type": "browser", "file": "shots/kill.json", "highlight": "user 1"}],
  "caption": {"en": "That is not user 2's invoice.", "he": "..."}
}
```

| `kind` | What it is |
| :--- | :--- |
| `vibe` | Yellow. `ask` holds what the builder asked for, shown in a card. It is the builder's own words; no slide shows a reply from an AI tool |
| `plain` | Needs `mood`: `vibe`, `kill` or `save` |
| `save` | Green. Shows the sentence from the part's `ask-for-this.md`, or `ask-for-this.he.md` in the Hebrew deck |

`lead`, `body`, `pictures` and `caption` are optional on every kind. Pictures go under the text, in order.

The four kinds of picture:

| `type` | Fields | Shows |
| :--- | :--- | :--- |
| `code` | `file`, `func`, optional `mark` | One whole function from a Python file in the part folder, with its decorators. `mark` is a list: a string marks every line containing it as added, and `["text", 2]` marks the first line containing the text and the line after it |
| `terminal` | `from`, `until`, optional `highlight`, optional `file` | Lines of `out.txt`, from the first line containing `from` up to the first later line containing `until` (`null` for the end of the file). The line containing `highlight` is marked |
| `browser` | `file`, optional `highlight` | A page from `shots/`, in a browser window with its address and who is signed in. `highlight` points at one value on the page |
| `diagram` | `file` | An `.svg` file in the episode folder. A `<text>` element with a `data-he` attribute shows that text in the Hebrew deck |

## Fonts

| File | Used for | Licence |
| :--- | :--- | :--- |
| `Rubik-latin.woff2`, `Rubik-hebrew.woff2` | All text, in both languages | SIL Open Font License, `LICENSE-Rubik.txt` |
| `DejaVuSansMono.woff2` | Code, terminal output, addresses | `LICENSE-DejaVuSansMono.txt` |

They hold the Latin and Hebrew letters. A character outside them, such as an arrow, an emoji or a Hebrew vowel point, would fall back to a font on the machine and look different from one machine to the next, so the build refuses it.

## Tests

```bash
python -m pytest slides/tests -q
```

They need no browser. `tests/fixture-episode/` is a three-slide episode the tests build pages from.
