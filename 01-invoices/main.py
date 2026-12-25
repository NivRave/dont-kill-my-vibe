"""Run the app before and after the fix and print what happened.

    python main.py

100 users log in. Each opens their own invoice, then the next user's
invoice (user 100 opens invoice 1). The output is saved in out.txt, and
what user 2 saw in the browser is saved in shots/.
"""
import json
from pathlib import Path

from fastapi.testclient import TestClient

import after
import before

USERS = before.USERS
SHOTS = ("own.json", "kill.json", "save.json")
RULE = "-" * 44


def sign_in(client: TestClient, user: int) -> dict:
    token = client.post("/login", params={"user_id": user}).json()["token"]
    return {"Authorization": f"Bearer {token}"}


def run(app) -> dict:
    """How many users could open their own invoice, and how many someone else's."""
    client = TestClient(app)
    own = others = 0
    for user in range(1, USERS + 1):
        headers = sign_in(client, user)
        own += client.get(f"/invoices/{user}", headers=headers).status_code == 200
        others += client.get(f"/invoices/{user % USERS + 1}", headers=headers).status_code == 200
    return {"own": own, "others": others}


def shot(app, user: int, invoice: int) -> dict:
    """What one user sees in the browser when opening one invoice."""
    client = TestClient(app)
    reply = client.get(f"/invoices/{invoice}", headers=sign_in(client, user))
    return {"url": f"/invoices/{invoice}", "user": f"user {user}", "status": reply.status_code, "body": reply.text}


def save(seen: dict, shot_file: str) -> None:
    Path("shots").mkdir(exist_ok=True)
    Path("shots", shot_file).write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8", newline="\n")


def report(title: str, app, shot_file: str) -> None:
    result = run(app)
    seen = shot(app, user=2, invoice=1)
    save(seen, shot_file)
    print(title)
    print(RULE)
    print("Every user opens their own invoice")
    print(f"  should work: {USERS:>3}    worked: {result['own']:>3}")
    print("Every user opens the next user's invoice")
    print(f"  should work: {0:>3}    worked: {result['others']:>3}")
    print(f"User 2 opens /invoices/1: status {seen['status']}")
    print()


def main() -> None:
    print("Don't Kill My Vibe #1: anyone can read anyone's invoices")
    print(f"{USERS} users. User n owns invoice n.")
    print()
    save(shot(before.app, user=2, invoice=2), SHOTS[0])
    report("BEFORE: the app as it was built", before.app, SHOTS[1])
    report("AFTER: one ownership check added", after.app, SHOTS[2])


if __name__ == "__main__":
    main()
