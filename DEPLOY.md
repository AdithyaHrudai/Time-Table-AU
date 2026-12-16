# TimetableGenius on Render

The existing Docker web service tracks main and serves the React build and FastAPI at https://timetablegenius-bto0.onrender.com. Keep the Free instance and the existing MongoDB connection. Do not create a second Blueprint for this URL.

## Settings

- Set MONGO_URL and DB_NAME in the Render dashboard. Keep the values out of Git. Render supplies RENDER automatically. Local previews use SQLite unless TG_USE_MONGO=1.
- Keep /api/health as the health check. Startup checks MongoDB connectivity and creates indexes before the service becomes ready. The database user needs collection and index permissions.
- Keep the daily /api/keepalive GitHub workflow. It checks database connectivity and removes up to 50 expired login records and their associated guest work per run. Expiry is enforced on each authenticated request.
- The free service can sleep after 15 idle minutes. Allow about a minute for the first request after sleep.

## Release checks

Verify the deployed commit, homepage, static JavaScript and CSS, /dashboard refresh, /api/health and /api/keepalive. Test guest entry, session creation, logout and access isolation. The new private_ collections are independent of the old shared records. Never assign shared records to the first account to register. Historical data requires a separate review of ownership.

Back up MongoDB before maintenance. Roll back only to a release with access controls, because the legacy service exposes its shared workspace. Monitor cold starts, memory and generation time before larger pilots.
