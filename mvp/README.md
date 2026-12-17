# PanierLocal (DZ-Fellah Lite) — Circuit court & commandes groupées

[![CI](https://github.com/OWNER/REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/OWNER/REPO/actions/workflows/ci.yml)

**Pitch** : marketplace simplifiée reliant petits producteurs locaux et consommateurs en circuit
court, centrée sur la **commande multi-producteurs** et la **lutte contre le gaspillage**.

> Remplacez `OWNER/REPO` dans le badge ci-dessus par votre dépôt GitHub après le premier push.

## Liens de démonstration

| Élément | URL |
| --- | --- |
| Frontend (Vercel / Cloudflare Pages) | _à compléter après déploiement_ |
| API Backend (Render) | _à compléter après déploiement_ |
| Documentation API Swagger | `https://<backend>/docs` |

## Fonctionnalités du MVP

- **Authentification JWT** avec deux rôles : `client` et `producteur` (mots de passe hachés bcrypt).
- **Catalogue de produits par producteur** : création, modification, désactivation ; recherche,
  filtre par catégorie et filtre « De saison ».
- **Panier unifié multi-producteurs** : un seul panier peut contenir des produits de plusieurs fermes.
- **Ventilation des commandes** : la validation du panier crée **1 commande globale** et
  **N sous-commandes indépendantes** (une par producteur).
- **Typologie hétérogène** : produits vendus **à l'unité** (quantité entière) ou **au poids**
  (quantité décimale en kg, ex. `1.5 kg`).
- **Remise anti-gaspi dynamique (-40 %)** : tout produit frais dont la date de récolte dépasse
  48 h et dont le stock est supérieur au seuil défini bénéficie automatiquement d'une remise
  calculée à la volée (aucun cron job).
- **Calendrier des saisons** : script d'import/nettoyage d'un CSV « sale » (casse incohérente,
  espaces superflus, doublons, accents) alimentant le badge **« Produit de saison »** et le filtre
  de la page d'accueil.
- **Tableau de bord producteur** : gestion du catalogue et suivi des sous-commandes selon une
  machine à états (`en_attente → acceptee → en_preparation → prete → livree`, ou `refusee`).
- **Tableau des commandes client** ventilé par producteur, avec détail des remises.
- **Gestion du cold start** : route `GET /health` légère + message d'attente côté frontend.

## Stack technique

| Couche | Technologie |
| --- | --- |
| Backend | Python, FastAPI, SQLAlchemy 2, Pydantic v2, PyJWT, bcrypt |
| Base de données | SQLite en local/tests, PostgreSQL (Neon / Supabase) en production |
| Frontend | React 19 + Vite, React Router, Zustand, Tailwind CSS 4 |
| Qualité | ruff + black (backend), ESLint + Prettier (frontend), pytest |
| CI/CD | GitHub Actions (lint + format + tests + build) |
| Hébergement gratuit | Vercel / Cloudflare Pages (frontend), Render (backend), Neon (PostgreSQL) |

## Comptes de démonstration (après seeding)

| Rôle | Email | Mot de passe |
| --- | --- | --- |
| Client | `client@panierlocal.dz` | `Client123!` |
| Producteur (Ferme El Baraka) | `producteur@panierlocal.dz` | `Prod123!` |
| Producteur (Jardins de la Mitidja) | `producteur2@panierlocal.dz` | `Prod123!` |

## Démarrage local

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows : .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
python -m app.scripts.seed --reset
python -m uvicorn app.main:app --reload --port 8000
```

- API : <http://localhost:8000>
- Documentation Swagger : <http://localhost:8000/docs>
- Health check : <http://localhost:8000/health>

Le script de seed importe le CSV `backend/data/saisons_algerie.csv`, nettoie les données et crée
les comptes de démonstration ainsi qu'un catalogue réaliste (avec des produits anti-gaspi et de
saison).

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_URL=http://localhost:8000
npm run dev
```

- Application : <http://localhost:5173>

## Tests et qualité

```bash
# Backend
cd backend
.venv/Scripts/python -m ruff check app tests
.venv/Scripts/python -m black --check app tests
.venv/Scripts/python -m pytest

# Frontend
cd frontend
npm run lint
npm run format:check
npm run build
```

Le backend contient **12 tests unitaires** (tarification anti-gaspi, typologie des quantités,
nettoyage saisonnier, machine à états) et **5 tests d'intégration** (parcours complet multi-producteurs,
rôles/ownership, validations, saisonnalité).

### Importer le CSV des saisons seul

```bash
cd backend
python -m app.scripts.import_seasons            # utilise backend/data/saisons_algerie.csv
python -m app.scripts.import_seasons chemin/vers/fichier.csv
```

Le script normalise les noms (minuscules, sans accents, sans ponctuation, espaces réduits),
fusionne les doublons, accepte les mois en chiffres ou en noms français et ignore les lignes
invalides. Il est idempotent.

## Architecture

```text
backend/
  app/
    main.py              # Application FastAPI, CORS, handler d'erreurs métier
    config.py            # Configuration par variables d'environnement (pydantic-settings)
    database.py          # Engine SQLAlchemy, sessions, Base
    models.py            # Modèles ORM (User, Product, Cart, CartItem, Order, SubOrder…)
    schemas.py           # Schémas Pydantic (validation stricte des entrées/sorties)
    security.py          # Hachage bcrypt + création/vérification JWT
    deps.py              # Dépendances FastAPI (utilisateur courant, RBAC par rôle)
    routers/             # Couche contrôleur (auth, products, cart, orders, health)
    services/            # Logique métier pure
      pricing.py         #   règle anti-gaspi -40 %, validation des quantités, arrondis
      seasonality.py     #   normalisation CSV, import, badge de saison
      cart.py            #   panier unifié multi-producteurs
      orders.py          #   validation du panier → commande parente / sous-commandes
      order_state.py     #   machine à états des sous-commandes
      serializers.py     #   transformation ORM → réponses API (calculs dynamiques)
      errors.py          #   erreurs métier → codes HTTP (403/404/409/422)
    scripts/
      seed.py            # Peuplement de la démonstration
      import_seasons.py  # CLI d'import du CSV des saisons
  data/saisons_algerie.csv  # CSV volontairement « sale »
  tests/                 # Tests unitaires + intégration (pytest)
frontend/
  src/
    api/client.js        # Client HTTP (gestion des erreurs API)
    store/               # Zustand (auth, panier)
    components/          # Navbar, ProductCard, Badge, Alert, ProtectedRoute…
    pages/               # Home, Login, Register, Cart, Orders, ProducerDashboard
    lib/                 # Formatage (DA, dates, quantités), emojis produits
docs/                    # UML, ADR, déploiement, rapports de sprint
.github/workflows/ci.yml # Pipeline CI
```

Règles de conception respectées :

- **Séparation des couches** : Routes/Controllers → Services (logique métier) → Models/Repositories.
  Les routes ne contiennent aucune règle métier complexe.
- **Validation** : schémas Pydantic côté backend + validation des formulaires côté frontend.
- **Sécurité** : ORM uniquement (pas de SQL concaténé), JWT avec expiration, contrôle d'accès
  RBAC + ownership (un producteur ne touche que ses produits et ses sous-commandes, un client ne
  voit que ses commandes), CORS restreint via `CORS_ORIGINS`.
- **Performance** : index sur clés étrangères et colonnes filtrées, chargements `joinedload` /
  `selectinload` (pas de N+1), verrou `SELECT ... FOR UPDATE` sur les produits au checkout
  (PostgreSQL) pour éviter la survente, calcul anti-gaspi sans tâche planifiée.

## Endpoints principaux

| Méthode | Route | Rôle | Description |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | public | Crée un client ou un producteur (retourne un JWT) |
| POST | `/api/auth/login` | public | Connexion, retourne un JWT + l'utilisateur |
| GET | `/api/auth/me` | authentifié | Profil courant |
| GET | `/api/products` | public | Catalogue (`category`, `season`, `producer_id`, `q`) |
| GET | `/api/products/{id}` | public | Détail produit (prix final, badges, stock) |
| GET | `/api/products/mine` | producteur | Tous ses produits (y compris désactivés) |
| POST / PUT / DELETE | `/api/products...` | producteur (owner) | Créer / modifier / désactiver un produit |
| GET | `/api/seasonality` | public | Calendrier des saisons nettoyé |
| GET | `/api/cart` | client | Panier unifié groupé par producteur |
| POST | `/api/cart/items` | client | Ajouter un produit (quantité entière ou décimale) |
| PATCH / DELETE | `/api/cart/items/{id}` | client (owner) | Modifier la quantité / retirer la ligne |
| DELETE | `/api/cart` | client | Vider le panier |
| POST | `/api/orders` | client | Valider le panier → commande parente + sous-commandes |
| GET | `/api/orders` | client | Ses commandes avec le détail par producteur |
| GET | `/api/orders/{id}` | client owner / producteur concerné | Détail d'une commande |
| GET | `/api/suborders` | producteur | Sous-commandes reçues |
| PATCH | `/api/suborders/{id}/status` | producteur (owner) | Transition d'état (règles métier strictes) |
| GET | `/health`, `/api/health` | public | Health check léger (anti cold start) |

## Documentation

- [Modélisation UML (6 diagrammes Mermaid)](docs/UML.md)
- [Journal des décisions d'architecture (ADR)](docs/ADR.md)
- [Guide de déploiement](docs/DEPLOYMENT.md)
- [Plan resserré sur 20 jours](docs/PLAN_20_JOURS.md)
- [Rapport Sprint 1](docs/SPRINT_1.md) · [Rapport Sprint 2](docs/SPRINT_2.md)
- Swagger généré automatiquement : `/docs` (OpenAPI : `/openapi.json`)

## Équipe

| Membre | Rôle | Contributions principales |
| --- | --- | --- |
| _Membre 1_ | Backend / DB | Modèles, règles métier, tests |
| _Membre 2_ | Frontend / UX | Pages React, intégration API |
| _Membre 3_ | DevOps / QA / Docs | CI/CD, UML, déploiement, documentation |

## Limites connues / évolutions

- Le schéma est créé via `Base.metadata.create_all` au démarrage (suffisant pour le MVP) ;
  Alembic pourra être ajouté pour versionner les migrations.
- Le token JWT est stocké dans `localStorage` (choix simple pour le MVP) ; un cookie httpOnly
  serait préférable en production.
- Les producteurs ne peuvent pas encore annuler une sous-commande après acceptation ni gérer
  les livraisons ; le paiement en ligne est hors périmètre du MVP.
