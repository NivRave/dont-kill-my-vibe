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
- The fix is as small as it can be. Where it has to change a line and not only
  add one, the README says which lines and why.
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
  Run it from bash. PowerShell's `>` writes UTF-16, which the tests reject.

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

## The shape of a deck

Part 01 is the reference. A new deck is put next to `01-invoices/slides-en.pdf`
and `slides-he.pdf` before anyone else sees it, and it should look like the
next part of the same series.

Every deck tells the same story in the same order, in nine slides. A part may
use eight or ten when its story needs it, but the order does not change.

| Slide | Colour | What it does | Its picture |
| :-- | :-- | :-- | :-- |
| Cover | Yellow | The vibe killer in the builder's words, and the number | |
| The vibe | Yellow | What you asked for, in your words, and the app working | A browser page of it working |
| What you didn't say | Yellow | The one thing the request left out, and one everyday comparison | A diagram with the missing piece dashed |
| The kill | Red | One person doing the thing that should not work | A browser page of it working anyway |
| The receipt | Red | The run: what should have happened next to what did | The "before" block of `out.txt` |
| The missing lines | Red | The fix as code, with the added lines marked. The engineer's name for it, once | The one function, from `after.py` |
| The save | Green | The sentence to give your AI tool | The same diagram with the piece in place |
| After the fix | Green | The same run again | The "after" block of `out.txt`, and the browser page now refusing |
| Closing card | Yellow | Where the code is, and the next vibe killer | |

Rules that keep the parts alike:

- **One failure and one fix per part.** Anything else that is true goes in the
  README.
- **The builder's words on the slides.** The engineer's term appears once, on
  the code slide. Explain a status code the first time it shows.
- **The slide says "you asked for", never "the AI wrote".** The vibe slide
  shows the builder's own request and no reply.
- **Every slide is full.** The build fails a slide that leaves more empty
  space than the emptiest slide of Part 01. Fill it with a picture or a
  caption that adds something, not with a longer sentence.
- **A heading is two to four words. A lead is one sentence.** List lines fit
  on one line where they can.
- **The two diagrams of a part are one file copied,** with only the fixed
  piece changed.
- **The sentence to paste asks for three things:** the check, what to answer
  when it fails, and a test that proves it.
- **The cover's number is named with its setup** in the post and the README:
  how many users, what they did.

## Checklist for a new part

1. `NN-topic/` with every file in the table above.
2. `python -m pytest -q` passes in the part folder.
3. `python main.py | diff - out.txt` prints nothing.
4. `python slides/build.py slides/episodes/NN-topic` exits 0.
5. Every slide image in `slides/out/NN-topic/` has been looked at, in both
   languages.
6. Both decks have been compared with the Part 01 decks, slide by slide.
7. The part has a row in the root `README.md`.
