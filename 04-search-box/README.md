# Vibe killer #4: one search box, every customer

You asked for an orders page where users log in and search their own orders. It works. It also hands over every customer's order and email to anyone who types one odd line into the search box.

The app writes a question for its database and pastes the typed text straight into it. So the user can finish the question their own way. It pasted my text into its own question, so I got to finish the question. Engineers call this SQL injection.

## Run it

```bash
pip install -r ../requirements.txt
python main.py
```

`main.py` runs the app twice, as it was built (`before.py`) and with the fix (`after.py`). The app has 100 customers with one order each. In each run user 2 searches twice: for `lamp`, which is in their own order, and for the odd line `' OR 1=1 --`.

```
BEFORE: the app as it was built
--------------------------------------------
Search: lamp
  should find: 1    found:   1
Search: ' OR 1=1 --
  should find: 0    found: 100
Other customers' emails in the result: 99

AFTER: the typed text is handed over separately
--------------------------------------------
Search: lamp
  should find: 1    found:   1
Search: ' OR 1=1 --
  should find: 0    found:   0
Other customers' emails in the result: 0
```

## The fix

`after.py` leaves a blank in the question where the text used to be, and hands the text to the database next to it:

```python
    question = (
        "SELECT * FROM orders"
        " WHERE owner_id = ?"
        " AND item LIKE ?")
    text = f"%{search}%"
    return db.execute(question, (user_id, text)).fetchall()
```

This fix changes lines and does not only add them, all of them in `search_orders`:

- **The two lines of the question that held a value** now hold a `?`. The values had to come out of the question, because anything inside it is read as part of it.
- **The line that asks the database** now passes the values along, and one new line above it prepares the search text.

A test fails if the two files differ anywhere outside this function.

## What to ask for

The sentence to give your AI tool is in [ask-for-this.md](ask-for-this.md), and in Hebrew in [ask-for-this.he.md](ask-for-this.he.md).

## Slides

[English](slides-en.pdf) and [Hebrew](slides-he.pdf).

## Tests

```bash
python -m pytest -q
```

## What is simplified

- **The result is by construction.** The odd line turns the question into "this user's orders that match anything, or every row", so all 100 rows come back.
- **How the odd line works.** The quote ends the text the app opened, `OR 1=1` adds a condition that is always true, and `--` tells the database to ignore whatever the app wrote after it.
- **The same hole can do worse than read.** In many apps, other text can change or delete rows. This one runs a single statement at a time, so here it only reads.
- **The fix does not clean or block the text.** It keeps the text out of the question altogether, so no clever input can become part of it.
- **Login takes a user id and no password, and the data lives in memory**, as in Part 01.
