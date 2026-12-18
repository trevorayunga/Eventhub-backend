# Event Hub – Backend

REST API for listing events and RSVPing to them. Built with FastAPI, SQLAlchemy, PostgreSQL and Alembic. Login uses Firebase.

## Requirements

- Python 3.12
- PostgreSQL 16 (local install or Docker)
- A Firebase service account key

## Run it locally

```bash
# 1. database (skip if you already have PostgreSQL)
docker run --name eventhub-db -e POSTGRES_USER=user -e POSTGRES_PASSWORD=password -e POSTGRES_DB=eventhub -p 5432:5432 -d postgres:16

# 2. virtual environment and packages
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. settings, tables and server
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Save the Firebase key as `firebase-key.json` in the project root. Never commit it.

API docs: http://localhost:8000/docs

## Environment variables

| Name | Purpose |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `FIREBASE_CREDENTIALS_PATH` | Path to the service account key |
| `FRONTEND_URL` | The one origin allowed by CORS |

## Login

The frontend signs in with Firebase and sends the ID token as `Authorization: Bearer <token>`. The backend only verifies it. Call `POST /auth/sync` after login to create the user row.

Roles are `user`, `organizer` and `admin`. New accounts start as `user`.

## Endpoints

All paths start with `/api/v1`.

| Method | Path | Who |
|---|---|---|
| POST | `/auth/sync` | Signed in with Firebase |
| GET | `/auth/me` | Logged in |
| GET | `/events` | Anyone |
| GET | `/events/{id}` | Anyone |
| POST | `/events` | Organizer, admin |
| PUT, DELETE | `/events/{id}` | Owner, admin |
| POST, DELETE | `/events/{id}/rsvp` | Logged in |
| GET | `/events/{id}/rsvp` | Logged in |
| GET | `/events/{id}/attendees` | Owner, admin |
| GET | `/users/me/rsvps` | Logged in |
| GET, POST | `/categories/` | Anyone (login not added yet) |
| GET, PUT, DELETE | `/categories/{id}` | Anyone (login not added yet) |
| GET | `/comments/?event_id={id}` | Anyone |
| POST | `/comments/` | Logged in |
| GET | `/admin/users` | Admin |
| PATCH | `/admin/users/{id}/role` | Admin |
| DELETE | `/admin/comments/{id}` | Admin |

## RSVP rules

- Statuses are `going`, `waitlist` and `cancelled`, with one row per person per event.
- Joining gives `going` if a seat is free, otherwise `waitlist`.
- Cancelling a `going` seat promotes the person who has waited longest.
- Rejoining sends you to the back of the line.
- Only published events that have not ended accept RSVPs.

## Folder structure

```
.
├── .github/
│   ├── workflows/         # ci.yml, deploy.yml (placeholder)
│   └── PULL_REQUEST_TEMPLATE.md
├── alembic/
│   ├── versions/          # database migrations
│   └── env.py
├── app/
│   ├── core/              # settings, Firebase, auth checks
│   ├── db/                # database connection and base model
│   ├── models/            # tables
│   ├── routers/           # URLs only
│   ├── schemas/           # request and response shapes
│   ├── services/          # business rules
│   └── main.py            # app entry point
├── docs/                  # ERD and OpenAPI
├── tests/
├── .env.example
├── alembic.ini
├── pytest.ini
└── requirements.txt
```

A request goes: router → service → model. Schemas check what comes in and goes out. Some routers (auth, categories, comments, admin) still query the database directly.

## Tests

With your `.env` in place:

```bash
pytest --cov=app --cov-report=term-missing
```

Tests use an in-memory SQLite database and fake users, so no Firebase token is needed. CI requires 75% coverage. It also runs `ruff check app tests` (install with `pip install ruff`).

## Sample data

Register and log in on the site first, then run:

    python -m scripts.seed_events you@example.com

This adds 8 sample events (existing titles are skipped) and makes that user an organizer if they were a normal user. If your `.env` points to the shared database, tell the team before running it.
