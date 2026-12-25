"""An order history with search. The typed text is handed to the database next to the question, never inside it."""
import secrets
import sqlite3

from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse

CUSTOMERS = 100
SHOWN = 3        # orders listed on the page; the rest are only counted
ITEMS = ("Notebook", "Coffee mug", "Backpack", "Water bottle", "Phone case")

app = FastAPI()
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, owner_id INTEGER, item TEXT, email TEXT)")
db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?)",
               [(n, n, "Desk lamp" if n == 2 else ITEMS[n % len(ITEMS)], f"user{n}@example.com")
                for n in range(1, CUSTOMERS + 1)])
tokens = {}   # token -> the id of the user who logged in


def signed_in_user(authorization: str):
    return tokens.get(authorization.removeprefix("Bearer "))


def search_orders(user_id: int, search: str) -> list:
    question = (
        "SELECT * FROM orders"
        " WHERE owner_id = ?"
        " AND item LIKE ?")
    text = f"%{search}%"
    return db.execute(question, (user_id, text)).fetchall()


def error_page(status: int, title: str) -> HTMLResponse:
    return HTMLResponse(f"<h1>{title}</h1>", status_code=status)


def orders_page(orders: list) -> HTMLResponse:
    rows = "".join(f"<dt>user {order['owner_id']}</dt><dd>{order['item']}, {order['email']}</dd>" for order in orders[:SHOWN])
    more = f"<p>and {len(orders) - SHOWN} more</p>" if len(orders) > SHOWN else ""
    return HTMLResponse(f"<h1>Your orders</h1>"
                        f"<dl><dt>Found</dt><dd>{len(orders)} order{'' if len(orders) == 1 else 's'}</dd>{rows}</dl>{more}")


@app.post("/login")
def login(user_id: int):
    token = secrets.token_hex(16)
    tokens[token] = user_id
    return {"token": token}


@app.get("/orders")
def get_orders(search: str = "",
               authorization: str = Header("")):
    user_id = signed_in_user(authorization)
    if user_id is None:
        return error_page(401, "Log in first")
    return orders_page(search_orders(user_id, search))
