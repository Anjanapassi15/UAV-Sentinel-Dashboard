# Nexus API (add-on; pro_dashboard.py is unchanged)

Run locally (SQLite):

    pip install -r requirements-api.txt
    uvicorn nexus_api.main:app --reload

Open http://127.0.0.1:8000/docs, register, click Authorize, then upload a log.

Tests: `python -m pytest -q`

PostgreSQL with Docker: create `.env` with `DB_PASSWORD=...` (letters and digits)
and `JWT_SECRET=...` (long random text), then `docker compose up --build`.
Never commit `.env`.

Scores can differ from the dashboard: the API uses only data found in the log,
and takes roll command/response from the ATT message.
