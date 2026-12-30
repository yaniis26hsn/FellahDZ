# Guide de déploiement — PanierLocal (DZ-Fellah Lite)

Architecture gratuite : **Neon** (PostgreSQL) + **Render** (backend FastAPI) + **Vercel** (frontend
React). Ce guide couvre le périmètre **Semaine 1** (authentification JWT, catalogue public, CRUD
producteur) ; il sera complété aux jours 6–10 (panier, commandes, anti-gaspi, saisonnalité).

## 0. Prérequis

- Dépôt GitHub à jour sur `main` (avec `render.yaml`, `frontend/vercel.json` et `backend/requirements.txt`).
- Comptes gratuits : [Neon](https://neon.tech), [Render](https://render.com), [Vercel](https://vercel.com).
- Environnement local backend prêt (`backend/.venv`) pour appliquer les migrations et le seed.
- **Aucun secret dans Git** : ni dans `.env`, ni dans `render.yaml`, ni dans un ticket.

---

## 1. Base PostgreSQL avec Neon

1. Sur <https://neon.tech> : **New Project**, nom `panierlocal`, région proche (ex. Frankfurt /
   `eu-central-1`).
2. Copiez la chaîne de connexion fournie (driver psycopg) :
   `postgresql://user:password@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`
3. Adaptez le schéma pour SQLAlchemy + psycopg 3 : remplacez `postgresql://` par
   **`postgresql+psycopg://`**.
4. Depuis `backend/`, appliquez les migrations puis le seed **sur Neon** (PowerShell) :

```powershell
cd backend
$env:DATABASE_URL = "postgresql+psycopg://user:password@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require"
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\python.exe -m app.scripts.seed
```

> La variable d'environnement `DATABASE_URL` est prioritaire sur `backend/.env` : votre base SQLite
> locale n'est pas modifiée. Utilisez la même URL dans Render à l'étape 2.

Vérification rapide dans le SQL Editor Neon : `select count(*) from products;` → **8** produits,
`select count(*) from users;` → **3** comptes de démo.

---

## 2. Backend sur Render

### Option A — Blueprint (recommandé)

1. Render Dashboard → **New → Blueprint** → sélectionnez le dépôt `FellahDZ`.
2. Render lit `render.yaml` à la racine et demande les variables `sync: false` :
   - `DATABASE_URL` → chaîne Neon `postgresql+psycopg://...?sslmode=require`
   - `CORS_ORIGINS` → `http://localhost:5173` pour l'instant (à remplacer à l'étape 3)
   - `SECRET_KEY` est généré automatiquement par Render.
3. Déployez.

### Option B — Web Service manuel

Render Dashboard → **New → Web Service** → connectez le dépôt, puis :

| Réglage | Valeur |
| --- | --- |
| **Root Directory** | `backend` |
| **Runtime** | Python |
| **Build Command** | `pip install -r requirements.txt` |
| **Start Command** | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| **Instance Type** | Free |
| **Health Check Path** | `/health` |

Variables d'environnement :

| Variable | Valeur |
| --- | --- |
| `DATABASE_URL` | chaîne Neon `postgresql+psycopg://...?sslmode=require` |
| `SECRET_KEY` | chaîne aléatoire ≥ 32 caractères (`python -c "import secrets; print(secrets.token_urlsafe(48))"`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| `CORS_ORIGINS` | `http://localhost:5173` puis l'URL Vercel (étape 3) |
| `ENVIRONMENT` | `production` |

Notez l'URL publique du service, par exemple `https://panierlocal-api.onrender.com`.

Vérifications :

- `GET https://<backend>.onrender.com/health` → `{"status":"ok","service":"PanierLocal API"}`
- `https://<backend>.onrender.com/docs` → Swagger accessible
- `GET https://<backend>.onrender.com/api/products` → 8 produits

> **Offre gratuite Render** : le service s'endort après inactivité ; le premier appel peut prendre
> 30–60 s. La bannière « démarrage » du frontend (après 2,5 s) couvre ce délai.

---

## 3. Frontend sur Vercel

1. <https://vercel.com> → **Add New → Project** → importez le dépôt GitHub.
2. Réglages :
   - **Root Directory** : `frontend` (obligatoire)
   - **Framework Preset** : Vite
   - **Build Command** : `npm run build`
   - **Output Directory** : `dist`
3. Variable d'environnement (**Production**) :
   `VITE_API_URL = https://<backend>.onrender.com` (sans slash final).
4. Déployez. Vercel vous donne une URL du type `https://<projet>.vercel.app`.
   Le fichier `frontend/vercel.json` réécrit toutes les routes vers `index.html` pour que
   `/login`, `/register` et `/producteur` fonctionnent au rafraîchissement.
5. Retournez sur Render → Variables → mettez à jour :
   `CORS_ORIGINS = https://<projet>.vercel.app` (ajoutez éventuellement `,http://localhost:5173`).
   Le backend redéploie automatiquement.

---

## 4. Vérifications post-déploiement

- [ ] `GET https://<backend>.onrender.com/health` répond `200` (premier appel : patienter si cold start).
- [ ] Swagger `https://<backend>.onrender.com/docs` accessible.
- [ ] `GET https://<backend>.onrender.com/api/products` renvoie les 8 produits actifs.
- [ ] Le frontend charge le catalogue ; la bannière cold-start s'affiche puis disparaît.
- [ ] Connexion client `client@panierlocal.dz` / `Client123!` → catalogue visible.
- [ ] Connexion producteur `producteur@panierlocal.dz` / `Prod123!` → `/producteur` liste ses produits.
- [ ] Création d'un produit côté producteur → visible côté client après rechargement.
- [ ] Rafraîchir `/producteur` ou `/login` ne renvoie pas de 404 (réécritures SPA OK).
- [ ] Aucune erreur CORS dans la console du navigateur.
- [ ] CI GitHub Actions verte ; aucun secret dans le dépôt.

---

## 5. Récapitulatif des variables d'environnement

| Où | Variable | Exemple |
| --- | --- | --- |
| Render | `DATABASE_URL` | `postgresql+psycopg://u:p@host/neondb?sslmode=require` |
| Render | `SECRET_KEY` | chaîne aléatoire ≥ 32 octets |
| Render | `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| Render | `CORS_ORIGINS` | `https://mon-front.vercel.app,http://localhost:5173` |
| Render | `ENVIRONMENT` | `production` |
| Vercel | `VITE_API_URL` | `https://mon-backend.onrender.com` |

---

## 6. CI/CD

`.github/workflows/ci.yml` s'exécute à chaque push/PR vers `main` :

- **Backend** : `ruff check`, `black --check`, `pytest` (47 tests).
- **Frontend** : `npm ci`, `npm run lint`, `npm run format:check`, `npm run build`.

Une fois le dépôt connecté, Render et Vercel redéploient automatiquement sur push `main`.

---

## 7. Dépannage

| Symptôme | Cause probable | Solution |
| --- | --- | --- |
| `ModuleNotFoundError: psycopg` | Dépendance absente | `requirements.txt` contient `psycopg[binary]` ; vérifier **Root Directory = `backend`** |
| Erreur de connexion SQLAlchemy | Schéma d'URL ou SSL | Utiliser `postgresql+psycopg://...?...sslmode=require` ; encoder les caractères spéciaux du mot de passe |
| `relation "users" does not exist` / 500 à la connexion | Migrations non exécutées sur Neon | Refaire l'étape 1.4 (`alembic upgrade head` puis seed) |
| Erreur CORS dans le navigateur | Origine absente ou différente | `CORS_ORIGINS` = origine exacte `https://...` sans slash final, puis redéployer Render |
| 404 au rafraîchissement d'une route (`/producteur`) | Réécritures SPA absentes | Vérifier que `frontend/vercel.json` est bien dans le dépôt et **Root Directory = `frontend`** |
| Premier appel très lent (30–60 s) | Cold start de l'offre gratuite Render | Normal ; la bannière frontend attend `/health` |
| Login OK en local mais 401 en ligne | `SECRET_KEY` différente entre redéploiements ou token expiré | Reconnectez-vous ; ne pas changer `SECRET_KEY` sans prévenir |
