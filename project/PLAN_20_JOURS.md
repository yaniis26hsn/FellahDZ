# PanierLocal (DZ-Fellah Lite) — 20-Day Project Plan

**Starting point: from scratch.** No reuse of the existing `mvp/` folder; this plan assumes the
team builds the application itself, day by day.

**Format:** 20 working days = 2 sprints × 10 days, each sprint split into two 5-day blocks.
All original deliverables and grading criteria remain unchanged; only the schedule is compressed.

---

## 1. Calendar and milestones

| Sprint | Days | Blocks | Milestone |
| --- | --- | --- | --- |
| **Sprint 1** | Days 1–10 | Days 1–5 · Days 6–10 | Design validated **Day 5** · Sprint review + `SPRINT_1.md` **Day 10** |
| **Sprint 2** | Days 11–20 | Days 11–15 · Days 16–20 | Application live **Day 15** · Final defense **Day 20** |

**Non-negotiable dates**

- **Day 5:** public repo, first UML draft committed, structured Kanban.
- **Day 10:** complete MVP flow working locally + green CI.
- **Day 15:** application deployed and usable on public URLs.
- **Day 20:** final submission, slides, live demo, individual code audit.

---

## 2. Sprint 1 — Days 1 to 10

### Block A — Days 1–5: setup, design, auth, catalog

| Day | Focus | Tasks | Owner |
| --- | --- | --- | --- |
| **D1** | Repository & tooling | Create public GitHub repo, add the 3 members, protect `main`. Create structure `backend/`, `frontend/`, `docs/`, `.github/workflows/`. Python venv + FastAPI skeleton + `GET /health`. Vite + React + Tailwind + Zustand + Router. `.gitignore`, `.env.example`, `ruff`/`black`, ESLint/Prettier. CI skeleton (install, lint, test, build). Public Kanban with columns `À faire / En cours / En revue / Terminé` and assigned tickets. | M3 + all |
| **D2** | UML & data model | First draft of the **6 UML diagrams** in `docs/UML.md` (Use Case, Classes, Sequence, State Machine, Activity, Deployment). Design the SQLAlchemy models: `User`, `Product`, `Cart`, `CartItem`, `Order`, `SubOrder`, `SubOrderItem`, `SeasonalCalendar`. Create the database locally (SQLite) and the first migration strategy. | M1 + M3 |
| **D3** | Authentication | JWT auth with expiry, bcrypt hashing, roles `client` / `producteur`, register/login/me endpoints, Pydantic schemas, RBAC dependencies. Frontend: Login/Register pages, auth store, protected routes, API client with token handling. | M1 + M2 |
| **D4** | Producer catalog | Product CRUD (create/edit/deactivate) restricted to the owner producer. Public catalog with search, category filter, season filter placeholder. Frontend: home catalog, product cards, producer product form. | M1 + M2 |
| **D5** | **Design milestone** | Review and merge PRs. Verify repo, UML draft, Kanban, CI skeleton. Seed demo accounts and a few products. Internal demo of login + catalog. Update backlog for Block B. | All |

### Block B — Days 6–10: cart, orders, business rules, tests

| Day | Focus | Tasks | Owner |
| --- | --- | --- | --- |
| **D6** | Unified cart | Server-side cart per client. Add/update/remove items. Quantity typing: `unite` = integer, `poids` = decimal kg (e.g. `1.5`). Validation errors (422) for invalid quantities. Frontend cart page grouped by producer. | M1 + M2 |
| **D7** | Checkout & split | Atomic checkout: validate stock, compute prices, create **1 parent order + N sub-orders** (one per producer), snapshot product name/unit/price/discount in order lines, decrement stock, clear cart. Frontend: checkout button + order confirmation. | M1 |
| **D8** | State machine & anti-waste | Sub-order state machine: `en_attente → acceptee → en_preparation → prete → livree`, or `refusee`; forbidden transitions return 409. Producer dashboard to view and advance own sub-orders. Dynamic **anti-waste -40 %** rule: fresh + harvest > 48 h + stock > threshold, computed on read and checkout, no cron. | M1 + M2 |
| **D9** | Seasonality CSV | Create/collect a deliberately dirty CSV of Algerian fruit/vegetable seasons. Import + cleanup script: trim spaces, normalize case/accents, merge duplicates, validate months, report rejected lines. Match products by normalized name. Badge **“Produit de saison”** + home filter. Realistic seed data. | M1 + M3 |
| **D10** | Tests & sprint review | At least **5 unit tests** on pure business logic (pricing, quantity typing, CSV normalization, state machine) and **2 integration tests** on critical endpoints (multi-producer checkout, RBAC/ownership). Green CI. Internal demo. Write `docs/SPRINT_1.md`. Tag `v0.1`. | All |

---

## 3. Sprint 2 — Days 11 to 20

### Block C — Days 11–15: hardening and first deployment

| Day | Focus | Tasks | Owner |
| --- | --- | --- | --- |
| **D11** | Security review | Verify 401/403/404/409/422 behavior. RBAC + ownership on products, cart, orders, sub-orders. Pydantic validation everywhere. Strict CORS from environment variables. No secret in Git. | M1 |
| **D12** | Performance & UX | Indexes on foreign keys and filtered columns. Remove N+1 with `joinedload`/`selectinload`. Checkout concurrency (transaction, `SELECT ... FOR UPDATE` on PostgreSQL). Frontend: spinners/skeletons, API error messages, responsive layout, cold-start waiting banner. | M1 + M2 |
| **D13** | Migrations & seed | Add **Alembic** migrations able to recreate the full schema from zero. Make the seed script idempotent and realistic (users, products, seasons, anti-waste examples). Verify: drop DB → migrate → seed → app works. | M1 |
| **D14** | Deployment | Create Neon/Supabase PostgreSQL. Deploy backend on Render (`uvicorn app.main:app`), frontend on Vercel or Cloudflare Pages. Set `DATABASE_URL`, `SECRET_KEY`, `CORS_ORIGINS`, `VITE_API_URL`. Run production seed. Configure SPA rewrites. | M3 |
| **D15** | **Live milestone** | Full smoke test on public URLs: login client → add products from 2 producers → checkout → 1 parent order + 2 sub-orders. Login producer → accept/advance sub-order. Verify `/health`, `/docs`, demo accounts. Fix blocking issues. | All |

### Block D — Days 16–20: documentation, rehearsal, defense

| Day | Focus | Tasks | Owner |
| --- | --- | --- | --- |
| **D16** | README & ADR | Final README: project pitch, 3 team members, live frontend/API/docs links, CI badge, demo accounts, local setup, Kanban link. Review `docs/ADR.md` (modeling/concurrency, external data/performance, security/deployment). | M3 |
| **D17** | Documentation & slides | Verify the 6 UML diagrams match the real code. Finalize `docs/DEPLOYMENT.md`. Check Swagger `/docs`. Take screenshots. Prepare an 8–12 slide presentation: problem, architecture, UML/ADR, Agile review, demo. | M3 + all |
| **D18** | Rehearsal & audit | Full demo rehearsal on the live app. **Individual white-run audit**: each member (1) navigates a key service/component, (2) makes a small live code change, (3) diagnoses a simulated bug from frontend → API → DB. | All |
| **D19** | Buffer & freeze | Fix remaining bugs only. Merge final PRs. Green CI on `main`. Write `docs/SPRINT_2.md` with the mandatory “Changement de Cap et Leçons Apprises” section. Freeze features. | All |
| **D20** | Final defense | General rehearsal, final submission, live demonstration, individual audit. | All |

---

## 4. Team roles (3 students)

| Member | Primary scope | Secondary responsibilities |
| --- | --- | --- |
| **M1 — Backend / DB** | SQLAlchemy models, FastAPI routes, business services (`pricing`, `cart`, `orders`, `order_state`, `seasonality`), JWT/RBAC, Alembic, seed, backend tests | API documentation, database indexes/concurrency |
| **M2 — Frontend / UX** | React/Vite/Tailwind pages, Zustand stores, API client, forms, loading/error states, responsive, cold-start UX | Manual end-to-end checks, screenshots |
| **M3 — DevOps / QA / Docs** | GitHub Actions, Render/Vercel/Neon deployment, CSV import script, UML, ADR, README, sprint reports, slides | PR reviews, demo data, Kanban maintenance |

**Rule:** everyone must understand the whole critical flow, not only their own layer, because the
final audit is individual.

---

## 5. Initial backlog (Kanban tickets)

| Epic | Tickets | Target day |
| --- | --- | --- |
| **E0 — Setup** | Repo, branches, CI skeleton, lint configs, `.env.example`, Kanban | D1 |
| **E1 — Design** | 6 UML diagrams, ORM model, migration strategy | D2 |
| **E2 — Auth** | Register, login, JWT, bcrypt, roles, protected routes | D3 |
| **E3 — Catalog** | Product CRUD, ownership, public catalog, search/filters | D4 |
| **E4 — Cart** | Add/update/remove, unit vs weight validation, cart UI | D6 |
| **E5 — Checkout** | Parent order + sub-orders, stock, price snapshot | D7 |
| **E6 — Producer** | Sub-order state machine, producer dashboard | D8 |
| **E7 — Anti-waste** | Dynamic -40 % rule + display | D8 |
| **E8 — Seasonality** | Dirty CSV, cleanup script, badge, home filter | D9 |
| **E9 — Quality** | ≥5 unit tests, ≥2 integration tests, CI green | D10 |
| **E10 — Hardening** | RBAC/ownership, errors, CORS, indexes, N+1, UX | D11–D12 |
| **E11 — DB** | Alembic migrations, reproducible seed | D13 |
| **E12 — Deploy** | Neon + Render + Vercel/Cloudflare, env vars, live smoke test | D14–D15 |
| **E13 — Docs** | README, ADR, UML check, DEPLOYMENT, slides | D16–D17 |
| **E14 — Defense** | Demo rehearsal, individual audit, sprint 2 report | D18–D20 |

---

## 6. Git, CI and Kanban rules

### Git

- Never commit directly to `main`.
- Branch names: `feat/<feature>`, `fix/<bug>`, `docs/<topic>`.
- One PR per ticket or small group of tickets; PR reviewed by another member.
- Commit messages in the imperative: `feat: add multi-producer checkout`.
- Keep contributions balanced across the 3 members.

### CI (GitHub Actions)

On every push/PR to `main`:

1. Backend: install dependencies, `ruff check`, `black --check`, `pytest`.
2. Frontend: `npm ci`, `npm run lint`, `npm run format:check`, `npm run build`.
3. Merge only when the pipeline is green.
4. Display the CI badge in `README.md`.

### Kanban

- Columns: `À faire`, `En cours`, `En revue`, `Terminé`.
- Every ticket has an assignee, a target day and a short description.
- WIP limit: 1–2 tickets per member.
- 10-minute daily stand-up: yesterday / today / blockers.
- Review at the end of each 5-day block (D5, D10, D15, D20).

### Definition of Done (for every ticket)

- Code implemented and manually tested.
- Lint/format pass.
- Relevant tests added or updated.
- PR reviewed and merged.
- Documentation updated if behavior changed.
- Kanban ticket moved to `Terminé`.

---

## 7. Risks and mitigations

| Risk | Mitigation |
| --- | --- |
| Deployment left too late | Deploy on **D14**, keep D15 for fixes and D16–D20 for docs/defense |
| Alembic migrations forgotten | **D13 is blocking**: drop DB, migrate, seed, verify |
| Weak Git history / no PRs | Branches and reviewed PRs from **D1**; no direct pushes to `main` |
| One member fails the individual audit | Daily cross-reading; white-run audit on **D18** |
| CI red before defense | Never merge red; freeze features on **D17** |
| Scope creep (payments, delivery, chat) | Out of MVP scope; write it in the sprint report as a deliberate decision |
| Bonus items consume time | Docker/Playwright only if mandatory scope is deployed and documented |

---

## 8. Final deliverables checklist

- [ ] Public GitHub repo with `backend/`, `frontend/`, `docs/`, `.github/workflows/`, `.gitignore`, `.env.example`
- [ ] Clean commit history, feature branches, reviewed PRs, balanced contributions
- [ ] Working MVP: auth, producer catalog, multi-producer cart, parent order + sub-orders, producer dashboard
- [ ] Unit vs weight typing enforced; 1 parent order + N sub-orders on checkout
- [ ] Dynamic anti-waste -40 % rule (no cron)
- [ ] Dirty CSV import/cleanup + “Produit de saison” badge and filter
- [ ] JWT + bcrypt + RBAC/ownership + Pydantic + strict CORS
- [ ] Indexes, no N+1, atomic checkout
- [ ] Alembic migrations + realistic seed script
- [ ] ≥5 unit tests + ≥2 integration tests, green CI
- [ ] `GET /health` + cold-start UX
- [ ] 6 UML diagrams, ADR, README, DEPLOYMENT, API `/docs`
- [ ] Public Kanban + `SPRINT_1.md` + `SPRINT_2.md` with “Changement de Cap et Leçons Apprises”
- [ ] Live frontend + backend + database on free tiers, demo accounts in README
- [ ] 8–12 slides + rehearsal of the individual code audit
