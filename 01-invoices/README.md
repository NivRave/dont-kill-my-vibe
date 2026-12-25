# Vibe killer #1: anyone can read anyone's invoices

You asked for an invoicing app where users log in and see their invoices. It works. It also lets any logged-in user open any other user's invoice, by changing one number in the address.

The app checks that you are logged in. Nothing checks that the invoice you asked for is yours. Engineers call the missing part an ownership check, and the failure has a name too: an insecure direct object reference, or IDOR.

## Run it

```bash
pip install -r ../requirements.txt
python main.py
```

`main.py` runs the app twice, as it was built (`before.py`) and with the fix (`after.py`). In each run 100 users log in, and every user opens their own invoice and then the next user's invoice.

```
BEFORE: the app as it was built
--------------------------------------------
Every user opens their own invoice
  should work: 100    worked: 100
Every user opens the next user's invoice
  should work:   0    worked: 100
User 2 opens /invoices/1: status 200

AFTER: one ownership check added
--------------------------------------------
Every user opens their own invoice
  should work: 100    worked: 100
Every user opens the next user's invoice
  should work:   0    worked:   0
User 2 opens /invoices/1: status 404
```

## The fix

`after.py` is `before.py` plus two lines in `get_invoice`:

```python
    if invoice["owner_id"] != user_id:
        return error_page(404, "Not found")
```

A test fails if the two files differ in anything else.

## What to ask for

The sentence to give your AI tool is in [ask-for-this.md](ask-for-this.md), and in Hebrew in [ask-for-this.he.md](ask-for-this.he.md).

## Slides

[English](slides-en.pdf) and [Hebrew](slides-he.pdf).

## Tests

```bash
python -m pytest -q
```

## What is simplified

- **The numbers are a demonstration.** The 100 users and their invoices are made up by the app when it starts, and user n owns invoice n. Every request for someone else's invoice works in `before.py` because nothing stops it, so the count is 100 of 100 by construction. A real app with this flaw leaks the same way; how much depends on how many invoices it holds.
- **Login takes a user id and no password.** The part is about what happens after login.
- **The data lives in memory** and is gone when the program ends.
- **Requests are made in-process** with FastAPI's test client, so no server has to be started. `shots/` holds what the browser would have shown.
- **The fix answers 404, not 403.** "Not found" does not tell the person asking that invoice 1 exists. Many teams choose this; some prefer 403.
- **One check in one function.** In a larger app the same check belongs in one shared place, so that a new page cannot forget it.
