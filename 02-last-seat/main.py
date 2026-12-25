"""Run the shop before and after the fix and print what happened.

    python main.py

10 buyers want the last seat. They buy one at a time, then all at the same
moment. "The same moment" is scripted: the 10 requests are started together
inside one program, so the result is the same on every run. The output is
saved in out.txt, and what user 1 saw in the browser is saved in shots/.
"""
import asyncio
import json
from pathlib import Path

import httpx

import after
import before

BUYERS = 10
SEATS = before.SEATS
SHOTS = ("own.json", "kill.json", "save.json")
RULE = "-" * 44


def browser(shop) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=shop.app), base_url="http://localhost:8000")


async def sign_in(client: httpx.AsyncClient, user: int) -> dict:
    token = (await client.post("/login", params={"user_id": user})).json()["token"]
    return {"Authorization": f"Bearer {token}"}


async def rush(shop, together: bool) -> list:
    async with browser(shop) as client:
        buyers = [await sign_in(client, user) for user in range(1, BUYERS + 1)]
        requests = [client.post("/events/1/buy", headers=headers) for headers in buyers]
        replies = await asyncio.gather(*requests) if together else [await request for request in requests]
    return [reply.status_code for reply in replies]


def sell(shop, together: bool) -> list:
    """The status every buyer got: 200 is a ticket, 409 is sold out."""
    shop.reset()
    return asyncio.run(rush(shop, together))


async def see(shop, user: int, method: str, url: str) -> dict:
    async with browser(shop) as client:
        reply = await client.request(method, url, headers=await sign_in(client, user))
    return {"url": url, "user": f"user {user}", "status": reply.status_code, "body": reply.text}


def shot(shop, user: int, method: str, url: str, shot_file: str) -> None:
    """Save what one user sees in the browser, with the shop as it is now."""
    seen = asyncio.run(see(shop, user, method, url))
    Path("shots").mkdir(exist_ok=True)
    Path("shots", shot_file).write_text(json.dumps(seen, indent=2) + "\n", encoding="utf-8", newline="\n")


def report(title: str, shop, shot_file: str) -> None:
    print(title)
    print(RULE)
    for how, together in (("one at a time", False), ("at the same moment", True)):
        tickets = sell(shop, together).count(200)
        print(f"{BUYERS} buyers, {how}")
        print(f"  should get a ticket: {SEATS:>2}    got a ticket: {tickets:>2}")
    print(f"Seats left after the rush: {shop.seats_left(1)}")
    print()
    shot(shop, 1, "GET", "/events/1", shot_file)


def main() -> None:
    print("Don't Kill My Vibe #2: one seat left, ten people bought it")
    print(f"1 event, {SEATS} seat left, {BUYERS} buyers.")
    print()
    before.reset()
    shot(before, 1, "POST", "/events/1/buy", SHOTS[0])
    report("BEFORE: the app as it was built", before, SHOTS[1])
    report("AFTER: looking and taking in one step", after, SHOTS[2])


if __name__ == "__main__":
    main()
