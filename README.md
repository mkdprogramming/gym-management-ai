# gym-management-ai

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

A small, real gym management API built with **FastAPI + SQLite**: manage
members, record check-ins, track membership fees in BDT, and generate
workout plans with a transparent local rule-based heuristic — no AI API
key required.

## What

A gym in Dhaka needs to know who its members are, how often they show
up, who owes fees, and what each member should train. This API answers
all four questions with a handful of JSON endpoints, a SQLite database
created on demand, and three seeded demo members so the fee reminders
are visible immediately.

## Features

- **Members** — create and look up members with goal (`weight_loss` /
  `muscle_gain` / `fitness`), level (`beginner` / `intermediate` /
  `advanced`) and plan (`monthly` / `quarterly` / `yearly`).
- **Check-ins** — `POST /checkin` increments a member's attendance count.
- **Workout plans** — `GET /workout-plan` returns exercises with sets,
  reps and rest, a weekly split, and estimated calories, from the local
  heuristic in `src/ai.py` (goal selects the exercise pool, level scales
  volume, days-per-week selects the split).
- **Fees** — `GET /fees` lists every member's amount by plan (monthly
  ৳1,500 / quarterly ৳4,000 / yearly ৳12,000), due date and status
  (`paid` / `due_soon` / `overdue`); `POST /fees/{id}/pay` marks a fee paid.
- **Seed data** — on first use the database is seeded with three members,
  one due within 7 days and one already overdue, so `/fees` shows
  reminders out of the box.
- **Config** — database path via `DB_PATH` env var (default `app.db`),
  read per request; optional `OPENAI_API_KEY` hook documented only in
  `.env.example` for a future enhancement.

## Architecture

```text
Client (curl / browser / tests)
        │  HTTP / JSON
        ▼
FastAPI app (src/main.py) ──► SQLite (stdlib sqlite3, DB_PATH per request)
        │                          tables created on demand, seeded if empty
        ▼
Workout heuristic (src/ai.py) ──► rule-based recommend_workout()
        (no external service, no API key)
```

## Tech Stack

| Layer | Technology |
| --- | --- |
| Language | Python 3.12 |
| API framework | FastAPI |
| Server | Uvicorn |
| Database | SQLite (stdlib `sqlite3`) |
| Validation | Pydantic (via FastAPI) |
| Tests | pytest + FastAPI TestClient |
| Containers | Docker, Docker Compose |
| CI | GitHub Actions |

## Quickstart

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

Then open <http://127.0.0.1:8000/docs> for the interactive API docs, or:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/members
curl "http://127.0.0.1:8000/workout-plan?goal=muscle_gain&level=beginner&days_per_week=3"
```

Run the tests:

```bash
pytest -q
```

## Docker

```bash
docker build -t gym-management-ai .
docker run -p 8000:8000 gym-management-ai
# or
docker compose up --build
```

## API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/` | Service info |
| `GET` | `/health` | Health check — `{"status": "ok"}` |
| `GET` | `/members` | List all members |
| `POST` | `/members` | Create a member (201) |
| `GET` | `/members/{id}` | Get one member |
| `POST` | `/checkin` | Check in a member (`{"member_id": 1}`), increments attendance |
| `GET` | `/workout-plan?goal=…&level=…&days_per_week=…` | Workout plan with exercises, sets/reps/rest, split, calories |
| `GET` | `/fees` | Fee list with amount, due date and status |
| `POST` | `/fees/{member_id}/pay` | Mark a member's fee paid |

Example — create a member:

```bash
curl -X POST http://127.0.0.1:8000/members \
  -H 'Content-Type: application/json' \
  -d '{"name": "Arif Hossain", "age": 28, "goal": "muscle_gain",
       "level": "intermediate", "plan": "monthly"}'
```

## Project Structure

```text
gym-management-ai/
├── src/
│   ├── __init__.py
│   ├── main.py          # FastAPI app, SQLite storage, all endpoints
│   └── ai.py            # Local rule-based workout heuristic
├── tests/
│   └── test_app.py      # pytest + TestClient (9 tests)
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── LICENSE
├── README.md
└── requirements.txt
```

## Roadmap

- [ ] Member authentication and staff roles
- [ ] Payment history and receipts (bKash / bank transfer records)
- [ ] Trainer assignment and class scheduling
- [ ] Progress tracking (weight, measurements, PRs)
- [ ] Optional external AI coach behind `OPENAI_API_KEY`
- [ ] Frontend dashboard

## License

MIT — see [LICENSE](LICENSE).

---

Built by Md Muktadir Rahman — AI Software Engineer | DevOps

## Demo UI

A static demo page is included at `static/index.html`, served by the app at **GET `/ui`**
(e.g. `http://localhost:8000/ui`). It calls only the endpoints already defined in `src/main.py`
and needs no build step or CDN. Full API docs remain at `/docs`.
