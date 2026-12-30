# 🧺 PanierLocal — DZ-Fellah Lite

> Marketplace en circuit court : les petits producteurs algériens rencontrent directement les
> consommateurs, avec un panier multi-producteurs, des commandes ventilées par ferme et une règle
> anti-gaspi automatique.

[![CI](https://github.com/yaniis26hsn/FellahDZ/actions/workflows/ci.yml/badge.svg)](https://github.com/yaniis26hsn/FellahDZ/actions/workflows/ci.yml)

**Projet 9 — Génie Logiciel 2026** · Équipe de 2 · Semaine 1 (jalon `v0.1`)

| Membre | Rôle | Périmètre |
| --- | --- | --- |
| **Yanis Hassaini** | Backend + DevOps | `backend/` : FastAPI, SQLAlchemy, auth JWT/bcrypt, catalogue, migrations, seed, tests, CI |
| **Ameur Yacine** | Frontend | `frontend/` : React + Vite + Tailwind + Zustand, pages, états de chargement/erreur |
| **Ensemble** | UML & documentation | 15 diagrammes UML (`uml/` : 6 de conception + 9 détaillés), README, contrat d'API, revues de PR |

**Kanban :** [PanierLocal (FellahDZ) — GitHub Project](https://github.com/users/yaniis26hsn/projects/1)

---

## 1. État du projet — Semaine 1

### Disponible aujourd'hui (v0.1)

- **Authentification** : inscription (client ou producteur, `farm_name` obligatoire pour un
  producteur), connexion, profil `/me`, mot de passe hashé avec **bcrypt**, jeton **JWT HS256**
  avec expiration, rôles `client` / `producteur`.
- **Catalogue public** : produits actifs, recherche plein texte (nom + description, insensible à la
  casse), filtre catégorie, filtre producteur, pagination (`limit` / `offset`).
- **Espace producteur** : créer, modifier, désactiver (suppression logique) et réactiver ses
  propres produits ; contrôle de rôle (`403`) et de propriété (`404` pour un produit d'un autre
  producteur). Règle de typologie : un produit `unite` impose un stock et un seuil entiers, un
  produit `poids` accepte les décimaux (kg).
- **Base de données** : migration Alembic initiale (`users`, `products`, index, contraintes),
  seed idempotent (3 comptes + 8 produits réalistes).
- **Frontend** : catalogue + recherche + filtre catégorie, connexion, inscription, tableau de bord
  producteur (liste + formulaire création/édition + activation/désactivation), routes protégées,
  spinners, messages d'erreur visibles, bannière d'attente au démarrage à froid (`GET /health`
  au-delà de ~2,5 s), mise en page responsive.
- **Qualité** : `ruff`, `black`, `pytest` (47 tests : unitaires + intégration), ESLint, Prettier,
  build Vite, CI GitHub Actions.

### Planifié pour les jours 6–20 (pas encore implémenté)

| Fonctionnalité | Échéance indicative |
| --- | --- |
| Panier multi-producteurs et checkout atomique | Jours 6–7 |
| 1 commande parente + N sous-commandes indépendantes, instantanés de prix | Jours 7–8 |
| Machine à états des sous-commandes (`en_attente → acceptee → en_preparation → prete → livree` / `refusee`) | Jour 8 |
| Remise anti-gaspi dynamique **-40 %** (frais, récolte > 48 h, stock > seuil) | Jour 9 |
| Import et nettoyage du CSV de saisonnalité, badge « Produit de saison », filtre `season` | Jour 10 |
| Déploiement gratuit (Neon/Supabase, Render, Vercel/Cloudflare Pages), ADR, rapports de sprint, slides | Jours 11–20 |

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
    enums.py                 # Role, Category, UnitType
    models.py                # User, Product, DecimalType portable
    schemas.py               # validation Pydantic v2 (entrée/sortie)
    security.py              # bcrypt + JWT
    deps.py                  # get_current_user, require_role
    routers/                 # health.py, auth.py, products.py
    services/                # errors.py, auth.py, products.py (logique métier)
    scripts/seed.py          # comptes + produits de démonstration (idempotent)
  alembic/                   # migration initiale 0001_initial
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
catégories. Ces identifiants sont uniquement des données de démonstration.

### 3.4 Parcours de démonstration (Semaine 1)

1. Ouvrir `http://localhost:5173` → catalogue public chargé depuis l'API (recherche + catégorie).
2. Se connecter avec le compte producteur → « Espace producteur » → créer un produit (essayer un
   stock décimal `1.5` pour un produit « à l'unité » → erreur `422` affichée) → le produit apparaît
   dans la liste.
3. Se déconnecter, se connecter en client (ou rester anonyme) → le nouveau produit est visible dans
   le catalogue après actualisation/recherche.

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
| `GET` | `/api/products` | — | — | Catalogue actif : `q`, `category`, `producer_id`, `limit`, `offset` |
| `GET` | `/api/products/mine` | Bearer | producteur | Tous ses produits, y compris désactivés |
| `GET` | `/api/products/{id}` | — | — | Détail d'un produit actif |
| `POST` | `/api/products` | Bearer | producteur | Créer un produit (`201`) |
| `PATCH` | `/api/products/{id}` | Bearer | producteur propriétaire | Modifier / réactiver (`is_active: true`) |
| `DELETE` | `/api/products/{id}` | Bearer | producteur propriétaire | Désactivation logique (`204`) |

**Erreurs :** `401` (JWT absent/invalide/expiré), `403` (mauvais rôle), `404` (ressource absente
ou n'appartenant pas au producteur), `409` (email déjà utilisé), `422` (validation Pydantic ou
règle métier, ex. stock décimal pour `unite`). Format : `{"detail": "message en français"}` ou
liste d'erreurs Pydantic pour `422`.

---

## 5. Qualité, tests et CI

### Backend (depuis `backend/`, venv activé)

```powershell
ruff check app tests
black --check app tests
python -m pytest
```

- **47 tests** : 29 tests unitaires (bcrypt/JWT, règles de quantité et d'arrondi, schémas Pydantic)
  et 18 tests d'intégration (auth, RBAC, CRUD produits + ownership, filtres catalogue, CORS, seed
  idempotent) sur une base SQLite temporaire en mémoire.
- Les tests surchargent `DATABASE_URL` et `SECRET_KEY` **avant** d'importer l'application
  (`tests/conftest.py`) et ne touchent jamais la base de développement.
- Formatage : `black app tests` ; lint : `ruff check app tests`.

### Base de données (depuis `backend/`)

```powershell
alembic upgrade head
alembic current
alembic revision --autogenerate -m "describe change"
```

La migration `0001_initial` crée `users` et `products`, et sa descente (`alembic downgrade base`)
supprime les deux tables ; la séquence upgrade/downgrade/upgrade a été vérifiée sur SQLite.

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
  `harvest_date`, `waste_threshold`, `is_active`, horodatages). Index : `users.email` (unique),
  `products.name`, `(producer_id, is_active)`, `(category, is_active)`.
- Relations chargées en une requête avec `joinedload` (pas de N+1 sur le catalogue ni `/mine`).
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
