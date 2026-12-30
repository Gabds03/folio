import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.staticfiles import StaticFiles
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

hasher = PasswordHasher()


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


@asynccontextmanager
async def startup(app):
    with connect() as db:
        db.execute(Path("schema.sql").read_text())
        for role in ("clerk", "manager"):
            db.execute("INSERT INTO staff VALUES (%s,%s,%s) ON CONFLICT DO NOTHING",
                       (role, hasher.hash(role + "-demo"), role))
    yield


app = FastAPI(lifespan=startup)


class Login(BaseModel):
    name: str
    password: str = Field(max_length=100)


class Order(BaseModel):
    sku: str
    qty: int = Field(strict=True, ge=1, le=999)


@app.post("/api/login")
def login(data: Login, response: Response):
    with connect() as db:
        row = db.execute("SELECT * FROM staff WHERE name=%s", (data.name,)).fetchone()
        try:
            if not row or not hasher.verify(row["password_hash"], data.password):
                raise VerifyMismatchError()
        except VerifyMismatchError:
            raise HTTPException(401, "Check your name and password")
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sessions WHERE expires<=now()")
        db.execute("INSERT INTO sessions(token,employee) VALUES (%s,%s)", (token, data.name))
        response.set_cookie("sid", token, httponly=True, samesite="strict", max_age=3600)
        return row["role"]


@app.post("/api/logout")
def logout(response: Response, sid: str = Cookie("")):
    with connect() as db:
        db.execute("DELETE FROM sessions WHERE token=%s", (sid,))
    response.delete_cookie("sid")


def staff(sid: str = Cookie("")):
    with connect() as db:
        user = db.execute("""SELECT name, role FROM staff JOIN sessions ON employee=name
                             WHERE token=%s AND expires>now()""", (sid,)).fetchone()
    if not user:
        raise HTTPException(401, "Please sign in again")
    return user


@app.get("/api/me")
def me(user=Depends(staff)):
    return user["role"]


@app.get("/api/items")
def items(q: str = "", user=Depends(staff)):
    with connect() as db:
        return db.execute("""SELECT * FROM items
            WHERE strpos(lower(sku || ' ' || title),lower(%s))>0 ORDER BY title""",
                          (q.strip(),)).fetchall()


@app.post("/api/orders", status_code=201)
def place(order: Order, user=Depends(staff)):
    with connect() as db:
        item = db.execute("""UPDATE items SET stock=stock-%s WHERE sku=%s AND stock>=%s
                             RETURNING cents""", (order.qty, order.sku, order.qty)).fetchone()
        if not item:
            raise HTTPException(409, "Stock unavailable. Check the current count.")
        return db.execute("""INSERT INTO orders(employee,sku,qty,cents) VALUES (%s,%s,%s,%s)
                             RETURNING id""",
                          (user["name"], order.sku, order.qty, item["cents"])).fetchone()


@app.get("/api/report")
def report(user=Depends(staff)):
    if user["role"] != "manager":
        raise HTTPException(403, "Managers only")
    with connect() as db:
        return db.execute("""SELECT count(*) AS orders, coalesce(sum(qty),0) AS units,
            coalesce(sum(qty*cents),0) AS revenue FROM orders""").fetchone()


app.mount("/", StaticFiles(directory="dist", html=True))
