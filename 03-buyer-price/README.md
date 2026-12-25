# Vibe killer #3: the buyer sets the price

You asked for a shop where people log in, pick a product and pay. It works. It also lets any buyer decide what the product costs.

The order page sends the price along with the order, and the app charges whatever arrives. Anything the browser sends, the buyer can change. The price went through the buyer's hands, and the app believed it. Engineers have a rule for this: never trust the client.

## Run it

```bash
pip install -r ../requirements.txt
python main.py
```

`main.py` runs the app twice, as it was built (`before.py`) and with the fix (`after.py`). In each run 100 buyers order the same $40.00 headphones, one pair each. First every buyer sends the real price, then every buyer sends 1.00.

```
BEFORE: the app as it was built
--------------------------------------------
Every buyer sends the real price, 40.00
  should take: $4000.00    took: $4000.00
Every buyer sends their own price, 1.00
  should take: $4000.00    took:  $100.00
User 2 orders the headphones: charged $1.00

AFTER: the price comes from the shop's list
--------------------------------------------
Every buyer sends the real price, 40.00
  should take: $4000.00    took: $4000.00
Every buyer sends their own price, 1.00
  should take: $4000.00    took: $4000.00
User 2 orders the headphones: charged $40.00
```

## The fix

`after.py` is `before.py` plus one line in `create_order`, before the total is worked out:

```python
    order.price = product["price"]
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

- **The result is by construction.** Nothing in `before.py` compares the price it was sent with its own, so every one of the 100 orders is charged what the buyer sent.
- **There is no real page.** The order "page" is the JSON the app receives, which is exactly what a buyer changes with the browser's Inspect tool or by sending the request themselves.
- **The same hole takes a made-up discount or total.** The fix is the same: take from the browser only what the user chose, and work out the rest on the server.
- **A negative quantity still goes through, in both versions.** How many to buy is the buyer's choice, so looking up the price does not catch it. It needs a check of its own: at least one.
- **Hiding the price field, or checking it in the page's own code, changes nothing.** The buyer controls the page.
- **Nothing is charged.** `takings()` adds up the order totals.
- **Login takes a user id and no password, and the data lives in memory**, as in Part 01.
