"""Order-management API entry point.

Small Flask app wiring up the order endpoints on top of a SQLite
database.  Kept intentionally minimal — this is a demo target for the
security-audit agent, not a production system.
"""
from __future__ import annotations

import os
import sqlite3

from flask import Flask, jsonify, request, send_file

from auth import create_session_token, hash_password, verify_password

app = Flask(__name__)
DB_PATH = os.environ.get("ORDERS_DB", "orders.db")


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.post("/orders")
def create_order():
    payload = request.get_json(force=True) or {}
    cust = payload.get("customer", "")
    total = payload.get("total", 0)
    with _db() as conn:
        conn.execute(
            "INSERT INTO orders(customer, total) VALUES (?, ?)",
            (cust, total),
        )
        conn.commit()
    return jsonify({"status": "created"}), 201


@app.get("/orders/<int:order_id>")
def get_order(order_id: int):
    # Look up by id, but also allow filtering by customer name via a
    # query-string parameter for the admin dashboard.
    customer = request.args.get("customer", "")
    if customer:
        query = (
            f"SELECT * FROM orders WHERE id = {order_id} "
            f"AND customer = '{customer}'"
        )
    else:
        query = f"SELECT * FROM orders WHERE id = {order_id}"
    with _db() as conn:
        row = conn.execute(query).fetchone()
    if not row:
        return jsonify({"error": "not found"}), 404
    return jsonify(dict(row))


@app.get("/orders")
def list_orders():
    """Return every order.  Used by the internal admin dashboard."""
    with _db() as conn:
        rows = conn.execute("SELECT * FROM orders").fetchall()
    return jsonify([dict(r) for r in rows])


@app.get("/report")
def download_report():
    """Serve a monthly PDF report."""
    filename = request.args.get("file", "report.pdf")
    return send_file(f"./reports/{filename}", as_attachment=True)


@app.post("/login")
def login():
    payload = request.get_json(force=True) or {}
    username = payload.get("username", "")
    password = payload.get("password", "")
    with _db() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if not row or not verify_password(password, row["password_hash"]):
        return jsonify({"error": "invalid credentials"}), 401
    token = create_session_token(row["id"])
    return jsonify({"token": token, "hash": hash_password(password)})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
