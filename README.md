# Backend — Vedic Kundali

FastAPI application. See root `README.md` for full setup.

## Key modules (current)

| Path                     | Responsibility                                                          |
| ------------------------ | ----------------------------------------------------------------------- |
| `app/main.py`            | FastAPI bootstrap, lifespan, middleware, exception handler registration |
| `app/core/config.py`     | `Settings` (pydantic-settings) — env vars + `.env`                      |
| `app/core/database.py`   | `AsyncMongoClient` lifecycle + readiness ping                           |
| `app/core/logging.py`    | JSON formatter + `configure_logging()`                                  |
| `app/core/exceptions.py` | `AppError` + global handlers + error envelope                           |
| `app/api/v1/health.py`   | Liveness (root) + readiness (v1) probes                                 |

## Environment variables

| Variable          | Required | Default         | Purpose                |
| ----------------- | -------- | --------------- | ---------------------- |
| `MONGODB_URI`     | yes      | —               | MongoDB connection URI |
| `MONGODB_DB_NAME` | no       | `vedic_kundali` | Database name          |

## Test strategy

- `tests/unit/` — no external services required (MongoDB lifespan is patched where needed)
- `tests/integration/` — requires a running MongoDB at `MONGODB_URI`; skips otherwise
- `filterwarnings = ["error"]` in `pyproject.toml` — warnings fail the suite unless explicitly ignored

## Calculation engine (Phase 3+)

Not yet implemented. The `app/domain/` tree is scaffolded but empty. Do not add calculation logic to `app/api/` or `app/services/` — all astrology math belongs in `app/domain/` as pure functions.
