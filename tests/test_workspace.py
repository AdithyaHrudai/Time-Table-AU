import os
import sys
import unittest
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
# Never pick up production credentials from the environment or .env in tests.
os.environ.pop("RENDER", None)
os.environ["TG_USE_MONGO"] = "0"
os.environ["TIMETABLE_DB"] = ":memory:"
from server import app


class WorkspaceTest(unittest.IsolatedAsyncioTestCase):
    async def test_guest_logout_and_validation(self):
        from storage import db
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://localhost/api/", headers={"X-TG": "1"}) as client:
            data = {"username": "temp", "password": "shortpass"}
            invalid = await client.post("auth/register", json=data)
            self.assertEqual(invalid.status_code, 422)
            self.assertNotIn(data["password"], invalid.text)
            await client.post("auth/guest")
            session = (await client.post("sessions", json={"name": "Temporary", "years": [1]})).json()
            await client.post("auth/logout")
            self.assertEqual((await client.get("sessions")).status_code, 401)
            self.assertIsNone(await db.sessions.find_one({"session_id": session["session_id"]}))

    async def test_guest_upgrade_isolation_and_export(self):
        def client():
            return httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="http://localhost/api/", headers={"X-TG": "1"})

        async with client() as a, client() as b:
            self.assertEqual((await a.get("sessions")).status_code, 401)
            self.assertEqual((await a.post("auth/guest", headers={"X-TG": ""})).status_code, 403)
            guest = await a.post("auth/guest")
            self.assertTrue(guest.json()["guest"])
            old = a.cookies["tg_session"]
            config = {"name": "Science & arts", "years": [1], "working_days": ["Monday", "Sunday"]}
            session = (await a.post("sessions", json=config)).json()
            base = "sessions/" + session["session_id"]
            year = {"year": 1, "sections_4yr": 1}
            await a.put(base + "/year-configs/1", json=year)
            section = (await a.get(base + "/sections")).json()[0]
            subject = (await a.post(base + "/subjects", json={"name": "Art & design", "code": "AD", "year": 1})).json()
            faculty = (await a.post(base + "/faculty", json={"name": "Roy", "designation": "assistant_professor",
                                                             "subject_ids": [subject["subject_id"]]})).json()
            choice = {"faculty_id": faculty["faculty_id"], "section_id": section["section_id"],
                      "subject_id": subject["subject_id"], "role": "theory"}
            saved = (await a.post(base + "/faculty-choices", json=choice)).json()
            await a.put(base + "/year-configs/1", json=year)
            self.assertEqual((await a.get(base + "/faculty-choices")).json(), [saved])
            await a.put(base + "/year-configs/1", json={**year, "strength_4yr": 42})
            self.assertEqual((await a.get(base + "/faculty-choices")).json(), [saved])
            result = await a.post(base + "/generate-timetable")
            self.assertEqual(result.status_code, 200, result.text)
            self.assertTrue(result.json()["entries_count"])
            for view in ["master", "all_sections"]:
                pdf = await a.get(base + "/export-pdf?view_type=" + view)
                self.assertTrue(pdf.content.startswith(b"%PDF"), pdf.content[:150])
            credentials = {"username": "Planner", "password": "testing-only-password"}
            self.assertEqual((await a.post("auth/register", json=credentials)).status_code, 200)
            self.assertNotEqual(a.cookies["tg_session"], old)
            self.assertEqual((await b.get(base, headers={"Cookie": "tg_session=" + old})).status_code, 401)
            await b.post("auth/guest")
            self.assertEqual((await b.post("auth/register", json=credentials)).status_code, 409)
            self.assertEqual((await b.get("sessions")).json(), [])
            self.assertEqual((await b.get(base + "/export-pdf")).status_code, 404)
            for suffix in ["/faculty/" + faculty["faculty_id"], "/subjects/" + subject["subject_id"],
                           "/faculty-choices/" + saved["choice_id"], ""]:
                self.assertEqual((await b.delete(base + suffix)).status_code, 404)
            await a.post("auth/logout")
            self.assertEqual((await a.get(base)).status_code, 401)
            wrong = {**credentials, "password": "incorrect-password"}
            self.assertEqual((await a.post("auth/login", json=wrong)).status_code, 401)
            self.assertEqual((await a.post("auth/login", json=credentials)).status_code, 200)
            self.assertEqual((await a.get(base)).json()["name"], config["name"])
            self.assertEqual((await a.get("sessions")).json()[0]["counts"]["sections"], 1)
