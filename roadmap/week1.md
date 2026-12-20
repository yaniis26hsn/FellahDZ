# Week 1 Roadmap — PanierLocal (DZ-Fellah Lite)

**Team of 2 · 5 working days (Day 1 = Sun 20 Dec 2026 → Day 5 = Thu 24 Dec 2026)**
**Goal:** close the Day 5 milestone — public repo, first UML draft committed, Kanban structured —
plus a running foundation (auth + catalog if on schedule), ready for Days 6–10
(cart, checkout, sub-orders, anti-waste, seasonality CSV).

> The full project plan stays in `plan/PLAN_20_JOURS.md`; this file is the detailed Week 1
> (Days 1–5) execution roadmap for 2 people.

---

## 1. Team split

| You — Backend + DevOps | Partner — Frontend | Together — UML / Docs |
| --- | --- | --- |
| Repo, branch protection, CI, `.env.example`, git workflow | Vite + React + Tailwind + Zustand + Router, API client | All 6 UML diagrams |
| FastAPI scaffold, config, DB session, models | Layout, Navbar, pages, auth UI, catalog UI, producer form | README, Kanban, PR reviews |
| JWT + bcrypt auth, RBAC, product API, seed | Zustand auth store, loading/error/empty states, responsive | Integration and end-of-week review |
| Tests, CORS, error handler, Swagger `/docs` | README text, screenshots, Kanban maintenance | Backlog for Days 6–10 |

**Rules for this split**

- Backend + DevOps is the **critical path**: front-load repo/CI setup on Day 1.
- Publish the API contract (endpoints, payloads, error format) early on Day 1 so the frontend
  never waits.
- Partner owns README text and Kanban upkeep; you review technical accuracy.
- Both review each other's PRs. Both must understand the full flow (individual code audit later).

---

## 2. Design-first: UML comes first (Day 1 morning)

The **Use Case** and **Class** diagrams define the scope and the data model before code.
They are living documents: draft `v0` on Day 1, refine as features are built, and run a final
"UML ↔ code" fidelity check later.

### Diagram priorities

| Priority | Diagram | What it decides now |
| --- | --- | --- |
| 1 | **Use Case** | Actors (`Client`, `Producteur`), MVP scope, main actions → **Kanban tickets** |
| 2 | **Class** | Entities, attributes, types, relationships, cardinalities → **ORM models** |
| 3 | **Sequence** | Critical flow: cart validation → parent order + N sub-orders → stock → clear cart; include `alt` error branches (`422`, `409`) |
| 4 | **State Machine** | Lifecycle of `SubOrder`: `en_attente → acceptee → en_preparation → prete → livree`, or `refusee`; illegal transitions → `409` |
| 5 | **Activity** | Dynamic anti-waste rule (fresh + harvest > 48 h + stock > threshold → -40 %) + CSV cleaning/seasonality check |
| 6 | **Deployment** | Browser → Vercel/Cloudflare Pages → Render → Neon/Supabase; sketch now, finalize when deploying |

Per the assignment: do **not** model basic CRUD or login flows. Behavioural diagrams focus on
core business: checkout, sub-orders, anti-waste, dirty-CSV cleaning.

### Ownership in the joint session

- **Both:** Use Case scope (~20 min) → derive the Week 1–2 ticket list.
- **Partner leads Class diagram**, you review DB feasibility:
  `User`, `Product`, `Cart`, `CartItem`, `Order`, `SubOrder`, `SubOrderItem`, `SeasonalCalendar`;
  enums `Role`, `UnitType`, `Category`, `SubOrderStatus`; snapshot fields in `SubOrderItem`
  (product name, unit type, quantity, unit price, discount %, final unit price, line total).
- **You lead Sequence + State Machine + Activity**, partner reviews UI impact.
- **Both:** quick Deployment sketch (low detail).

**Storage:** one file per diagram under `docs/uml/` to avoid merge conflicts, linked from a
short `docs/UML.md`. Timebox the whole session to **~3 hours**; if it overruns, steal at most
1 hour from Day 2 morning — never more.

---

## 3. Day-by-day plan

### Day 1 — Sun 20 Dec: modelling + foundation

**Morning (~3 h, joint modelling)**

1. Create public GitHub repo (even empty) so diagrams and Kanban are versioned immediately.
2. Create Kanban: `À faire` / `En cours` / `En revue` / `Terminé`, with Week 1 tickets assigned.
3. Draft UML v0 as described in section 2 and commit it.
4. Put "review/finish diagrams" on the Day 5 Kanban ticket (not done yet).

**Afternoon**

*You (Backend + DevOps)*
- Backend scaffold: venv, FastAPI app, `GET /health`, config, DB session.
- `backend/requirements-dev.txt`, `ruff`, `black`, one smoke test.
- `.gitignore`, `.env.example`, CI workflow skeleton:
  backend (install, ruff, black check, pytest) + frontend (install, lint, format check, build).
- Publish the API contract (short `docs/API_CONTRACT.md` or first OpenAPI): auth endpoints,
  product endpoints, payloads, error format.

*Partner (Frontend)*
- Vite + React + Tailwind + Zustand + Router.
- Layout/Navbar, API client, page shells (Home, Login, Register, Cart, Orders, Dashboard).
- Add frontend Kanban tickets.

*Both:* agree branch/PR workflow (feature branches, reviewed PRs, merge only when CI is green).

**End of day:** UML v0 committed + Kanban populated + repo/CI + both skeleton apps run locally;
first PR merged.

---

### Day 2 — Mon 21: authentication + UML refinement

*You*
- SQLAlchemy models: `User` + `Product` minimum (full schema if time), matching the class diagram.
- Pydantic schemas; JWT (HS256, expiry from env) + bcrypt; register/login/me.
- Role dependencies (`get_current_user`, `require_role`).

*Partner*
- Login/Register pages, auth store, protected routes.
- Build against the API contract; use mock JSON until the endpoint is live.

*Together*
- Refine the Class diagram as real models land (commit changes with the model PR).
- 30-min check: API contract still matches what the UI consumes.

**End of day:** register/login works end-to-end; class diagram updated to match the code.

---

### Day 3 — Tue 22: catalog

*You*
- Product CRUD restricted to the owning producer (create / edit / deactivate).
- Public catalog: search, category filter, producer filter; `/api/products/mine`.
- Seed script: 2 producers, 1 client, 6–8 realistic products + demo accounts.

*Partner*
- Home catalog page + product cards (price, unit, stock, badges placeholders).
- Search/category UI.
- Producer dashboard: product list + create/edit form.
- Loading, error and empty states everywhere.

*Together*
- Integrate and test: producer creates a product → client sees it in the catalog.
- Update Use Case/Class diagrams if anything changed (15 min).

**End of day:** catalog flow works with seeded demo accounts.

---

### Day 4 — Wed 23: integration + quality

*You*
- Ownership checks on every producer route; CORS from env; centralized error handler.
- 3–5 backend tests (unit on pure logic + integration on auth/catalog) — complete the full
  ≥5 unit + ≥2 integration requirement by Day 10.
- Verify `/docs`, seed reproducibility, clean CI run.

*Partner*
- Wire every page to the live API; handle all 4xx/5xx states visibly.
- Responsive pass (mobile + desktop), cold-start `/health` waiting banner.
- README: presentation, team names, local setup, demo accounts, CI badge, Kanban link.
- `npm run lint`, `npm run format:check`, `npm run build`.

*Together*
- Fix integration bugs; review PRs; update Kanban.

**End of day:** login → catalog → producer product creation works; CI green; README usable.

---

### Day 5 — Thu 24: milestone review + buffer

*Together*
- Finish/review all 6 UML diagrams; check every diagram matches the actual code.
- Assemble `docs/UML.md` linking `docs/uml/*`.
- Merge remaining PRs, tag `v0.1`, run the milestone demo.
- Update Kanban; prepare the Days 6–10 backlog (cart, checkout, sub-orders, anti-waste, CSV).
- Use remaining time as buffer for anything that slipped.

*You*
- Final backend checks: `/health`, `/docs`, seed, tests, CI.

*Partner*
- Final README, screenshots; UI polish only if time remains.

---

## 4. Day 5 milestone checklist

- [ ] Public repo with branches and reviewed PRs
- [ ] Public Kanban with assigned tickets
- [ ] `docs/UML.md` + 6 diagrams in `docs/uml/` (v0, syntactically valid, faithful to code)
- [ ] Backend: `/health`, `/docs`, auth, catalog API, seed
- [ ] Frontend: Login/Register, home catalog, producer product form
- [ ] CI green: ruff + black + pytest, ESLint + Prettier + build
- [ ] `.env.example`, README with setup + demo accounts
- [ ] `v0.1` tag and short demo

---

## 5. Out of scope for Week 1 (Days 6–20)

Do **not** start these now:

- multi-producer cart and checkout
- parent order + sub-orders
- sub-order state machine
- anti-waste -40 % dynamic pricing
- seasonality dirty CSV import and badge/filter
- deployment on Render / Neon / Vercel / Cloudflare
- ADR, sprint reports, slides, Docker, Playwright

Scope creep here will cost the Day 5 milestone.

---

## 6. Working rules

- **Daily 15-min sync** at start: yesterday / today / blockers.
- **End-of-day integration:** merge working PRs, run CI, demo what works.
- **Small PRs**, no long-lived branches; review within the day.
- **UML timeboxed:** ~3 h on Day 1, 15–30 min updates after Days 2–4, review on Day 5.
- **If behind, cut UI polish and optional docs first** — never cut auth, catalog, repo, Kanban,
  or the UML draft.
- **Keep the API contract current:** when an endpoint changes, update the contract/schema in the
  same PR so the frontend can adapt.
