# 14 — Diagramme de composants et de paquetages (architecture Semaine 1)

Organisation réelle du dépôt après la Semaine 1 : un frontend React/Vite et un backend
FastAPI/SQLAlchemy, reliés en REST/JSON avec JWT Bearer, plus la base de données, le script de
seed, les migrations Alembic et la CI GitHub Actions. Ce diagramme reflète le **périmètre livré**
(authentification + catalogue public + CRUD producteur) et non le déploiement cible des semaines
suivantes (voir [`06-deploiement.md`](06-deploiement.md)).

## A. Diagramme de composants

```mermaid
flowchart TB
    subgraph BROWSER["Navigateur web"]
        subgraph FRONT["Frontend React 19 · Vite 6 · Tailwind CSS 4"]
            ROUTER["react-router-dom 7<br/>Routes : / · /login · /register · /producteur · *"]
            PAGES["Pages<br/>Home · Login · Register · ProducerDashboard · NotFound"]
            COMPS["Composants partagés<br/>Navbar · ProductCard · ProductForm<br/>ProtectedRoute · Alert · Spinner"]
            STORE["store/auth.js<br/>Zustand 5 + persist localStorage<br/>login · register · logout · refreshMe"]
            CLIENT["api/client.js<br/>apiFetch · ApiError · French error mapping · checkHealth"]
            FORMAT["lib/format.js<br/>formatPrice · formatQuantity · formatUnitPrice · formatDate"]

            ROUTER --> PAGES
            PAGES --> COMPS
            PAGES --> STORE
            PAGES --> CLIENT
            PAGES --> FORMAT
            STORE --> CLIENT
        end
    end

    subgraph BACKEND["Backend FastAPI (backend/)"]
        MAIN["app/main.py<br/>create_app · CORSMiddleware strict<br/>handler DomainError · handler 500"]
        CFG["app/config.py<br/>Settings (env + .env)<br/>DATABASE_URL · SECRET_KEY · CORS_ORIGINS"]

        subgraph ROUTERS["app/routers — couche Routes"]
            HEALTH["health.py<br/>GET /health · GET /api/health"]
            AUTH_R["auth.py<br/>POST /api/auth/register · /login · GET /me"]
            PROD_R["products.py<br/>GET /api/products · /mine · /{id}<br/>POST · PATCH · DELETE"]
        end

        DEPS["app/deps.py<br/>HTTPBearer · get_current_user · require_role"]
        SCHEMAS["app/schemas.py<br/>Pydantic v2 : validation + sérialisation<br/>UserRegister · ProductCreate/Update/Out"]

        subgraph SERVICES["app/services — couche Services"]
            AUTH_S["auth.py<br/>register_user · authenticate_user · build_token_response"]
            PROD_S["products.py<br/>catalogue public · CRUD · prix/quantités<br/>ownership · escape_like"]
            ERR["errors.py<br/>DomainError → 401 / 403 / 404 / 409 / 422"]
        end

        SEC["app/security.py<br/>bcrypt coût 12 · JWT HS256 (exp, iat, sub, role)"]
        MODELS["app/models.py<br/>User · Product · DecimalType · utcnow"]
        ENUMS["app/enums.py<br/>Role · Category · UnitType"]
        DB_MOD["app/database.py<br/>engine · SessionLocal · get_db"]
        SEED["app/scripts/seed.py<br/>upsert 3 comptes + 8 produits (idempotent)"]
        ALEMBIC["alembic/<br/>env.py · 0001_initial.py"]
    end

    subgraph DATA["Données"]
        DB[("SQLite (dev + tests)<br/>PostgreSQL (cible via DATABASE_URL)")]
    end

    subgraph CI["GitHub Actions (.github/workflows/ci.yml)"]
        GH_BE["Backend<br/>ruff check · black --check · pytest (47 tests)"]
        GH_FE["Frontend<br/>npm run lint · format:check · build"]
    end

    BROWSER -->|"HTTPS REST/JSON + Authorization: Bearer JWT"| MAIN
    MAIN --> CFG
    MAIN --> HEALTH
    MAIN --> AUTH_R
    MAIN --> PROD_R
    MAIN --> ERR

    AUTH_R --> DEPS
    PROD_R --> DEPS
    AUTH_R --> AUTH_S
    PROD_R --> PROD_S
    AUTH_R --> SCHEMAS
    PROD_R --> SCHEMAS

    AUTH_S --> SEC
    AUTH_S --> MODELS
    AUTH_S --> SCHEMAS
    AUTH_S --> ERR
    PROD_S --> MODELS
    PROD_S --> SCHEMAS
    PROD_S --> ERR
    DEPS --> SEC
    DEPS --> MODELS
    DEPS --> ERR

    MODELS --> ENUMS
    MODELS --> DB_MOD
    AUTH_S --> DB_MOD
    PROD_S --> DB_MOD
    SEED --> MODELS
    SEED --> DB_MOD
    ALEMBIC --> MODELS
    DB_MOD --> DB
    SEED --> DB
    ALEMBIC --> DB

    GH_BE -.->|"lint + format + tests"| BACKEND
    GH_FE -.->|"lint + format + build"| FRONT
```

## B. Paquetages backend et responsabilités

| Paquetage / module | Rôle | Dépend de |
| --- | --- | --- |
| `app/main.py` | Fabrique FastAPI, CORS depuis `Settings`, handlers d'erreurs, montage des routers | `config`, `routers`, `services.errors` |
| `app/config.py` | `Settings` pydantic-settings (env + `backend/.env`), validation `SECRET_KEY` ≥ 32 octets, parsing `CORS_ORIGINS` | — |
| `app/database.py` | `Base`, engine SQLAlchemy (SQLite `check_same_thread=False`), `SessionLocal`, `get_db` | `config` |
| `app/enums.py` | Enums partagés `Role`, `Category`, `UnitType` (StrEnum) | — |
| `app/models.py` | Tables `users` / `products`, `DecimalType`, `enum_column`, `utcnow` | `database`, `enums` |
| `app/schemas.py` | Contrats Pydantic v2 d'entrée/sortie, validations métier de forme | `enums` |
| `app/security.py` | Hachage bcrypt (coût 12), création/décodage JWT HS256 | `config`, `enums`, `services.errors` |
| `app/deps.py` | `HTTPBearer(auto_error=False)`, `get_current_user`, fabrique `require_role` | `database`, `models`, `security`, `services.errors` |
| `app/routers/health.py` | Sondes `/health` et `/api/health` sans accès base | — |
| `app/routers/auth.py` | `POST /register`, `POST /login`, `GET /me` | `deps`, `schemas`, `services.auth` |
| `app/routers/products.py` | Catalogue public, `/mine`, CRUD producteur | `deps`, `enums`, `schemas`, `services.products` |
| `app/services/auth.py` | Unicité email, vérification bcrypt, émission `TokenOut` | `models`, `schemas`, `security`, `services.errors` |
| `app/services/products.py` | Règles pures prix/quantités, filtres catalogue, ownership, soft delete | `models`, `schemas`, `services.errors` |
| `app/services/errors.py` | Hiérarchie `DomainError` (400/401/403/404/409/422) | — |
| `app/scripts/seed.py` | Upsert idempotent des comptes de démo et produits | `models`, `security`, `services.products` |
| `alembic/versions/0001_initial.py` | Migration initiale `users` + `products` + index | `models.DecimalType` |

## C. Paquetages frontend et responsabilités

| Module / dossier | Rôle |
| --- | --- |
| `src/main.jsx` | Point d'entrée React, montage de `App` dans `#root`, import `index.css` |
| `src/App.jsx` | `Layout` (Navbar + footer), routes, bannière cold-start `/health` (> 2,5 s), `refreshMe` au démarrage |
| `src/pages/Home.jsx` | Catalogue public, recherche, filtre catégorie, pagination 24, états loading / erreur / vide |
| `src/pages/Login.jsx` / `Register.jsx` | Formulaires d'authentification, préremplissage des comptes de démo (login) |
| `src/pages/ProducerDashboard.jsx` | Liste `/api/products/mine`, création / édition / désactivation / réactivation, gestion 401 |
| `src/pages/NotFound.jsx` | Page 404 pour toute route inconnue |
| `src/components/ProtectedRoute.jsx` | Redirige vers `/login` si non connecté, page « Accès réservé » si rôle insuffisant |
| `src/components/ProductForm.jsx` | Formulaire contrôlé création/édition (indices `step` selon `unite` / `poids`) |
| `src/components/Navbar.jsx`, `ProductCard.jsx`, `Alert.jsx`, `Spinner.jsx` | Navigation, carte produit, alertes, indicateur de chargement |
| `src/store/auth.js` | Store Zustand persisté (`panierlocal-auth`), synchronise `setAuthToken`, purge sur 401 |
| `src/api/client.js` | Unique point d'entrée HTTP : `VITE_API_URL`, Bearer, mapping erreurs français, `checkHealth` |
| `src/lib/format.js` | Formatage français : prix DA, quantités `unité(s)` / `kg`, dates JJ/MM/AAAA |

## D. Règle de dépendance et conventions

- **Backend** : `routers → services → models` ; `schemas` est utilisé aux frontières (entrée
  routers, sortie services/routers). Aucun import de FastAPI dans `services/` ; aucune logique
  métier dans `routers/`. Les erreurs métier traversent les couches sous forme de `DomainError`
  et sont traduites une seule fois dans `main.py`.
- **Frontend** : `pages → components` ; tous les appels réseau passent par `api/client.js` ;
  seul `store/auth.js` gère le token et sa persistance ; le formatage d'affichage est centralisé
  dans `lib/format.js`.
- **Configuration** : aucun secret dans le dépôt ; `backend/.env.example` et
  `frontend/.env.example` documentent les variables ; `backend/.env` et `frontend/.env` sont
  ignorés par `.gitignore`.
- **Tests** : `backend/tests/` isole l'environnement avant import de l'app (base SQLite en
  mémoire, `get_db` surchargé) ; 29 tests unitaires (règles produit, schémas, sécurité) et
  18 tests d'intégration (auth, produits, seed) = **47 tests**.
- **CI** : `.github/workflows/ci.yml` exécute les vérifications backend et frontend sur chaque
  push / pull request vers `main`.
