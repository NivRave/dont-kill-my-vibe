"""A shop with one product. An order costs what the shop's own list says, whatever price the page sends."""
import secrets
import sqlite3

from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

PRICE = 4000   # the headphones, in cents

app = FastAPI()
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price INTEGER)")
db.execute("CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, product_id INTEGER, quantity INTEGER, total INTEGER)")
db.execute("INSERT INTO products VALUES (1, 'Headphones', ?)", (PRICE,))
tokens = {}   # token -> the id of the user who logged in


class Order(BaseModel):
    """What the order page sends."""
    product_id: int
    quantity: int
    price: int   # in cents


def reset() -> None:
    """Back to a shop with no orders."""
    db.execute("DELETE FROM orders")


def takings() -> int:
    """What all the orders add up to, in cents."""
    return db.execute("SELECT COALESCE(SUM(total), 0) FROM orders").fetchone()[0]


def signed_in_user(authorization: str):
    return tokens.get(authorization.removeprefix("Bearer "))


def find_product(product_id: int):
    return db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()


def save_order(user_id: int, product, order: Order, total: int) -> dict:
    db.execute("INSERT INTO orders (user_id, product_id, quantity, total) VALUES (?, ?, ?, ?)",
               (user_id, product["id"], order.quantity, total))
    return {"item": f"{order.quantity} x {product['name']}", "total": total}


def error_page(status: int, title: str) -> HTMLResponse:
    return HTMLResponse(f"<h1>{title}</h1>", status_code=status)


def order_page(saved: dict) -> HTMLResponse:
    return HTMLResponse(f"<h1>Order confirmed</h1>"
                        f"<dl><dt>Item</dt><dd>{saved['item']}</dd>"
                        f"<dt>Total</dt><dd>${saved['total'] / 100:.2f}</dd></dl>")


@app.post("/login")
def login(user_id: int):
    token = secrets.token_hex(16)
    tokens[token] = user_id
    return {"token": token}


@app.post("/orders")
def create_order(order: Order,
                 authorization: str = Header("")):
    user_id = signed_in_user(authorization)
    if user_id is None:
        return error_page(401, "Log in first")
    product = find_product(order.product_id)
    if product is None:
        return error_page(404, "Not found")
    order.price = product["price"]
    total = order.price * order.quantity
    saved = save_order(user_id, product, order, total)
    return order_page(saved)
