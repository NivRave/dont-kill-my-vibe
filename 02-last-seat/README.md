# Vibe killer #2: one seat left, ten people bought it

You asked for a ticket shop where people log in and buy a seat until the seats run out. It works. It also sells the last seat to everyone who presses Buy at the same moment.

The app looks whether a seat is left, charges the card, and only then takes the seat. While one buyer is paying, the others are looking too, and they all see a free seat. It looked, then it took. Everyone looked before anyone took. Engineers call this a race condition.

## Run it

```bash
pip install -r ../requirements.txt
python main.py
```

`main.py` runs the app twice, as it was built (`before.py`) and with the fix (`after.py`). In each run 10 buyers want the 1 seat that is left. First they buy one at a time, then all 10 at the same moment.

```
BEFORE: the app as it was built
--------------------------------------------
10 buyers, one at a time
  should get a ticket:  1    got a ticket:  1
10 buyers, at the same moment
  should get a ticket:  1    got a ticket: 10
Seats left after the rush: -9

AFTER: looking and taking in one step
--------------------------------------------
10 buyers, one at a time
  should get a ticket:  1    got a ticket:  1
10 buyers, at the same moment
  should get a ticket:  1    got a ticket:  1
Seats left after the rush: 0
```

## The fix

`after.py` takes the seat in the same step that checks for it, before the charge. In `buy`:

```python
    if not take_seat(event_id):
        return error_page(409, "Sold out")
    await charge(user_id)
    return ticket_page(save_ticket(event_id, user_id))
```

and in `take_seat`, one database statement that takes a seat only if one is left, and says whether it did:

```python
    taken = db.execute("UPDATE events SET seats_left = seats_left - 1 WHERE id = ? AND seats_left > 0", (event_id,))
    return taken.rowcount == 1
```

This fix changes lines and does not only add them:

- **In `buy`**, the line that looked (`if seats_left(event_id) < 1:`) now takes the seat, and the separate `take_seat(event_id)` after the charge is gone. As long as looking and taking are two steps, another buyer can fit between them.
- **In `take_seat`**, the `UPDATE` got a condition, because it used to subtract one without asking. The new line under it returns the answer.

A test fails if the two files differ anywhere outside these two functions.

## What to ask for

The sentence to give your AI tool is in [ask-for-this.md](ask-for-this.md), and in Hebrew in [ask-for-this.he.md](ask-for-this.he.md).

## Slides

[English](slides-en.pdf) and [Hebrew](slides-he.pdf).

## Tests

```bash
python -m pytest -q
```

## What is simplified

- **The payment is a pause of zero length.** A real one takes about a second, which makes the gap between looking and taking wider, not narrower.
- **The order of the requests is scripted.** The ten requests are started together inside one program, so the result is the same on every run. On a real server the overlap depends on timing, which is why this bug shows up on a busy day and never on your laptop.
- **The fix is one database statement** that takes a seat only if one is left. A lock or a transaction around the look and the take would also work.
- **Nobody is refunded.** With the fix, nobody needs to be.
- **Login takes a user id and no password, and the data lives in memory**, as in Part 01.
