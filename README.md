# TimetableGenius

Plan department timetables, assign faculty, review unplaced classes and export PDFs. The React client and FastAPI service share one origin in production. Render uses the existing MongoDB database. SQLite is for local previews. See [Render deployment](DEPLOY.md).

## Local development on Windows

From this directory, run the following once with Python 3.11 and Node 20 installed.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
Set-Location frontend
corepack yarn install --frozen-lockfile
Set-Location ..
```

Run `./start-dev.ps1` and open http://localhost:3000. The API runs on localhost port 8000. The database defaults to backend/timetable.sqlite3 with this script. Keep that file and its WAL files private.

Run the integration test with `.venv/Scripts/python -m unittest tests.test_workspace`. It uses an in-memory database.

## Workspace behaviour

- A username and password create a private workspace. Usernames are case-insensitive. Passwords are hashed with Argon2id. There is no email recovery or Google sign-in.
- Guest access uses a browser cookie with a seven-day lifetime. Create an account from the guest menu to keep the same work. Leaving guest mode ends access. Expired guest data is removed by the scheduled database check on Render or on subsequent sign-in activity locally.
- The scheduler supports selectable weekdays, years 1–4, four-year and integrated six-year section labels, three 100-minute teaching blocks and a lunch break after the second block. Verify compatibility with each department before onboarding.
- Regenerate after editing subjects, preferences or faculty to refresh the saved result. A capacity check cannot guarantee placement.
