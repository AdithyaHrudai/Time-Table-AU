# Deploy on Render

Use one paid Docker web service, one instance and one persistent disk. No external database is required. The [Render disk guide](https://render.com/docs/disks) explains persistence, backups and deployment downtime.

## Existing service

1. Back up the old MongoDB database and export any required PDFs before cutover. The old shared workspace has no reliable account owner. This release starts with an empty SQLite database. It never imports or assigns historical records automatically.
2. Before pushing to an auto-deploy branch, configure the existing Render web service for a paid instance and attach a 1 GB persistent disk at `/var/data`. Set `TIMETABLE_DB=/var/data/timetable.sqlite3`. The server refuses to start on Render if the disk is absent. Retain the old database and configuration for rollback until the switch is verified.
3. Deploy the updated repository using the root Dockerfile. Keep the existing hostname and use `/api/health` as the health check. Do not set a React backend URL. The Docker build excludes local environment files.
4. Check the guest flow, upgrade to a test account, save a session, restart the service, sign in and verify the session and PDF. Check that a second account sees an empty dashboard.
5. After verification remove obsolete MongoDB and OAuth variables from the service. Retire the legacy Atlas keepalive workflow when the old database is no longer in use.

For a fresh deployment, connect the repository as a new Blueprint using [render.yaml](render.yaml). Review the plan and disk cost before applying it. Creating a second service does not update an existing URL.

## Operations

Keep one process and replica. The rate limiter is process-local and the database is on a single disk. Monitor disk use, request latency and memory during generation. Load-test with a representative department before opening registration widely.

Make regular independent database backups using SQLite's online backup API. Test restores to a separate database. Copying a live SQLite file alone can omit writes in the WAL. Restrict access to backups because they include faculty details and password hashes.

Rollback to the previous deployment only after reviewing the privacy implications of re-enabling the old shared workspace. Preserve both databases independently.
