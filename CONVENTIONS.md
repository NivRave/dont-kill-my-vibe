# Conventions

## Folder names

- One folder per part: `NN-topic`. `NN` is the two-digit part number, `topic`
  is lowercase words joined by hyphens: `01-invoices`.
- Part numbers follow publishing order. A published number is never reused or
  renumbered, because LinkedIn posts link to it.
- The slide episode for a part uses the same name:
  `slides/episodes/01-invoices/`.

## Files in every part

| File | What it is |
| :-- | :-- |
| `before.py` | The app as a builder gets it, with the failure in it |
| `after.py` | The same file plus the fix, and nothing else |
| `main.py` | Runs both apps, prints the result, writes `shots/` |
| `test_*.py` | Tests for the behaviour the post talks about |
| `out.txt` | The unedited output of `python main.py` |
| `shots/*.json` | What a person saw in the browser, saved by `main.py` |
| `ask-for-this.md` | The sentence to give your AI tool so it builds the fix |
| `ask-for-this.he.md` | The same sentence in Hebrew |
| `README.md` | The idea, how to run it, sample output copied from `out.txt`, links to both decks, and a "What is simplified" section |
| `slides-en.pdf`, `slides-he.pdf` | The two LinkedIn carousels, written by `slides/build.py` |

## The two apps

- `before.py` and `after.py` are the same file except for the fix. A test
  compares them and fails if anything else differs.
- The fix adds lines. It does not rewrite the ones that were there.
- The function a slide shows is one whole function of about 15 lines.
- The apps are written by hand to show a pattern. No file, slide or post says
  that an AI tool wrote them, and no tool is named.

## Numbers come from out.txt

Every number in a README, on a slide or in a post comes from `out.txt`. Never
type a number by hand.

- The run must print the same output every time: no timestamps, no measured
  times, no random values in the output. Where real concurrency would change
  the result from run to run, the order of the requests is scripted and the
  README says so.
- Keep output lines to 64 characters or fewer, in plain ASCII. The lines are
  shown on slides.
- Each block of output starts with a line that appears nowhere else, so a
  slide can cut that block out.
- State what was expected next to what happened, so the reader needs no
  arithmetic.
- A number is what the program printed for these settings. Say what the
  settings were wherever the number is used.
- After any change to the code, run `python main.py > out.txt` and copy any
  sample output in the README from it again.

The "What is simplified" section says what the app leaves out or chooses in
order to make its point.

## Two languages

- The repo is in English. Hebrew appears only in the Hebrew deck, the Hebrew
  post and `ask-for-this.he.md`.
- Code, identifiers and program output are English in both decks.
- The Hebrew text is written for Hebrew readers, not translated line by line.

## Slides

- The templates, fonts and build script are in `slides/` and are shared by
  every part. A part does not change them. If a part needs something the
  templates cannot do, that is a change to `slides/` in its own pull request.
- A part adds one folder, `slides/episodes/NN-topic/`, with an `episode.json`
  that holds the text of every slide in both languages.
- Build with `python slides/build.py slides/episodes/NN-topic`. It writes both
  PDFs and a preview image of every slide in `slides/out/`, which is not
  committed. See `slides/README.md`.
- A deck has 8 to 10 slides and at most one code slide.
- Code on a slide is cut from the Python files, terminal output from
  `out.txt` and browser pictures from `shots/`. Nothing on a slide is retyped.

## Checklist for a new part

1. `NN-topic/` with every file in the table above.
2. `python -m pytest -q` passes in the part folder.
3. `python main.py | diff - out.txt` prints nothing.
4. `python slides/build.py slides/episodes/NN-topic` exits 0.
5. Every slide image in `slides/out/NN-topic/` has been looked at, in both
   languages.
6. The part has a row in the root `README.md`.
