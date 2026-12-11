# Part 05 + Part 06 — the exact copy used in the videos

This folder is the **live-coding copy as it appeared on screen** during the
Part 05 and Part 06 videos. Part 06 continued in this same folder, so it holds
the code at the end of Part 06. It's kept here on purpose so you can follow along
line by line and see exactly what was typed while recording.

Want the code as it was at the end of a video? Check the git history:

| Video | Ends at commit |
|---|---|
| Part 05 — dependency injection | `1752f2e` Group Swagger endpoints by tag |
| Part 06 — give it a memory (database) | `c92fd51` data.json → `4eab3b8` SQLModel + SQLite → `94ac1cf` plain SQLAlchemy |

Part 06 added `data.json`, `src/models.py` (the `Rate` table), `src/core/db.py`
(engine, session, create + seed), a `SessionDep` in `core/deps.py`, and DB queries
in `services/rates.py`.

> **This is the folder to follow.** Part 07 starts by copying it.
> [`../part-05-dependency-injection-stage-reference/`](../part-05-dependency-injection-stage-reference/) is only a
> reference: Part 05 split into small stages for revision. A few names differ
> (see [What differs from the polished version](#what-differs-from-the-polished-version) below).

## What's in here

```text
part-05-06-di-and-database-used-in-video/
├─ src/              the app as built on camera (one finished package)
│  ├─ main.py           lifespan + a global log dependency + timing middleware + CORS
│  ├─ core/             config.py (Settings) · deps.py (log_request, the HTTP client)
│  ├─ routers/          rates.py · convert.py · health.py — thin
│  ├─ schemas/          Pydantic shapes
│  └─ services/         rates.py · rate_provider.py — the real work
├─ cors-demo.html    the browser page used in the CORS part of the video
└─ data.json         the starting rates, seeded into the database (Part 06)
```

The app is the same currency converter, wired with the Part 05 ideas:

- a **lifespan** that opens ONE shared `httpx` client for the whole process and
  records start time (powers `GET /uptime`),
- a global **`log_request`** dependency on every route,
- a **timing middleware** that adds a custom response header, and
- **CORS**, so a browser page on another origin can call the API.

## Setup (packages are already installed by `uv sync` in `fastapi-code/`)

```bash
cd part-05-06-di-and-database-used-in-video
cp ../part-04-structure-and-di/.env .env   # reuse an earlier .env — it has your real key
# or:  cp .env.example .env                # then paste your key into RATE_API_KEY
```

`RATE_API_KEY` is a free key from https://openexchangerates.org (the free plan
allows ~1,000 calls a month, so don't hammer `/rates/live`).

## Run the API

```bash
uv run uvicorn src.main:app --reload       # → http://127.0.0.1:8000/docs
```

Try `GET /uptime`, `GET /rates`, and `POST /convert` in `/docs`.

## Run the CORS demo

CORS only lets the page read the response when it's served from the **allowed
origin** (`http://localhost:3001`). With the API running, in a second terminal:

```bash
cd part-05-06-di-and-database-used-in-video
python -m http.server 3001                 # serve this folder on the allowed origin
```

Open `http://localhost:3001/cors-demo.html` and click **Call the API** → the
browser lets JavaScript read the rates (**allowed**). Serve the page from any other
port (e.g. `python -m http.server 3002`) and the same call is **blocked** — the
request still reaches the server, but the browser withholds the body. Open DevTools
Console to read the exact CORS message.

## What differs from the polished version

Because this is the on-screen copy, not the cleaned-up one:

- the custom timing header is named `shyam-process-time-ms` (the polished version
  uses `X-Process-Time-ms`),
- CORS allows `http://localhost:3001`.

Everything behaves the same — these are just the names as they were typed in the
video. For the tidy, organised version, see
[`../part-05-dependency-injection-stage-reference/`](../part-05-dependency-injection-stage-reference/).
