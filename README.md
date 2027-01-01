# 🧺 PanierLocal — DZ-Fellah Lite

> Marketplace en circuit court : les petits producteurs algériens rencontrent directement les
> consommateurs, avec un panier multi-producteurs, des commandes ventilées par ferme et une règle
> anti-gaspi automatique.

[![CI](https://github.com/yaniis26hsn/FellahDZ/actions/workflows/ci.yml/badge.svg)](https://github.com/yaniis26hsn/FellahDZ/actions/workflows/ci.yml)

**Projet 9 — Génie Logiciel 2026** · Équipe de 2 · Sprint 1 (backend complet, v0.2)

| Membre | Rôle | Périmètre |
| --- | --- | --- |
| **Yanis Hassaini** | Backend + DevOps | `backend/` : FastAPI, SQLAlchemy, auth JWT/bcrypt, catalogue, migrations, seed, tests, CI |
| **Ameur Yacine** | Frontend | `frontend/` : React + Vite + Tailwind + Zustand, pages, états de chargement/erreur |
| **Ensemble** | UML & documentation | 15 diagrammes UML (`uml/` : 6 de conception + 9 détaillés), README, contrat d'API, revues de PR |

**Kanban :** [PanierLocal (FellahDZ) — GitHub Project](https://github.com/users/yaniis26hsn/projects/1)

### Liens en ligne

| Service | URL |
| --- | --- |
| Frontend (Vercel) | <https://fellahdz-three.vercel.app> |
| Backend (Render) | <https://fellahdzapi.onrender.com> |
| Swagger | <https://fellahdzapi.onrender.com/docs> |
| Santé | <https://fellahdzapi.onrender.com/health> |

> Le backend Render est sur l'offre gratuite : le premier appel peut prendre 30 à 60 s (cold start).

---

## 1. État du projet — Sprint 1

### Backend disponible (v0.2)

- **Authentification** : inscription (client ou producteur, `farm_name` obligatoire pour un
  producteur), connexion, profil `/me`, mot de passe hashé avec **bcrypt**, jeton **JWT HS256**
  avec expiration, rôles `client` / `producteur`.
- **Catalogue public** : produits actifs, recherche plein texte (nom + description, insensible à la
  casse), filtres catégorie, producteur et **`season=true`** (produits de saison), pagination
  (`limit` / `offset`).
- **Espace producteur** : créer, modifier, désactiver (suppression logique) et réactiver ses
  propres produits ; contrôle de rôle (`403`) et de propriété (`404` pour un produit d'un autre
  producteur). Règle de typologie : un produit `unite` impose un stock et un seuil entiers, un
  produit `poids` accepte les décimaux (kg).
- **Panier serveur** (`/api/cart`) : un panier par client, ajout/fusion, modification et retrait
  d'articles, typologie `unite` (entier) / `poids` (kg décimal), contrôle du stock et isolation
  entre clients (`404` hors propriétaire).
- **Checkout atomique** (`POST /api/orders`) : 1 commande parente + N sous-commandes (une par
  producteur), verrouillage des produits (`SELECT ... FOR UPDATE` sur PostgreSQL), instantanés de
  prix/remise dans `sub_order_items`, décrément du stock et vidage du panier dans une seule
  transaction (rollback complet sur `422`/`409`).
- **Sous-commandes** (`/api/suborders`) : liste filtrée par statut pour le producteur propriétaire
  et machine à états `en_attente → acceptee → en_preparation → prete → livree` / `refusee`
  (`409` sur transition interdite, `404` pour une sous-commande d'un autre producteur, `403` pour
  un client). Statut de la commande parente dérivé dynamiquement.
- **Anti-gaspi dynamique** : `is_fresh`, `harvest_date` > 48 h (strict) et `stock >
  waste_threshold` (strict) → `-40 %` recalculé à chaque lecture (catalogue, panier) et au
  checkout, jamais stocké sur `Product`.
- **Saisonnalité** : CSV « sale » versionné (`backend/data/saisons_algerie.csv`), import/nettoyage
  idempotent (NFKD, casse, accents, ponctuation, doublons fusionnés, mois en chiffres ou noms
  français, rapport des lignes rejetées), endpoint `/api/seasonality`, champ `is_seasonal` et
  filtre `season=true`.
- **Base de données** : migrations Alembic `0001_initial` (`users`, `products`) et
  `0002_cart_orders_seasonality` (`carts`, `cart_items`, `orders`, `sub_orders`,
  `sub_order_items`, `seasonal_calendar`), seed idempotent (3 comptes, 8 produits réalistes,
  saisons nettoyées).
- **Qualité** : `ruff`, `black`, `pytest` (98 tests : unitaires + intégration), ESLint, Prettier,
  build Vite, CI GitHub Actions.

### Frontend actuel

- Catalogue + recherche + filtre catégorie, connexion, inscription, tableau de bord producteur
  (liste + formulaire création/édition + activation/désactivation), routes protégées, spinners,
  messages d'erreur visibles, bannière d'attente au démarrage à froid (`GET /health` au-delà de
  ~2,5 s), mise en page responsive.
- Les écrans panier/commandes fonctionnent encore avec un stockage local de démonstration ; le
  branchement sur les endpoints `/api/cart` et `/api/orders` est l'étape suivante côté frontend.

### Planifié pour la suite (Sprint 2)

| Fonctionnalité | Échéance indicative |
| --- | --- |
| Branchement frontend panier/commandes sur l'API et écran producteur des sous-commandes | Sprint 2 |
| Déploiement gratuit (Neon/Supabase, Render, Vercel/Cloudflare Pages), durcissement sécurité | Jours 11–15 |
| Documentation finale, ADR, rapports de sprint, slides et soutenance | Jours 16–20 |

Le détail de la semaine 1 est dans [`roadmap/week1.md`](roadmap/week1.md), le plan complet dans
[`plan/PLAN_20_JOURS.md`](plan/PLAN_20_JOURS.md) et le cahier des charges dans `project/`.

---

## 2. Architecture

```text
backend/                     # Membre A — API FastAPI
  app/
    main.py                  # application, CORS, gestionnaires d'erreurs
    config.py                # pydantic-settings (DATABASE_URL, SECRET_KEY, ...)
    database.py              # moteur, session, Base, dépendance get_db
    enums.py                 # Role, Category, UnitType, SubOrderStatus, OrderStatus
    models.py                # User, Product, Cart, Order, SubOrder, SubOrderItem, SeasonalCalendar
    schemas.py               # validation Pydantic v2 (entrée/sortie)
    security.py              # bcrypt + JWT
    deps.py                  # get_current_user, require_role
    routers/                 # health, auth, products, seasonality, cart, orders, suborders
    services/                # errors, auth, products, pricing, quantity, cart, orders,
                             # order_state, suborders, seasonality
    scripts/                 # seed.py + import_seasons.py (idempotents)
  data/                      # saisons_algerie.csv (CSV « sale » des saisons)
  alembic/                   # migrations 0001_initial + 0002_cart_orders_seasonality
  tests/                     # test_unit_*.py + test_integration_*.py
  requirements.txt, requirements-dev.txt, pyproject.toml, alembic.ini, .env.example

frontend/                    # Membre B — SPA React
  src/
    api/client.js            # client HTTP unique (VITE_API_URL, erreurs normalisées)
    store/auth.js            # store Zustand persisté (token + profil)
    lib/format.js            # formats FR (DA, quantités, dates, libellés)
    components/              # Navbar, ProductCard, ProductForm, Alert, Spinner, ProtectedRoute
    pages/                   # Home, Login, Register, ProducerDashboard, NotFound
    App.jsx, main.jsx, index.css
  .env.example, package.json, package-lock.json, vite.config.js, eslint.config.js, .prettierrc.json

uml/                         # 15 diagrammes UML (Mermaid : 6 conception + 9 détaillés) + README
plan/API_CONTRACT.md         # contrat d'API détaillé (Semaine 1)
roadmap/week1.md             # feuille de route détaillée de la Semaine 1
```

**Couches backend :** `routers` (HTTP + validation) → `services` (logique métier, erreurs domaine)
→ `models` (SQLAlchemy 2). Les montants et quantités utilisent `Decimal` de bout en bout et sont
sérialisés en **chaînes** dans le JSON (`"1200.00"`, `"60.500"`). Sur SQLite, `DecimalType` stocke
les valeurs en texte à échelle fixe (exactitude) ; sur PostgreSQL, en `NUMERIC(p, s)`.
Les changements de schéma passent par Alembic (`create_all` n'est utilisé que dans les tests).

---

## 3. Démarrage rapide

**Prérequis :** Python 3.12+ (testé avec 3.13), Node.js 20+ (testé avec 24) et npm. SQLite suffit en
local ; PostgreSQL est utilisé en production via `DATABASE_URL`.

### 3.1 Backend (PowerShell, depuis la racine)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Éditez .env : remplacez SECRET_KEY par une valeur aléatoire de 32+ caractères :
python -c "import secrets; print(secrets.token_urlsafe(48))"
alembic upgrade head
python -m app.scripts.seed
python -m app.scripts.import_seasons   # optionnel : le seed importe déjà les saisons
python -m uvicorn app.main:app --reload --port 8000
```

Sous macOS/Linux : `source .venv/bin/activate` et `cp .env.example .env`.

- API : `http://localhost:8000` · Swagger : `http://localhost:8000/docs` · Santé :
  `http://localhost:8000/health` et `/api/health`.
- **Variables d'environnement requises** (dans `backend/.env`) : `DATABASE_URL`,
  `SECRET_KEY` (≥ 32 octets), `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS` (liste d'origines
  séparées par des virgules, ex. `http://localhost:5173,http://127.0.0.1:5173`).
- Le seed est ré-exécutable sans créer de doublons ; il nécessite la migration appliquée.

### 3.2 Frontend (dans un second terminal)

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

- Application : `http://localhost:5173` (Vite est configuré sur le port 5173 strict).
- `VITE_API_URL` (dans `frontend/.env`) pointe vers l'API, sans slash final
  (`http://localhost:8000` en local).

### 3.3 Comptes de démonstration

| Rôle | Email | Mot de passe | Exploitation |
| --- | --- | --- | --- |
| Client | `client@panierlocal.dz` | `Client123!` | — |
| Producteur | `producteur@panierlocal.dz` | `Prod123!` | Ferme El Baraka |
| Producteur | `producteur2@panierlocal.dz` | `Prod123!` | Jardins de la Mitidja |

Le seed crée 8 produits (2 à l'unité, 6 au poids) répartis entre les deux producteurs et les trois
catégories, ainsi que le calendrier des saisons nettoyé. Les « Tomates de campagne » (récoltées
depuis 72 h, stock au-dessus du seuil) illustrent la remise anti-gaspi `-40 %`. Ces identifiants
sont uniquement des données de démonstration.

### 3.4 Parcours de démonstration (Sprint 1 — backend via Swagger `/docs` ou HTTP)

1. `GET /api/products` → catalogue public (recherche, catégorie, producteur, `season=true`) ;
   vérifier `discount_percent: 40` / `final_unit_price` sur les tomates et `is_seasonal` selon le
   mois.
2. Se connecter en client (`client@panierlocal.dz`) → `POST /api/cart/items` avec 1,5 kg de tomates
   et 2 pots de miel d'un autre producteur.
3. `POST /api/orders` → `201` avec 1 commande parente et 2 sous-commandes indépendantes ;
   le stock est décrémenté et le panier vidé.
4. Se connecter en producteur → `GET /api/suborders`, puis
   `PATCH /api/suborders/{id}/status` pour accepter puis faire évoluer sa sous-commande ; une
   transition interdite renvoie `409`.
5. En client, `GET /api/orders/{id}` montre le statut parent dérivé (`en_attente` → `en_cours` →
   `livree` / `refusee`).

---

## 4. API — résumé

Contrat complet (schémas, exemples, codes d'erreur) : [`plan/API_CONTRACT.md`](plan/API_CONTRACT.md).
Documentation interactive générée par FastAPI : `/docs` (Swagger) et `/redoc`.

| Méthode | Endpoint | Auth | Rôle | Description |
| --- | --- | --- | --- | --- |
| `GET` | `/health`, `/api/health` | — | — | Vérification de santé (sans base de données) |
| `POST` | `/api/auth/register` | — | — | Créer un compte, renvoie un JWT + le profil (`201`) |
| `POST` | `/api/auth/login` | — | — | Connexion, renvoie un JWT + le profil (`200`) |
| `GET` | `/api/auth/me` | Bearer | client / producteur | Profil courant |
| `GET` | `/api/products` | — | — | Catalogue actif : `q`, `category`, `producer_id`, `season`, `limit`, `offset` |
| `GET` | `/api/products/mine` | Bearer | producteur | Tous ses produits, y compris désactivés |
| `GET` | `/api/products/{id}` | — | — | Détail d'un produit actif |
| `POST` | `/api/products` | Bearer | producteur | Créer un produit (`201`) |
| `PATCH` | `/api/products/{id}` | Bearer | producteur propriétaire | Modifier / réactiver (`is_active: true`) |
| `DELETE` | `/api/products/{id}` | Bearer | producteur propriétaire | Désactivation logique (`204`) |
| `GET` | `/api/seasonality` | — | — | Calendrier des saisons nettoyé |
| `GET` | `/api/cart` | Bearer | client | Panier du client connecté |
| `POST` | `/api/cart/items` | Bearer | client | Ajouter un produit au panier (`201`) |
| `PATCH` | `/api/cart/items/{id}` | Bearer | client propriétaire | Modifier la quantité d'une ligne |
| `DELETE` | `/api/cart/items/{id}` | Bearer | client propriétaire | Retirer une ligne (`204`) |
| `POST` | `/api/orders` | Bearer | client | Checkout atomique : 1 commande + N sous-commandes (`201`) |
| `GET` | `/api/orders` | Bearer | client | Commandes du client connecté |
| `GET` | `/api/orders/{id}` | Bearer | client propriétaire | Détail d'une commande |
| `GET` | `/api/suborders` | Bearer | producteur | Sous-commandes du producteur (`status` optionnel) |
| `PATCH` | `/api/suborders/{id}/status` | Bearer | producteur propriétaire | Transition de statut (`409` si interdite) |

**Erreurs :** `401` (JWT absent/invalide/expiré), `403` (mauvais rôle), `404` (ressource absente
ou n'appartenant pas au propriétaire), `409` (email déjà utilisé, stock insuffisant, transition
interdite), `422` (validation Pydantic, quantité invalide, panier vide, produit indisponible).
Format : `{"detail": "message en français"}` ou liste d'erreurs Pydantic pour `422`.

---

## 5. Qualité, tests et CI

### Backend (depuis `backend/`, venv activé)

```powershell
ruff check app tests
black --check app tests
python -m pytest
```

- **98 tests** : tests unitaires (bcrypt/JWT, règles de quantité/arrondi, pricing anti-gaspi,
  typologie des quantités, machine à états, nettoyage CSV des saisons, schémas Pydantic) et tests
  d'intégration (auth, RBAC, CRUD produits + ownership, filtres catalogue et `season`, CORS, seed
  idempotent, panier/ownership, checkout multi-producteurs + rollback, sous-commandes et
  transitions, import des saisons) sur une base SQLite temporaire en mémoire.
- Les tests surchargent `DATABASE_URL` et `SECRET_KEY` **avant** d'importer l'application
  (`tests/conftest.py`) et ne touchent jamais la base de développement.
- Formatage : `black app tests` ; lint : `ruff check app tests`.

### Base de données (depuis `backend/`)

```powershell
alembic upgrade head
alembic current
alembic revision --autogenerate -m "describe change"
```

La migration `0001_initial` crée `users` et `products` ; `0002_cart_orders_seasonality` ajoute
`carts`, `cart_items`, `orders`, `sub_orders`, `sub_order_items` et `seasonal_calendar`. La
séquence `upgrade head` / `downgrade base` / `upgrade head` a été vérifiée sur SQLite. Le CSV des
saisons s'importe aussi indépendamment : `python -m app.scripts.import_seasons`.

### Frontend (depuis `frontend/`)

```powershell
npm run lint
npm run format:check   # appliquer le formatage : npm run format
npm run build
```

### Intégration continue

`.github/workflows/ci.yml` exécute sur chaque push/PR vers `main` :

- **Backend** : Python 3.12, `pip install -r requirements-dev.txt`, `ruff check`, `black --check`,
  `python -m pytest` (répertoire `backend/`).
- **Frontend** : Node 22, `npm ci`, `npm run lint`, `npm run format:check`, `npm run build`
  (répertoire `frontend/`).

---

## 6. Données et sécurité

- Tables : `users` (`email` unique, `role` avec contrainte `CHECK`, `farm_name`), `products`
  (`producer_id` FK, `category`, `unit_type`, `price_per_unit`, `stock`, `is_fresh`,
  `harvest_date`, `waste_threshold`, `is_active`, horodatages), `carts` / `cart_items` (un panier
  par client, quantité `Decimal`, unicité `(cart_id, product_id)`), `orders` (`reference` unique,
  totaux), `sub_orders` (statut + totaux par producteur), `sub_order_items` (instantanés
  nom/unité/quantité/prix/remise), `seasonal_calendar` (`normalized_name` unique, mois 1–12).
  Index sur les clés étrangères et colonnes filtrées (`users.email`, `products.name`,
  `(producer_id, is_active)`, `(category, is_active)`, `carts.client_id` unique,
  `orders.reference` unique, `(orders.client_id, created_at)`, `(sub_orders.producer_id, status)`,
  `sub_orders.status`, `seasonal_calendar.normalized_name` unique).
- Relations chargées avec `joinedload`/`selectinload` (catalogue, `/mine`, panier, commandes,
  sous-commandes) pour éviter les N+1 ; le petit calendrier des saisons est chargé une fois par
  requête.
- Checkout : transaction unique avec `SELECT ... FOR UPDATE` sur les produits sous PostgreSQL ;
  en cas d'erreur (`422`/`409`), rollback complet (stock et panier inchangés).
- Aucun secret dans le dépôt : `.env` est ignoré, `.env.example` documente les variables.
- CORS restreint aux origines de `CORS_ORIGINS` ; validation Pydantic sur toutes les entrées ;
  ORM SQLAlchemy uniquement ; les erreurs internes ne divulguent aucune trace.
- Les jetons JWT sont conservés dans `localStorage` via le store Zustand pour ce MVP (choix simple
  assumé pour la Semaine 1, à durcir ultérieurement si besoin).

---

## 7. UML et documentation

- [`uml/README.md`](uml/README.md) — index des **15 diagrammes UML** (Mermaid) : 6 diagrammes de
  conception (`01`–`06` : cas d'utilisation, classes, séquence de validation de commande,
  états-transitions de sous-commande, activité anti-gaspi + saisonnalité, déploiement) et
  9 diagrammes détaillés de l'implémentation Semaine 1 (`07`–`15`).
- [`plan/API_CONTRACT.md`](plan/API_CONTRACT.md) — contrat d'API de la Semaine 1.
- [`plan/ADR.md`](plan/ADR.md), [`plan/DEPLOYMENT.md`](plan/DEPLOYMENT.md),
  [`plan/SPRINT_1.md`](plan/SPRINT_1.md), [`plan/SPRINT_2.md`](plan/SPRINT_2.md),
  [`plan/UML.md`](plan/UML.md) — documentation technique et de gestion.
- Suivi : [`roadmap/week1.md`](roadmap/week1.md), [`plan/PLAN_20_JOURS.md`](plan/PLAN_20_JOURS.md).

---

## 8. Organisation d'équipe

- **Branches** : `feat/<sujet>` ou `fix/<sujet>`, jamais de commit direct sur `main`.
- **Pull Requests** relues par l'autre membre, fusion uniquement quand la CI est verte.
- **Commits** conventionnels : `feat:`, `fix:`, `docs:`, `test:`, `chore:`.
- **Point quotidien de 15 min** : fait hier / prévu aujourd'hui / blocages.
- **Règle d'or** : si le temps manque, réduire la finition UI — jamais l'auth, le catalogue, la
  CI, le Kanban ou le brouillon UML.

## Aperçu de l'interface

| Catalogue | Calendrier des saisons |
| --- | --- |
| ![Catalogue](docs/captures/catalogue.png) | ![Saisons](docs/captures/saisons.png) |

| Panier | Commandes du producteur |
| --- | --- |
| ![Panier](docs/captures/panier.png) | ![Commandes](docs/captures/commandes.png) |

Tests du frontend : `cd frontend && npm test`
