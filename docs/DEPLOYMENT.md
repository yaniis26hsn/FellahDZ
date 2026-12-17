# Guide de déploiement — PanierLocal (offres gratuites uniquement)

Architecture cible : **Neon** (PostgreSQL) + **Render** (backend FastAPI) + **Vercel ou Cloudflare
Pages** (frontend React). Aucune carte bancaire requise.

## 1. Base de données PostgreSQL (Neon)

1. Créez un compte sur <https://neon.tech> et un projet (région proche, ex. `eu-central-1`).
2. Copiez la chaîne de connexion **avec le driver psycopg**, par exemple :
   `postgresql+psycopg://user:password@ep-xxx.eu-central-1.aws.neon.tech/neondb?sslmode=require`
3. (Optionnel) Peuplez la base depuis votre poste en local :

```bash
cd backend
# Dans .env : DATABASE_URL=<chaîne Neon ci-dessus>
python -m app.scripts.seed
```

Le seeding crée les tables, importe le CSV des saisons et insère les comptes de démonstration.
Sinon, les tables seront créées automatiquement au démarrage du backend (`create_all`) ; il restera
à lancer le seed (étape 2.4) pour disposer des données de démo.

## 2. Backend sur Render (Web Service gratuit)

1. Poussez le dépôt sur GitHub puis, sur <https://render.com> : **New → Web Service**, connectez le
   dépôt.
2. Réglages :
   - **Root Directory** : `backend`
   - **Runtime** : Python 3.12+
   - **Build Command** : `pip install -r requirements.txt`
   - **Start Command** : `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type** : Free
3. Variables d'environnement à définir dans **Environment** :

| Variable | Valeur |
| --- | --- |
| `DATABASE_URL` | chaîne de connexion Neon (`postgresql+psycopg://...?sslmode=require`) |
| `SECRET_KEY` | longue chaîne aléatoire (≥ 32 caractères), ex. `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` (ou `60`) |
| `CORS_ORIGINS` | `https://<votre-frontend>.vercel.app,http://localhost:5173` |
| `SEASONS_CSV_PATH` | `data/saisons_algerie.csv` |

4. Déployez. Notez l'URL publique : `https://<service>.onrender.com`.
   - Vérifiez `GET https://<service>.onrender.com/health` → `{"status":"ok",...}`.
   - Swagger : `https://<service>.onrender.com/docs`.
5. (Re)lancer le seed si nécessaire : dans Render, ouvrez un **Shell** et exécutez
   `python -m app.scripts.seed` (ou `--reset` pour repartir de zéro). Sur le plan gratuit, le shell
   peut être indisponible selon la période : alternative = lancer le seed depuis votre poste avec
   la `DATABASE_URL` Neon.

## 3. Frontend sur Vercel (recommandé) ou Cloudflare Pages

### Vercel

1. <https://vercel.com> → **Add New → Project** → importez le dépôt GitHub.
2. Réglages :
   - **Root Directory** : `frontend`
   - **Framework Preset** : Vite
   - **Build Command** : `npm run build`
   - **Output Directory** : `dist`
3. Variable d'environnement : `VITE_API_URL = https://<service>.onrender.com` (sans slash final).
4. Déployez. Le fichier `frontend/vercel.json` réécrit toutes les routes vers `index.html` pour
   que `/panier`, `/commandes`, `/producteur` fonctionnent au rafraîchissement.
5. **Mettez à jour `CORS_ORIGINS` sur Render** avec l'URL Vercel obtenue, puis redéployez le
   backend.

### Cloudflare Pages

1. <https://pages.cloudflare.com> → **Create a project** → connectez le dépôt.
2. **Build command** : `npm run build` · **Build output directory** : `dist` ·
   **Root directory** : `frontend`.
3. Variable d'environnement : `VITE_API_URL = https://<service>.onrender.com`.
4. Le fichier `frontend/public/_redirects` (`/* /index.html 200`) gère les routes SPA.

## 4. Vérifications post-déploiement

- [ ] `GET /health` du backend répond `200` (premier appel : patienter ~30 s si cold start).
- [ ] Le frontend affiche le catalogue et les badges « De saison » / « Anti-gaspi -40 % ».
- [ ] Connexion client démo → ajout de produits de 2 producteurs → validation → 1 commande et
      2 sous-commandes visibles dans `/commandes`.
- [ ] Connexion producteur démo → `/producteur` → accepter / faire évoluer une sous-commande.
- [ ] Le pipeline GitHub Actions est vert et le badge du README s'affiche.

## 5. Checklist des variables d'environnement

| Où | Variable | Exemple |
| --- | --- | --- |
| Backend (Render) | `DATABASE_URL` | `postgresql+psycopg://u:p@host/db?sslmode=require` |
| Backend (Render) | `SECRET_KEY` | chaîne aléatoire ≥ 32 caractères |
| Backend (Render) | `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` |
| Backend (Render) | `CORS_ORIGINS` | `https://mon-front.vercel.app,http://localhost:5173` |
| Backend (Render) | `SEASONS_CSV_PATH` | `data/saisons_algerie.csv` |
| Frontend (Vercel/CF) | `VITE_API_URL` | `https://mon-backend.onrender.com` |

## 6. CI/CD

Le fichier `.github/workflows/ci.yml` exécute à chaque push/PR sur `main` :

- Backend : installation des dépendances, `ruff check`, `black --check`, `pytest` (unitaires +
  intégration) ;
- Frontend : `npm ci`, `npm run lint`, `npm run format:check`, `npm run build`.

Vercel et Render redéploient automatiquement sur push `main` une fois le dépôt connecté.
