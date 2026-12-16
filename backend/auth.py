import asyncio
import hashlib
import os
import secrets
import sqlite3
import time
from collections import deque
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from starlette.concurrency import run_in_threadpool

from storage import sql

router = APIRouter(prefix="/auth")
cookie = "tg_session"
lifetime = 7 * 86400
hasher = PasswordHasher(memory_cost=19456, time_cost=2, parallelism=1)
dummy = hasher.hash(secrets.token_urlsafe())
slots = asyncio.Semaphore(2)
attempts = {}


class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9_.-]{3,32}$")
    password: SecretStr = Field(min_length=12, max_length=128)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def current(request):
    key = digest(request.cookies.get(cookie, ""))
    row = sql.execute("""SELECT owner, username FROM logins LEFT JOIN accounts USING(owner)
                         WHERE digest=? AND expires>?""", (key, time.time())).fetchone()
    if row:
        return {"name": row["username"] or "Guest", "guest": row["username"] is None,
                "user_id": row["owner"]}


async def get_current_user(request: Request):
    user = current(request)
    if not user:
        raise HTTPException(401, "Please sign in again")
    return user


def throttle(request):
    now = time.monotonic()
    if len(attempts) > 5000:
        for key in list(attempts):
            if attempts[key][-1] < now - 60:
                del attempts[key]
    recent = attempts.setdefault(request.client.host, deque())
    while recent and recent[0] < now - 60:
        recent.popleft()
    if len(recent) >= 20:
        raise HTTPException(429, "Too many attempts. Try again in a minute.")
    recent.append(now)


def revoke(request):
    # Guest work has no recovery identity after expiry or explicit logout.
    # Remove all its linked records together, never an upgraded account.
    sql.execute("""
        DELETE FROM documents WHERE session_id IN (
            SELECT session_id FROM documents WHERE kind='sessions'
            AND user_id IN (
                SELECT owner FROM logins WHERE owner GLOB 'guest_*'
                AND (digest=? OR expires<=?)
                AND owner NOT IN (SELECT owner FROM accounts)
            )
        )
    """, (digest(request.cookies.get(cookie, "")), time.time()))
    sql.execute("DELETE FROM logins WHERE digest=? OR expires<=?",
                (digest(request.cookies.get(cookie, "")), time.time()))


def issue(request, response, owner, name=None):
    token = secrets.token_urlsafe(32)
    revoke(request)
    sql.execute("INSERT INTO logins VALUES (?,?,?)",
                (digest(token), owner, int(time.time()) + lifetime))
    response.set_cookie(cookie, token, max_age=lifetime, httponly=True, samesite="lax",
                        secure=bool(os.getenv("RENDER")) or request.url.scheme == "https")
    return {"user_id": owner, "name": name or "Guest", "guest": name is None}


@router.get("/me")
async def me(user=Depends(get_current_user)):
    return user


@router.post("/guest")
async def guest(request: Request, response: Response):
    user = current(request)
    if user:
        return user
    throttle(request)
    with sql:
        return issue(request, response, "guest_" + uuid4().hex)


@router.post("/register")
async def register(data: Credentials, request: Request, response: Response):
    throttle(request)
    name = data.username.lower()
    async with slots:
        password = await run_in_threadpool(hasher.hash, data.password.get_secret_value())
    user = current(request)
    owner = user["user_id"] if user and user["guest"] else uuid4().hex
    try:
        with sql:
            sql.execute("INSERT INTO accounts VALUES (?,?,?)", (name, owner, password))
            sql.execute("DELETE FROM logins WHERE owner=?", (owner,))
            return issue(request, response, owner, name)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Username already taken")


@router.post("/login")
async def login(data: Credentials, request: Request, response: Response):
    throttle(request)
    name = data.username.lower()
    row = sql.execute("SELECT * FROM accounts WHERE username=?", (name,)).fetchone()
    async with slots:
        try:
            await run_in_threadpool(hasher.verify, row["password"] if row else dummy,
                                    data.password.get_secret_value())
        except VerifyMismatchError:
            raise HTTPException(401, "Incorrect username or password")
    if not row:
        raise HTTPException(401, "Incorrect username or password")
    with sql:
        return issue(request, response, row["owner"], name)


@router.post("/logout")
async def logout(request: Request, response: Response):
    with sql:
        revoke(request)
    response.delete_cookie(cookie)
    return {"ok": True}
