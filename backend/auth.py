import asyncio
import hashlib
import os
import secrets
import time
from collections import deque
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, SecretStr
from starlette.concurrency import run_in_threadpool

import storage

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


def session_key(request):
    return digest(request.cookies.get(cookie, ""))


async def current(request):
    return await storage.identity(session_key(request))


async def get_current_user(request: Request):
    user = await current(request)
    if not user:
        raise HTTPException(401, "Please sign in again")
    return user


def throttle(request, username=None):
    now = time.monotonic()
    if len(attempts) > 5000:
        for key in list(attempts):
            if attempts[key][-1] < now - 60:
                del attempts[key]
    # A university network or a reverse proxy can share a single source IP.
    # Keep guesses for a single account separate from overall traffic.
    key = (request.client.host, request.url.path, username)
    recent = attempts.setdefault(key, deque())
    while recent and recent[0] < now - 60:
        recent.popleft()
    if len(recent) >= (10 if username else 120):
        raise HTTPException(429, "Too many attempts. Try again in a minute.")
    recent.append(now)


async def issue(request, response, owner, name=None):
    token = secrets.token_urlsafe(32)
    await storage.revoke(session_key(request))
    await storage.save_login(digest(token), owner, name, int(time.time()) + lifetime)
    response.set_cookie(cookie, token, max_age=lifetime, httponly=True, samesite="lax",
                        secure=bool(os.getenv("RENDER")) or request.url.scheme == "https")
    return {"user_id": owner, "name": name or "Guest", "guest": name is None}


@router.get("/me")
async def me(user=Depends(get_current_user)):
    return user


@router.post("/guest")
async def guest(request: Request, response: Response):
    user = await current(request)
    if user:
        return user
    throttle(request)
    return await issue(request, response, "guest_" + uuid4().hex)


@router.post("/register")
async def register(data: Credentials, request: Request, response: Response):
    throttle(request)
    name = data.username.lower()
    async with slots:
        password = await run_in_threadpool(hasher.hash, data.password.get_secret_value())
    user = await current(request)
    owner = user["user_id"] if user and user["guest"] else uuid4().hex
    if not await storage.register_account(name, owner, password):
        raise HTTPException(409, "Username already taken")
    return await issue(request, response, owner, name)


@router.post("/login")
async def login(data: Credentials, request: Request, response: Response):
    throttle(request)
    name = data.username.lower()
    throttle(request, name)
    row = await storage.account(name)
    async with slots:
        try:
            await run_in_threadpool(hasher.verify, row["password"] if row else dummy,
                                    data.password.get_secret_value())
        except VerifyMismatchError:
            raise HTTPException(401, "Incorrect username or password")
    if not row:
        raise HTTPException(401, "Incorrect username or password")
    return await issue(request, response, row["owner"], name)


@router.post("/logout")
async def logout(request: Request, response: Response):
    await storage.revoke(session_key(request))
    response.delete_cookie(cookie)
    return {"ok": True}
