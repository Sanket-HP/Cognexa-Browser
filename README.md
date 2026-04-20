# Cognexa Browser

**AI-powered automated browser platform — MVP**

Cognexa Browser turns natural-language commands such as *"find cheapest
laptop under 50000"*, *"search data science internships on LinkedIn"*, or
*"open Amazon and search headphones"* into real browser tasks executed by
Playwright. The project ships with a modern Tailwind dashboard, a
FastAPI backend, a rule-based command parser, a per-site automation
engine, and a SQLite profile + execution log database.

---

## Features

- **Chat-style dashboard** (HTML + Tailwind + vanilla JS) with a command
  input, quick-start chips, and an execution log panel.
- **Command parser** that extracts `action`, `site`, `query`, and
  price filters from free-form English.
- **Playwright automation engine** with handlers for **Amazon**,
  **LinkedIn Jobs**, and **Google Search**, plus a safe dry-run
  fallback when Playwright or system browsers aren't installed.
- **SQLite user profile store** (name, email, phone, resume upload) so
  forms can be auto-filled in future iterations.
- **REST API** (FastAPI + Pydantic) with typed request / response
  schemas and an OpenAPI UI at `/docs`.
- **Unit + API tests** (`pytest`) covering the parser and the HTTP
  surface using the dry-run automation path.

## Project structure

```
Cognexa-Browser/
├── backend/
│   ├── api/              # FastAPI routers + Pydantic schemas
│   ├── automation/       # Playwright engine
│   │   └── sites/        # Per-site handlers (Amazon, LinkedIn, Google)
│   ├── database/         # SQLAlchemy engine + ORM models
│   ├── parser/           # Rule-based command parser
│   ├── config.py         # Settings loaded from env / .env
│   └── main.py           # FastAPI entrypoint + static mounts
├── frontend/
│   ├── index.html        # Dashboard SPA
│   └── static/
│       ├── css/app.css
│       └── js/app.js
├── scripts/
│   ├── run_dev.sh        # Install deps + start uvicorn
│   └── seed_demo.py      # Create a demo user profile
├── tests/                # pytest unit + API tests
├── requirements.txt
├── pytest.ini
└── README.md
```

## Quick start (local)

Requires **Python 3.10+**.

```bash
git clone https://github.com/Sanket-HP/Cognexa-Browser.git
cd Cognexa-Browser

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install a headless Chromium for Playwright (optional but recommended).
python -m playwright install chromium

# Start the app.
uvicorn backend.main:app --reload
```

Then open [http://localhost:8000](http://localhost:8000).

> **Tip:** you can also run `./scripts/run_dev.sh` which handles the venv
> and `playwright install` for you.

### Without Playwright

If Playwright (or system browser dependencies) isn't available, every
command automatically falls back to a **dry-run** response that returns
the target URL and a sample result structure — ideal for demos,
screenshots, and tests.

### Environment variables

Copy `.env.example` to `.env` and tweak as needed:

| Variable | Default | Purpose |
| --- | --- | --- |
| `COGNEXA_DATABASE_URL` | `sqlite+aiosqlite:///./cognexa.db` | SQLAlchemy async URL |
| `COGNEXA_HEADLESS` | `true` | Run Playwright headless |
| `COGNEXA_TIMEOUT_MS` | `20000` | Per-action Playwright timeout |
| `COGNEXA_ALLOWED_ORIGINS` | `*` | Comma-separated CORS origins |

## Using the dashboard

1. Open `http://localhost:8000`.
2. Type a command or click one of the example chips:
   - `find cheapest laptop under 50000`
   - `search data science internships on LinkedIn`
   - `open Amazon and search headphones`
   - `google best python web frameworks`
3. The assistant shows the parsed intent, runs the automation, and
   renders structured results.
4. The **Execution log** panel lists every run (with screenshots when
   Playwright is enabled).
5. Save your profile in the right-hand card — it's persisted to SQLite
   and associated with future runs so forms can be auto-filled later.

## API reference

The full OpenAPI UI is available at `/docs` and `/redoc` once the server
is running. Highlights:

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Liveness probe |
| `GET` | `/api/parse?command=...` | Parser-only preview (no browsing) |
| `POST` | `/api/commands` | Execute a command end-to-end |
| `GET` | `/api/logs` | Recent execution logs |
| `POST` | `/api/profiles` | Create a user profile |
| `GET` | `/api/profiles` | List profiles |
| `GET` | `/api/profiles/{id}` | Fetch one profile |
| `POST` | `/api/profiles/{id}/resume` | Upload a resume file |

Example — execute a command:

```bash
curl -X POST http://localhost:8000/api/commands \
  -H "Content-Type: application/json" \
  -d '{"command": "find cheapest laptop under 50000"}'
```

## Supported sites

| Site | What it does |
| --- | --- |
| **Amazon** (`amazon.in`) | Product search, price filtering, cheapest-first sorting |
| **LinkedIn Jobs** | Public job search (title / company / location) |
| **Google** | Web search with top-10 title/URL/snippet extraction |

Add a new site by subclassing `BaseSiteHandler` in
`backend/automation/sites/` and registering it in
`backend/automation/sites/__init__.py:SITE_HANDLERS`.

## Running the tests

```bash
pytest
```

The suite uses a throwaway SQLite file and the dry-run automation path,
so it runs in seconds without a real browser.

## Roadmap

- Real form-fill using the stored profile (job applications, checkouts).
- Optional LLM-backed parser for more flexible commands.
- Auth-aware sessions (persistent login state per user).
- WebSocket stream of live browser screenshots into the dashboard.

## License

MIT — see `LICENSE` if present, or feel free to add one when forking.
