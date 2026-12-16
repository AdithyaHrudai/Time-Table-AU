"""Private scheduling collections, isolated from the legacy shared workspace."""
import asyncio
import os
import time
from types import SimpleNamespace

from pymongo import AsyncMongoClient, ReplaceOne
from pymongo.errors import DuplicateKeyError

client = AsyncMongoClient(os.environ["MONGO_URL"], serverSelectionTimeoutMS=12000)
database = client[os.environ["DB_NAME"]]
kinds = ("sessions", "year_configs", "sections", "subjects", "faculty", "faculty_choices", "timetables")
db = SimpleNamespace(**{name: database["private_" + name] for name in kinds})
accounts = database.private_accounts
logins = database.private_logins


async def ping():
    await database.command("ping")


async def initialize():
    await ping()
    await asyncio.gather(
        accounts.create_index("owner", unique=True),
        logins.create_index("expires"),
        db.sessions.create_index("user_id"),
        *(getattr(db, kind).create_index("session_id", unique=kind in ("sessions", "timetables"))
          for kind in kinds),
    )


async def counts(sessions):
    if not sessions:
        return
    by_id = {s["session_id"]: s for s in sessions}
    for session in sessions:
        session["counts"] = {}

    async def summarize(kind):
        cursor = await getattr(db, kind).aggregate([
            {"$match": {"session_id": {"$in": list(by_id)}}},
            {"$group": {"_id": "$session_id", "count": {"$sum": 1}}},
        ])
        async for row in cursor:
            by_id[row["_id"]]["counts"][kind] = row["count"]

    await asyncio.gather(*(summarize(kind) for kind in ("sections", "subjects", "faculty", "timetables")))


async def replace_sections(session_id, year, new_sections, previous):
    operations = [ReplaceOne({"session_id": session_id, "section_id": s.section_id},
                             s.model_dump(), upsert=True) for s in new_sections]
    if operations:
        await db.sections.bulk_write(operations)
    if previous:
        removed = {"session_id": session_id, "section_id": {"$in": [s["section_id"] for s in previous.values()]}}
        await db.faculty_choices.delete_many(removed)
        await db.sections.delete_many({**removed, "year": year})


async def save_timetable(session_id, doc):
    await db.timetables.replace_one({"session_id": session_id}, doc, upsert=True)


async def identity(key):
    row = await logins.find_one({"_id": key, "expires": {"$gt": time.time()}})
    if row:
        return {"name": row["name"] or "Guest", "guest": row["name"] is None, "user_id": row["owner"]}


async def account(name):
    return await accounts.find_one({"_id": name})


async def register_account(name, owner, password):
    try:
        await accounts.insert_one({"_id": name, "owner": owner, "password": password})
    except DuplicateKeyError:
        return False
    await logins.delete_many({"owner": owner, "name": None})
    return True


async def save_login(key, owner, name, expires):
    await logins.insert_one({"_id": key, "owner": owner, "name": name, "expires": expires})


async def revoke(key):
    row = await logins.find_one_and_delete({"_id": key})
    if row and row["name"] is None:
        await clear_guest(row["owner"])


async def clear_guest(owner):
    if await accounts.find_one({"owner": owner}, {"_id": 1}):
        return
    ids = await db.sessions.distinct("session_id", {"user_id": owner})
    if ids:
        await asyncio.gather(*(getattr(db, kind).delete_many({"session_id": {"$in": ids}})
                               for kind in kinds if kind != "sessions"))
        await db.sessions.delete_many({"user_id": owner})


async def purge_expired():
    async for row in logins.find({"expires": {"$lte": time.time()}}).limit(50):
        if row["name"] is None:
            await clear_guest(row["owner"])
        await logins.delete_one({"_id": row["_id"]})
