# AGENTS.md — PanierLocal (DZ-Fellah Lite)

This file is the working guide for coding agents in this repository. Read it before making changes.
It is the single source of truth for conventions; `CLAUDE.md` imports it.

## 1. Project

**PanierLocal** is a short-circuit marketplace connecting small Algerian producers with consumers.
The MVP is built **from scratch** around a multi-producer cart:

- One cart can contain products from several producers.
- Checkout creates **1 parent order for the client + 1 independent sub-order per producer**.
- Products are sold either **`unite`** (integer quantity) or **`poids`** (decimal quantity in kg).
- **Anti-waste rule:** fresh products with a harvest date older than 48 h and stock above a
  configured threshold automatically get **-40 %**, computed dynamically (no cron job).
- A dirty seasonality CSV is imported and cleaned to display a **“Produit de saison”** badge and
  power a home-page filter.

**References (read-only, do not edit unless asked):**

- `project/` — assignment specifications and the general requirements/grading rubric.
- `plan/PLAN_20_JOURS.md` — the 20-day, 2-sprint delivery plan and backlog.
- `docs/` — UML, ADR, deployment guide, sprint reports.

**Out of scope:** online payment, delivery tracking, chat/notifications, and any paid service or
hosting requiring a credit card. Everything must run on free tiers (Render, Neon/Supabase,
Vercel/Cloudflare Pages).

## 2. Target repository layout

```text
backend/
  app/
    main.py            # FastAPI app, CORS, error handlers, /health
    config.py          # pydantic-settings configuration from environment
    database.py        # SQLAlchemy engine, session, Base
    models.py          # ORM models
    schemas.py         # Pydantic request/response schemas
    security.py        # bcrypt hashing + JWT creation/verification
    deps.py            # get_current_user, require_role, DB session dependency
    routers/           # HTTP layer: auth, products, cart, orders
    services/          # Business logic: pricing, cart, orders, order_state, seasonality
    scripts/           # seed.py, import_seasons.py
  data/                # seasonality CSV
  alembic/             # migrations
  tests/               # test_unit_*.py, test_integration_*.py
  requirements.txt, requirements-dev.txt, .env.example, pyproject.toml
frontend/
  src/
    api/               # HTTP client (reads VITE_API_URL)
    store/             # Zustand stores: auth, cart
    pages/             # Home, Login, Register, Cart, Orders, ProducerDashboard
    components/        # Reusable UI: Navbar, ProductCard, Badge, Spinner, Alert...
    lib/               # Formatting helpers (DA currency, dates, quantities)
  .env.example, package.json, vite.config.js, eslint.config.js, .prettierrc.json
docs/                  # UML.md, ADR.md, DEPLOYMENT.md, SPRINT_1.md, SPRINT_2.md
project/               # assignment specs (read-only)
plan/                  # planning (read-only)
.github/workflows/     # CI pipeline
```

Use these names consistently. Keep code identifiers and comments in English; UI copy is French.

## 3. Commands

### Backend (run from `backend/`)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env          # Windows: copy .env.example .env
python -m app.scripts.seed
python -m uvicorn app.main:app --reload --port 8000
```

Quality and tests (venv activated):

```bash
python -m pytest
ruff check app tests
black --check app tests        # apply formatting with: black app tests
```

Database migrations:

```bash
alembic upgrade head
alembic revision --autogenerate -m "describe change"
```

Import the seasons CSV (idempotent):

```bash
python -m app.scripts.import_seasons
```

### Frontend (run from `frontend/`)

```bash
npm install
cp .env.example .env          # set VITE_API_URL=http://localhost:8000
npm run dev
npm run build
npm run lint
npm run format:check          # apply formatting with: npx prettier --write .
```

API docs are served by FastAPI at `/docs` (Swagger) and `/health` is the lightweight health check.

## 4. Non-negotiable business rules

Implement each rule in **one service function**, not in routes or components.

### Quantity typing

- `unite`: quantity must be an integer >= 1. Reject `1.5` with `422`.
- `poids`: quantity may be decimal kg (e.g. `1.5`), must be `> 0`.
- Validate in Pydantic schemas **and** in the service layer; store quantities as `Decimal`.

### Checkout (atomic)

1. Load the client's cart with items; reject an empty cart (`422`).
2. Validate quantities and product availability; reject invalid input (`422`) or insufficient stock
   (`409`).
3. Compute pricing with the shared pricing function and decrement stock.
4. Create **one** parent `Order` and **one** `SubOrder` per distinct producer. Each `SubOrderItem`
   stores a **snapshot** of product name, unit type, quantity, unit price, discount percent, final
   unit price and line total.
5. Store the discount applied so order history stays exact even if the product changes later.
6. Clear the cart. Everything happens in one transaction; lock product rows (`SELECT ... FOR UPDATE`)
   on PostgreSQL to prevent overselling.

### Anti-waste discount (dynamic, no cron)

Eligible when **all** are true: `is_fresh` is true, `harvest_date` is set, `now - harvest_date > 48 h`
(strictly), and `stock > waste_threshold` (strictly). Then `discount_percent = 40` and
`final_unit_price = round(price_per_unit * 0.60, 2)` using `Decimal` and `ROUND_HALF_UP`.
Compute on every read (catalog, cart) and at checkout; never store the calculated price or discount
on `Product`. Inject `now` as a parameter so tests are deterministic.

### Sub-order state machine

- Allowed: `en_attente -> acceptee -> en_preparation -> prete -> livree`.
- Refusal: `en_attente -> refusee` only.
- Any other transition returns `409`. Only the owning producer can update their sub-order.
- Parent `Order` status is derived: all `en_attente` → `en_attente`; all `refusee` → `refusee`; all
  `livree` → `livree`; otherwise `en_cours`.

### Seasonality

- The import/cleanup script is idempotent and reports rejected rows: normalize names (case, accents,
  extra spaces, punctuation), merge duplicates, validate months (accept numeric ranges and French
  month names), skip invalid lines.
- Product is “de saison” when `normalize(product.name)` matches a calendar entry and the current month
  is listed. Use the same normalization function everywhere. Filtering the catalog with
  `season=true` keeps only in-season products.

### Money and decimals

- Never use `float` for money or quantities. Use `Decimal` everywhere; round to 2 decimals with
  `ROUND_HALF_UP`.
- JSON responses serialize Decimal money and quantities as strings (e.g. `"90.00"`, `"1.500"`).
  The frontend formats them for display.

## 5. Architecture and coding rules

- **Layers:** routers (HTTP + validation) → services (business logic) → models (persistence).
  Complex business logic never lives in routes or React components.
- **API conventions:** RESTful routes under `/api/...`, standard status codes: `200`, `201`, `204`,
  `400`, `401`, `403`, `404`, `409`, `422`. Validation errors use FastAPI's 422 format; domain errors
  return `{"detail": "message in French"}`. Map domain exceptions once in a global handler; never
  leak stack traces.
- **Planned endpoints:** `/api/auth/{register,login,me}`, `/api/products` (`?category=&season=&q=&producer_id=`),
  `/api/products/mine`, `/api/products/{id}`, `/api/seasonality`, `/api/cart`, `/api/cart/items`,
  `/api/cart/items/{id}`, `/api/orders`, `/api/orders/{id}`, `/api/suborders`,
  `/api/suborders/{id}/status`, plus `/health` and `/api/health`.
- **Route order:** declare static routes such as `/products/mine` before `/products/{product_id}`.
- **Database:** SQLAlchemy 2 ORM only (never string-concatenated SQL). SQLite locally/tests,
  PostgreSQL (Neon/Supabase) in production via `DATABASE_URL`. Use naive UTC datetimes for storage.
  Add indexes on foreign keys and filtered columns (`producer_id`, `category`, `name`, `status`).
  Prevent N+1 with `joinedload`/`selectinload`. Schema changes require an Alembic migration;
  `create_all` is not a substitute outside tests.
- **Config/secrets:** pydantic-settings reads env vars. Never hardcode secrets, JWT keys, or DB URLs.
  `.env` is gitignored; update `.env.example` when adding a variable. Required variables:
  `DATABASE_URL`, `SECRET_KEY` (>= 32 bytes), `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`.
  Frontend: `VITE_API_URL` only.
- **Security:** JWT HS256 with expiration (PyJWT), bcrypt password hashing (use `bcrypt` directly,
  not passlib). Use `get_current_user` and `require_role(...)` on all protected routes. Enforce
  ownership: a producer only modifies their products and sub-orders; a client only sees their cart
  and orders. Return `403` for missing role and `404` for missing or not-owned private resources.
  CORS allows only the origins listed in `CORS_ORIGINS`.
- **Frontend:** React + Vite + Tailwind, Zustand for auth and cart state. Every API call has loading
  feedback (spinner/skeleton) and a visible error message; never a blank screen. Handle cold start:
  call `/health` on load and show a clear waiting message if the first response is slow (> ~2.5 s).
  UI copy is French. Token is kept in the auth store/localStorage for the MVP.
- **Tests:** at least **5 unit tests** on pure business logic (pricing rule, 48 h/stock thresholds,
  rounding, quantity validation, CSV normalization, state machine) and at least **2 integration
  tests** on critical endpoints using FastAPI `TestClient` with a temporary SQLite database.
  Integration tests must override `DATABASE_URL`/secrets before importing the app and must not touch
  production data. Add a test for every bug fix or rule change.

## 6. Definition of Done

Before finishing a task, verify:

- [ ] Backend: `ruff check app tests`, `black --check app tests`, `python -m pytest` all pass.
- [ ] Frontend: `npm run lint`, `npm run format:check`, `npm run build` all pass.
- [ ] New behavior is covered by tests; no unrelated files changed.
- [ ] `docs/UML.md`, `docs/ADR.md`, `docs/DEPLOYMENT.md`, `README.md`, or `.env.example` updated when
      API, schema, environment, or architecture changed.
- [ ] No `.env`, database files, `node_modules`, `.venv`, build output, or secrets staged.

## 7. Guardrails

- Do not edit `project/`, `plan/`, or specification files.
- Do not introduce paid dependencies, paid hosting, or anything requiring a credit card.
- Do not add out-of-scope features (payments, delivery, chat, notifications) without asking.
- Keep changes scoped to the task; avoid drive-by refactors and generated-file noise.
- Git workflow: work on `feat/<name>` or `fix/<name>` branches, never directly on `main`; open a PR
  reviewed by another member and merge only when CI is green. Use conventional commit messages
  (`feat:`, `fix:`, `docs:`, `test:`, `chore:`).
- If a requirement is ambiguous, check `project/` first, then ask rather than inventing behavior.
