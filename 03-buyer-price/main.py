"""Run the shop before and after the fix and print what happened.

    python main.py

100 buyers order the same headphones, one pair each. First every buyer sends
the real price with the order, then every buyer sends a price of their own.
The output is saved in out.txt, and what users 1 and 2 saw in the browser is
saved in shots/.
"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

import after
import before

BUYERS = 100
REAL_PRICE = before.PRICE
OWN_PRICE = 100        # what a buyer types into the page instead, in cents
SHOTS = ("own.json", "kill.json", "save.json")
RULE = "-" * 44


def money(cents: int) -> str:
    return f"${cents / 100:.2f}"


def place_order(client: TestClient, user: int, price: int):
    token = client.post("/login", params={"user_id": user}).json()["token"]
    return client.post("/orders", json={"product_id": 1, "quantity": 1, "price": price},
                       headers={"Authorization": f"Bearer {token}"})


def run(shop, price: int) -> int:
    """What the shop took, in cents, when every buyer sent this price."""
    shop.reset()
    client = TestClient(shop.app)
    for user in range(1, BUYERS + 1):
        place_order(client, user, price)
    return shop.takings()


def shot(shop, user: int, price: int, shot_file: str) -> int:
    """Save what one user sees in the browser after ordering, and return what they were charged."""
    shop.reset()
    reply = place_order(TestClient(shop.app), user, price)
    seen = {"url": "/orders", "user": f"user {user}", "status": reply.status_code, "body": reply.text}
    Path("shots").mkdir(exist_ok=True)
    Path("shots", shot_file).write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8", newline="\n")
    return shop.takings()


def report(title: str, shop, shot_file: str) -> None:
    print(title)
    print(RULE)
    for whose, price in (("the real price", REAL_PRICE), ("their own price", OWN_PRICE)):
        print(f"Every buyer sends {whose}, {price / 100:.2f}")
        print(f"  should take: {money(BUYERS * REAL_PRICE)}    took: {money(run(shop, price)):>8}")
    print(f"User 2 orders the headphones: charged {money(shot(shop, 2, OWN_PRICE, shot_file))}")
    print()


def main() -> None:
    print("Don't Kill My Vibe #3: the buyer sets the price")
    print(f"1 product at {money(REAL_PRICE)}. {BUYERS} buyers, 1 order each.")
    print()
    shot(before, 1, REAL_PRICE, SHOTS[0])
    report("BEFORE: the app as it was built", before, SHOTS[1])
    report("AFTER: the price comes from the shop's list", after, SHOTS[2])


if __name__ == "__main__":
    main()
