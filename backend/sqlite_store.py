"""Single-process SQLite store. Keep scheduling documents in their existing JSON format."""
import json
import os
import time
import sqlite3
from types import SimpleNamespace

path = os.getenv("TIMETABLE_DB", "timetable.sqlite3")
sql = sqlite3.connect(path, check_same_thread=False)
sql.row_factory = sqlite3.Row
sql.executescript("""
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS accounts (
    username TEXT PRIMARY KEY, owner TEXT UNIQUE NOT NULL, password BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS logins (
    digest TEXT PRIMARY KEY, owner TEXT NOT NULL, expires INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS expiry ON logins(expires);
CREATE TABLE IF NOT EXISTS documents (
    kind TEXT NOT NULL, body TEXT NOT NULL,
    session_id TEXT GENERATED ALWAYS AS (json_extract(body,'$.session_id')),
    user_id TEXT GENERATED ALWAYS AS (json_extract(body,'$.user_id'))
);
CREATE INDEX IF NOT EXISTS by_session ON documents(kind,session_id);
CREATE INDEX IF NOT EXISTS by_owner ON documents(kind,user_id);
CREATE UNIQUE INDEX IF NOT EXISTS session_key ON documents(session_id) WHERE kind='sessions';
""")


class Collection:
    def __init__(self, kind):
        self.kind = kind

    def select(self, query):
        clauses, args = ["kind=?"], [self.kind]
        for key, value in query.items():
            assert key.isidentifier()
            field = key if key in ("session_id", "user_id") else f"json_extract(body,'$.{key}')"
            if isinstance(value, dict):
                op, items = next(iter(value.items()))
                operator = {"$in": "IN", "$nin": "NOT IN", "$ne": "IS NOT"}[op]
                if op == "$ne":
                    clauses.append(f"{field} IS NOT ?")
                    args.append(items)
                else:
                    clauses.append(f"{field} {operator} (SELECT value FROM json_each(?))")
                    args.append(json.dumps(items))
            else:
                clauses.append(f"{field} IS ?")
                args.append(value)
        return " AND ".join(clauses), args

    def find(self, query, projection=None):
        where, args = self.select(query)

        async def to_list(limit):
            rows = sql.execute(f"SELECT body FROM documents WHERE {where} LIMIT ?", [*args, -1 if limit is None else limit])
            return [json.loads(row[0]) for row in rows]

        return SimpleNamespace(to_list=to_list)

    async def find_one(self, query, projection=None):
        rows = await self.find(query).to_list(1)
        return rows[0] if rows else None

    async def count_documents(self, query):
        where, args = self.select(query)
        return sql.execute(f"SELECT count(*) FROM documents WHERE {where}", args).fetchone()[0]

    async def insert_many(self, docs):
        with sql:
            sql.executemany("INSERT INTO documents(kind,body) VALUES (?,?)",
                            [(self.kind, json.dumps(doc)) for doc in docs])

    async def insert_one(self, doc):
        await self.insert_many([doc])

    async def update_one(self, query, update):
        where, args = self.select(query)
        with sql:
            row = sql.execute(f"SELECT rowid,body FROM documents WHERE {where} LIMIT 1", args).fetchone()
            if row:
                body = json.loads(row["body"])
                body.update(update["$set"])
                sql.execute("UPDATE documents SET body=? WHERE rowid=?", (json.dumps(body), row["rowid"]))
        return SimpleNamespace(matched_count=int(bool(row)))

    async def delete_many(self, query, limit=-1):
        where, args = self.select(query)
        with sql:
            result = sql.execute(f"DELETE FROM documents WHERE rowid IN (SELECT rowid FROM documents WHERE {where} LIMIT ?)", [*args, -1 if limit is None else limit])
        return SimpleNamespace(deleted_count=result.rowcount)

    async def delete_one(self, query):
        return await self.delete_many(query, 1)


db = SimpleNamespace(**{name: Collection(name) for name in (
    "sessions", "year_configs", "sections", "faculty", "subjects", "faculty_choices", "timetables"
)})


async def initialize():
    await ping()


async def ping():
    sql.execute("SELECT 1")


async def counts(sessions):
    for session in sessions:
        rows = sql.execute("""SELECT kind, count(*) FROM documents
                              WHERE session_id=? GROUP BY kind""", (session["session_id"],))
        session["counts"] = dict(rows)


async def replace_sections(session_id, year, new_sections, previous):
    with sql:
        sql.execute("""DELETE FROM documents WHERE kind='sections'
                       AND session_id=? AND json_extract(body,'$.year')=?""", (session_id, year))
        sql.executemany("""DELETE FROM documents WHERE kind='faculty_choices'
                            AND session_id=? AND json_extract(body,'$.section_id')=?""",
                        [(session_id, s["section_id"]) for s in previous.values()])
        sql.executemany("INSERT INTO documents(kind,body) VALUES ('sections',?)",
                        [(s.model_dump_json(),) for s in new_sections])


async def save_timetable(session_id, doc):
    with sql:
        sql.execute("DELETE FROM documents WHERE kind='timetables' AND session_id=?", (session_id,))
        sql.execute("INSERT INTO documents(kind,body) VALUES ('timetables',?)", (json.dumps(doc),))


async def identity(key):
    row = sql.execute("""SELECT owner, username FROM logins LEFT JOIN accounts USING(owner)
                         WHERE digest=? AND expires>?""", (key, time.time())).fetchone()
    if row:
        return {"name": row["username"] or "Guest", "guest": row["username"] is None,
                "user_id": row["owner"]}


async def account(name):
    return sql.execute("SELECT * FROM accounts WHERE username=?", (name,)).fetchone()


async def register_account(name, owner, password):
    try:
        with sql:
            sql.execute("INSERT INTO accounts VALUES (?,?,?)", (name, owner, password))
            sql.execute("DELETE FROM logins WHERE owner=?", (owner,))
        return True
    except sqlite3.IntegrityError:
        return False


async def save_login(key, owner, name, expires):
    with sql:
        sql.execute("INSERT INTO logins VALUES (?,?,?)", (key, owner, expires))


async def revoke(key):
    # Guest work has no recovery identity after expiry or explicit logout.
    # Remove all its linked records together, never an upgraded account.
    with sql:
        sql.execute("""
        DELETE FROM documents WHERE session_id IN (
            SELECT session_id FROM documents WHERE kind='sessions'
            AND user_id IN (
                SELECT owner FROM logins WHERE owner GLOB 'guest_*'
                AND (digest=? OR expires<=?)
                AND owner NOT IN (SELECT owner FROM accounts)
            )
        )
    """, (key, time.time()))
        sql.execute("DELETE FROM logins WHERE digest=? OR expires<=?",
                (key, time.time()))
