# 06 — Diagramme de déploiement (composants et protocoles)

Architecture cible 100 % gratuite : **Vercel ou Cloudflare Pages** (frontend React),
**Render** (backend FastAPI), **Neon ou Supabase** (PostgreSQL), **GitHub Actions** (CI).

```mermaid
flowchart LR
    subgraph CLIENT["Poste client"]
        B["Navigateur web<br/>React SPA"]
    end

    subgraph FRONT["Vercel ou Cloudflare Pages — offre gratuite"]
        FE["Frontend statique<br/>build Vite + rewrites SPA"]
    end

    subgraph RENDER["Render — Web Service gratuit"]
        API["API FastAPI<br/>uvicorn app.main:app<br/>/docs · /health"]
        SVC["Services métier<br/>pricing · cart · orders<br/>order_state · seasonality"]
        API --> SVC
    end

    subgraph DATA["Neon ou Supabase — offre gratuite"]
        PG[("PostgreSQL<br/>users · products · carts<br/>orders · sub_orders<br/>sub_order_items · seasonal_calendar")]
    end

    subgraph GH["GitHub"]
        REPO["Dépôt public<br/>branches + Pull Requests"]
        CI["GitHub Actions<br/>lint + format + tests + build"]
    end

    CSV["backend/data/saisons_algerie.csv<br/>versionné dans le dépôt"]
    SEED["Seed / import<br/>python -m app.scripts.seed"]

    B -->|HTTPS| FE
    FE -->|HTTPS REST/JSON - Bearer JWT| API
    API -->|TLS - SQLAlchemy + psycopg| PG
    CSV -.->|import nettoyé| SEED
    SEED -.->|TLS| PG
    REPO -->|push / Pull Request| CI
    REPO -.->|push main - déploiement auto| FE
    REPO -.->|push main - déploiement auto| API
```

## Notes d'exploitation

- **HTTPS** partout : navigateur → frontend, frontend → API (REST/JSON + JWT Bearer),
  API → PostgreSQL (TLS/SSL).
- **CORS** : `CORS_ORIGINS` liste uniquement l'URL du frontend déployé et
  `http://localhost:5173` pour le développement.
- **Cold start Render** : le service gratuit s'endort après ~15 min d'inactivité (~30 s au réveil).
  Le frontend appelle `GET /health` au chargement et affiche un message d'attente si la réponse
  dépasse ~2,5 s.
- **Système de fichiers Render éphémère** : aucun fichier utilisateur n'est stocké sur disque ;
  le CSV des saisons est versionné dans l'image et importé en base via le script de seed/import.
- **CI/CD** : GitHub Actions exécute lint/format/tests backend + lint/format/build frontend sur
  chaque push/PR vers `main` ; Vercel/Cloudflare et Render redéploient automatiquement sur `main`.
- **Variables d'environnement** (aucun secret dans le dépôt, `.env.example` fourni) :
  backend `DATABASE_URL`, `SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `CORS_ORIGINS`,
  `SEASONS_CSV_PATH` ; frontend `VITE_API_URL`.
