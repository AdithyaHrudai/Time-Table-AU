"""Render uses its existing MongoDB database. Local previews default to SQLite."""
import os

if os.getenv("RENDER") or os.getenv("TG_USE_MONGO") == "1":
    from mongo_store import db, initialize, ping, counts, replace_sections, save_timetable
    from mongo_store import purge_expired
    from mongo_store import identity, account, register_account, revoke, save_login
else:
    from sqlite_store import db, initialize, ping, counts, replace_sections, save_timetable
    from sqlite_store import identity, account, register_account, revoke, save_login


    async def purge_expired():
        await revoke("")
