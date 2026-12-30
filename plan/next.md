# Next steps — PanierLocal (DZ-Fellah Lite)

Week 1 is functionally done, so the next step is **closing the v0.1 milestone cleanly, then
starting Day 6: the unified server-side cart**.

## 1. Quick Week 1 wrap-up (before coding)

- **README cleanup**: fill member names + public Kanban link, replace stale
  `plan/PLAN_20_JOURS.md` links with `docs/PLAN_20_JOURS.md`, and update the “6 diagrammes UML”
  mentions (you now have 6 design + 9 detailed).
- **Old docs notice**: `docs/UML.md`, `docs/ADR.md`, `docs/DEPLOYMENT.md`, `docs/SPRINT_*.md`
  still come from the abandoned base — either rewrite `docs/UML.md` to link `uml/` or mark them
  clearly as TODO for Days 13–17.
- **Security**: `trello/accessAndJOIN.txt` (Trello invite link) is now tracked in
  `34cca62`/`009ad94`. Revoke that invite link and untrack the file
  (`git rm --cached trello/accessAndJOIN.txt`, add to `.gitignore`).
- **Milestone**: check CI is green on `009ad94`, create the Day 6–10 Kanban tickets, and tag
  `v0.1`.
- **Workflow**: start Week 2 on a `feat/cart` branch with a PR (the plan requires feature
  branches + reviewed PRs).

## 2. Next coding step — Day 6: panier unifié

### Backend (M1)

- Models `Cart` (one per client) + `CartItem` (`cart_id`, `product_id`, `quantity` Decimal) +
  Alembic migration `0002`.
- Rules: quantity > 0; `unite` → integer only, `poids` → decimal kg; product must exist and be
  active; ownership scoped to the current client (can never read/modify another cart).
- Endpoints under `/api/cart`: get cart, add item, update quantity, remove item; `422` for
  invalid quantities, `401/403/404` consistent with existing error format.
- Unit tests for quantity typing + integration tests for cart ownership and invalid quantities.

### Frontend (M2)

- Cart page grouped by producer, add-to-cart from product cards, quantity input respecting
  `unite`/`poids`, update/remove, loading/error/empty states.
- Update `docs/API_CONTRACT.md` alongside the endpoints.

## 3. After Day 6 (Days 7–10)

- **Day 7**: atomic checkout → 1 parent `Order` + N `SubOrder` (one per producer), price
  snapshot, stock decrement, clear cart.
- **Day 8**: `SubOrder` state machine + producer dashboard, dynamic anti-waste **-40 %** pricing.
- **Day 9**: dirty seasonality CSV + import/cleanup script + “Produit de saison” badge/filter.
- **Day 10**: tests, green CI, `docs/SPRINT_1.md`, tag.
