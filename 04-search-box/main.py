"""Run the app before and after the fix and print what happened.

    python main.py

100 customers have one order each. User 2 searches their own orders twice:
for the word lamp, and for one odd line. The output is saved in out.txt, and
what user 2 saw in the browser is saved in shots/.
"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

import after
import before

CUSTOMERS = before.CUSTOMERS
USER = 2
WORD = "lamp"
ODD_LINE = "' OR 1=1 --"
SHOTS = ("own.json", "kill.json", "save.json")
RULE = "-" * 44


def shot(shop, search: str, shot_file: str) -> None:
    """Save what user 2 sees in the browser after one search."""
    client = TestClient(shop.app)
    token = client.post("/login", params={"user_id": USER}).json()["token"]
    reply = client.get("/orders", params={"search": search}, headers={"Authorization": f"Bearer {token}"})
    seen = {"url": f"/orders?search={search}", "user": f"user {USER}", "status": reply.status_code, "body": reply.text}
    Path("shots").mkdir(exist_ok=True)
    Path("shots", shot_file).write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8", newline="\n")


def report(title: str, shop, shot_file: str) -> None:
    print(title)
    print(RULE)
    for search, should_find in ((WORD, 1), (ODD_LINE, 0)):
        found = shop.search_orders(USER, search)
        print(f"Search: {search}")
        print(f"  should find: {should_find}    found: {len(found):>3}")
    print(f"Other customers' emails in the result: {sum(order['owner_id'] != USER for order in found)}")
    print()
    shot(shop, ODD_LINE, shot_file)


def main() -> None:
    print("Don't Kill My Vibe #4: one search box, every customer")
    print(f"{CUSTOMERS} customers, 1 order each. User {USER} searches.")
    print()
    shot(before, WORD, SHOTS[0])
    report("BEFORE: the app as it was built", before, SHOTS[1])
    report("AFTER: the typed text is handed over separately", after, SHOTS[2])


if __name__ == "__main__":
    main()
