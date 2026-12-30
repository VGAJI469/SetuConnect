# SetuConnect

Local prototype of a consent-based business application journey. All records are fictional. This illustrative workflow is not an official government process.

## Run

Copy `.env.example` to `.env`, then run `docker compose up --build`. Open http://localhost:3000. The API documentation is at http://localhost:8000/docs.

If the local fallback is already running, set `WEB_PORT=3001` and `API_PORT=8001` in `.env` and open http://localhost:3001 instead.

The two design slides are in [docs/phase-1.md](docs/phase-1.md).

## Local fallback

For a local SQLite demo, install the backend requirements in a Python virtual environment and run `uvicorn app.main:app --host 127.0.0.1 --port 8000` from `backend`. In a second terminal, run `npm install` from `frontend`, set `API_URL` to `http://127.0.0.1:8000`, then run `npm run dev`. Open http://localhost:3000.

Shop registration and food licensing run independently. Trade licensing starts after shop registration is approved. Mock departments return deterministic decisions. Set `MOCK_OFFLINE_DEPARTMENTS` to a comma-separated list of department names to simulate an outage. Pending work is retried periodically.

Each mock department generates a fictional INR invoice on approval. No payments are collected.

## Tests

Run `docker compose run --rm api pytest -q`.

## Scope

This demo has no real identity, payment processing, external departments, or AI mapping. It is not a production deployment. Do not enter real personal information.
