"""A ticket shop with one seat left. It takes the seat only if one is left, and only then charges the card."""
import asyncio
import secrets
import sqlite3

from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse

SEATS = 1     # how many are left when the buyers arrive
SEAT = 1      # the number on that last seat

app = FastAPI()
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE events (id INTEGER PRIMARY KEY, name TEXT, seats_left INTEGER)")
db.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, event_id INTEGER, user_id INTEGER)")
db.execute("INSERT INTO events VALUES (1, 'Friday show', ?)", (SEATS,))
tokens = {}   # token -> the id of the user who logged in


def reset() -> None:
    """Back to one seat left and no tickets sold."""
    db.execute("UPDATE events SET seats_left = ?", (SEATS,))
    db.execute("DELETE FROM tickets")


def signed_in_user(authorization: str):
    return tokens.get(authorization.removeprefix("Bearer "))


def find_event(event_id: int):
    return db.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()


def seats_left(event_id: int) -> int:
    event = find_event(event_id)
    return event["seats_left"] if event else 0


def tickets_sold(event_id: int) -> int:
    return db.execute("SELECT COUNT(*) FROM tickets WHERE event_id = ?", (event_id,)).fetchone()[0]


def take_seat(event_id: int):
    taken = db.execute("UPDATE events SET seats_left = seats_left - 1 WHERE id = ? AND seats_left > 0", (event_id,))
    return taken.rowcount == 1


async def charge(user_id: int) -> None:
    """Stands in for the call to a payment service. While one buyer waits here, the others carry on."""
    await asyncio.sleep(0)


def save_ticket(event_id: int, user_id: int) -> dict:
    db.execute("INSERT INTO tickets (event_id, user_id) VALUES (?, ?)", (event_id, user_id))
    return {"event": find_event(event_id)["name"], "seat": SEAT}


def error_page(status: int, title: str) -> HTMLResponse:
    return HTMLResponse(f"<h1>{title}</h1>", status_code=status)


def ticket_page(ticket: dict) -> HTMLResponse:
    return HTMLResponse(f"<h1>Your ticket</h1>"
                        f"<dl><dt>Event</dt><dd>{ticket['event']}</dd>"
                        f"<dt>Seat</dt><dd>{ticket['seat']}</dd></dl>")


@app.post("/login")
def login(user_id: int):
    token = secrets.token_hex(16)
    tokens[token] = user_id
    return {"token": token}


@app.get("/events/{event_id}")
def get_event(event_id: int):
    event = find_event(event_id)
    if event is None:
        return error_page(404, "Not found")
    return HTMLResponse(f"<h1>{event['name']}</h1>"
                        f"<dl><dt>Seats left</dt><dd>{event['seats_left']}</dd>"
                        f"<dt>Tickets sold</dt><dd>{tickets_sold(event_id)}</dd></dl>")


@app.post("/events/{event_id}/buy")
async def buy(event_id: int,
              authorization: str = Header("")):
    user_id = signed_in_user(authorization)
    if user_id is None:
        return error_page(401, "Log in first")
    if not take_seat(event_id):
        return error_page(409, "Sold out")
    await charge(user_id)
    return ticket_page(save_ticket(event_id, user_id))
