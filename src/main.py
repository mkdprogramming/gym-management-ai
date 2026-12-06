"""gym-management-ai — FastAPI + SQLite gym management API.

``DB_PATH`` is read from the environment on every request (default
``app.db``), never at import time, so tests can point it at a temp
file. Tables are created on demand and seeded when empty.
"""

import os
import sqlite3
from datetime import date, timedelta
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .ai import recommend_workout

app = FastAPI(title="gym-management-ai", version="0.1.0")

Goal = Literal["weight_loss", "muscle_gain", "fitness"]
Level = Literal["beginner", "intermediate", "advanced"]
Plan = Literal["monthly", "quarterly", "yearly"]
AMOUNTS = {"monthly": 1500, "quarterly": 4000, "yearly": 12000}  # BDT
PLAN_DAYS = {"monthly": 30, "quarterly": 90, "yearly": 365}
# (name, age, goal, level, plan, fee due in days from today)
SEED = [("Arif Hossain", 28, "muscle_gain", "intermediate", "monthly", 3),
        ("Nusrat Jahan", 24, "weight_loss", "beginner", "quarterly", -5),
        ("Tanvir Ahmed", 32, "fitness", "advanced", "yearly", 30)]


def _connect():
    conn = sqlite3.connect(os.environ.get("DB_PATH", "app.db"))
    conn.row_factory = sqlite3.Row
    return conn


def _ensure(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS members (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, age INTEGER NOT NULL,
        goal TEXT NOT NULL, level TEXT NOT NULL, plan TEXT NOT NULL,
        attendance INTEGER NOT NULL DEFAULT 0, fee_due_date TEXT NOT NULL,
        fee_paid INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL)""")
    if conn.execute("SELECT COUNT(*) FROM members").fetchone()[0] == 0:
        today = date.today()
        for name, age, goal, level, plan, due_in in SEED:
            conn.execute("INSERT INTO members (name, age, goal, level, plan,"
                         " fee_due_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (name, age, goal, level, plan,
                          (today + timedelta(days=due_in)).isoformat(), today.isoformat()))
    conn.commit()


def _member(row):
    d = dict(row)
    d["fee_paid"] = bool(d["fee_paid"])
    return d


def _fee(row):
    status = "paid" if row["fee_paid"] else (
        "overdue" if date.fromisoformat(row["fee_due_date"]) < date.today() else "due_soon")
    return {"member_id": row["id"], "name": row["name"], "plan": row["plan"],
            "amount_bdt": AMOUNTS[row["plan"]], "fee_due_date": row["fee_due_date"],
            "status": status}


def _get(conn, member_id):
    row = conn.execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Member not found")
    return row


class MemberCreate(BaseModel):
    name: str = Field(min_length=1)
    age: int = Field(ge=10, le=100)
    goal: Goal
    level: Level
    plan: Plan


class CheckinRequest(BaseModel):
    member_id: int


@app.get("/")
def root():
    return {"name": "gym-management-ai",
            "description": "Gym member, attendance, fee and workout-plan API",
            "docs": "/docs", "health": "/health"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/members")
def list_members():
    with _connect() as conn:
        _ensure(conn)
        return [_member(r) for r in conn.execute("SELECT * FROM members ORDER BY id")]


@app.post("/members", status_code=201)
def create_member(p: MemberCreate):
    today = date.today()
    due = today + timedelta(days=PLAN_DAYS[p.plan])
    with _connect() as conn:
        _ensure(conn)
        cur = conn.execute("INSERT INTO members (name, age, goal, level, plan,"
                           " fee_due_date, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (p.name, p.age, p.goal, p.level, p.plan,
                            due.isoformat(), today.isoformat()))
        conn.commit()
        return _member(_get(conn, cur.lastrowid))


@app.get("/members/{member_id}")
def get_member(member_id: int):
    with _connect() as conn:
        _ensure(conn)
        return _member(_get(conn, member_id))


@app.post("/checkin")
def checkin(p: CheckinRequest):
    with _connect() as conn:
        _ensure(conn)
        _get(conn, p.member_id)
        conn.execute("UPDATE members SET attendance = attendance + 1 WHERE id = ?",
                     (p.member_id,))
        conn.commit()
        return _member(_get(conn, p.member_id))


@app.get("/workout-plan")
def workout_plan(goal: Goal = Query(...), level: Level = Query("beginner"),
                 days_per_week: int = Query(3, ge=1, le=7)):
    return recommend_workout(goal, level, days_per_week)


@app.get("/fees")
def list_fees():
    with _connect() as conn:
        _ensure(conn)
        return [_fee(r) for r in conn.execute("SELECT * FROM members ORDER BY id")]


@app.post("/fees/{member_id}/pay")
def pay_fee(member_id: int):
    with _connect() as conn:
        _ensure(conn)
        _get(conn, member_id)
        conn.execute("UPDATE members SET fee_paid = 1 WHERE id = ?", (member_id,))
        conn.commit()
        return _fee(_get(conn, member_id))

@app.get("/ui")
def ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "..", "static", "index.html"))


@app.get("/_debug")
def _debug():
    import os, sqlite3
    out = {"db_path": os.environ.get("DB_PATH"), "database_url": os.environ.get("DATABASE_URL"), "vercel": os.environ.get("VERCEL"), "cwd": os.getcwd()}
    for label, path in [("tmp_file", "/tmp/_wtest.txt"), ("cwd_file", "_wtest.txt")]:
        try:
            with open(path, "w") as f:
                f.write("x")
            out[label] = "writable"
        except Exception as e:
            out[label] = repr(e)
    try:
        conn = sqlite3.connect("/tmp/app.db")
        conn.execute("CREATE TABLE IF NOT EXISTS _t (id INTEGER PRIMARY KEY, v TEXT)")
        conn.execute("INSERT OR IGNORE INTO _t (id, v) VALUES (1, 'hi')")
        conn.commit()
        n = conn.execute("SELECT COUNT(*) FROM _t").fetchone()[0]
        conn.close()
        out["sqlite_tmp"] = f"ok count={n}"
    except Exception as e:
        out["sqlite_tmp"] = repr(e)
    return out
