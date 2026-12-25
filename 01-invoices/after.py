"""An invoicing app with login. A signed-in user can open only their own invoices."""
import secrets
import sqlite3

from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse

USERS = 100

app = FastAPI()
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE invoices (id INTEGER PRIMARY KEY, owner_id INTEGER, amount INTEGER)")
db.executemany("INSERT INTO invoices VALUES (?, ?, ?)", [(n, n, 1000 + n * 250) for n in range(1, USERS + 1)])
tokens = {}   # token -> the id of the user who logged in


def signed_in_user(authorization: str):
    return tokens.get(authorization.removeprefix("Bearer "))


def find_invoice(invoice_id: int):
    return db.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()


def error_page(status: int, title: str) -> HTMLResponse:
    return HTMLResponse(f"<h1>{title}</h1>", status_code=status)


def invoice_page(invoice) -> HTMLResponse:
    return HTMLResponse(f"<h1>Invoice #{invoice['id']}</h1>"
                        f"<dl><dt>Billed to</dt><dd>user {invoice['owner_id']}</dd>"
                        f"<dt>Amount</dt><dd>${invoice['amount']:,}.00</dd></dl>")


@app.post("/login")
def login(user_id: int):
    token = secrets.token_hex(16)
    tokens[token] = user_id
    return {"token": token}


@app.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int,
                authorization: str = Header("")):
    user_id = signed_in_user(authorization)
    if user_id is None:
        return error_page(401, "Log in first")
    invoice = find_invoice(invoice_id)
    if invoice is None:
        return error_page(404, "Not found")
    if invoice["owner_id"] != user_id:
        return error_page(404, "Not found")
    return invoice_page(invoice)
