# 11 — Diagramme de séquence : catalogue public, recherche et pagination

Le catalogue est **public** (aucun JWT requis) et n'expose que les produits actifs
(`is_active = true`). La page d'accueil charge 24 produits à la fois et propose recherche texte
(`q`), filtre catégorie (`category`) et pagination « Afficher plus de produits ».

## A. Chargement initial, recherche et filtre

```mermaid
sequenceDiagram
    autonumber
    actor V as Visiteur ou Client
    participant UI as Page Home
    participant C as api.client
    participant API as Router products
    participant Q as Validation FastAPI
    participant S as Service products
    participant DB as Base de données

    V->>UI: Ouvrir la page d'accueil
    UI->>UI: buildQuery({q: appliedQuery, category}, offset = 0)
    UI->>C: apiFetch GET /api/products?q=...&category=...&limit=24&offset=0 (token = null)
    C->>API: Requête HTTP publique (aucun en-tête Authorization)

    API->>Q: Valider query params
    Note over Q: q ≤ 120 caractères · category ∈ (fruits, legumes, autres) · producer_id ≥ 1 · limit 1..100 (défaut 50) · offset ≥ 0
    alt Paramètre invalide
        Q-->>API: RequestValidationError
        API-->>C: 422 (detail FastAPI)
        C-->>UI: ApiError(message français)
        UI-->>V: Alerte « Impossible de charger le catalogue » + bouton Réessayer
    else Paramètres valides
        API->>S: list_public_products(db, q, category, producer_id, limit, offset)
        S->>S: conditions = [is_active = true]
        opt category fournie
            S->>S: conditions += category = category
        end
        opt producer_id fourni
            S->>S: conditions += producer_id = producer_id
        end
        opt q non vide
            S->>S: term = q.strip().lower() tronqué à 120 · escape_like(term)
            S->>S: conditions += lower(name) LIKE %term% OR lower(coalesce(description,'')) LIKE %term% (ESCAPE '\')
        end
        S->>DB: SELECT COUNT(id) FROM products WHERE conditions
        DB-->>S: total
        S->>DB: SELECT products WHERE conditions ORDER BY created_at DESC, id DESC LIMIT limit OFFSET offset (joinedload producer)
        DB-->>S: items
        S-->>API: (items, total)
        API-->>C: 200 OK ProductListOut {items, total, limit, offset} — Decimal en chaînes
        C-->>UI: data
        UI->>UI: setProducts(items), setTotal(total), loading = false
        alt total = 0
            UI-->>V: État vide (« Aucun produit ne correspond à votre recherche » ou « Aucun produit pour le moment »)
        else total > 0
            UI-->>V: Grille de ProductCard + compteur « N produits »
        end
    end

    opt Recherche soumise ou catégorie modifiée
        V->>UI: Soumettre le formulaire ou changer la catégorie
        UI->>UI: setAppliedQuery / setCategory → useEffect relancé
        UI->>UI: AbortController annule la requête précédente (AbortError ignoré)
        UI->>C: Nouvelle requête GET /api/products (mêmes règles)
    end
```

**Détails de la recherche :** `escape_like` échappe `\`, `%` et `_` pour qu'une saisie comme
`100%` soit cherchée littéralement ; `func.lower(func.coalesce(description, ""))` rend la
recherche insensible à la casse et sûre quand la description est `NULL`. Les résultats sont triés
du plus récent au plus ancien (`created_at DESC`, puis `id DESC` en départage).

## B. Pagination « Afficher plus de produits »

```mermaid
sequenceDiagram
    autonumber
    actor V as Visiteur
    participant UI as Page Home
    participant C as api.client
    participant API as Router products
    participant S as Service products
    participant DB as Base de données

    V->>UI: Cliquer « Afficher plus de produits » (visible si products.length < total)
    UI->>UI: setLoadingMore(true), setMoreError('')
    UI->>C: GET /api/products?...&limit=24&offset=products.length
    C->>API: Requête publique
    API->>S: list_public_products(db, ..., limit=24, offset)
    S->>DB: COUNT + SELECT avec nouvel offset
    DB-->>S: page suivante
    S-->>API: (items, total)
    API-->>C: 200 ProductListOut
    C-->>UI: data
    UI->>UI: Fusionne en dédupliquant par id (Set des ids déjà affichés), setTotal(data.total)
    UI->>UI: setLoadingMore(false)
    UI-->>V: Nouvelles cartes ajoutées, compteur « X sur total »

    alt Échec de la requête de pagination
        C-->>UI: ApiError française
        UI->>UI: setMoreError(message) — la liste déjà chargée reste affichée
        UI-->>V: Alerte au-dessus du bouton, sans vider la grille
    end
```

**Pourquoi un `offset` plutôt qu'un compteur serveur :** chaque page est une requête
indépendante ; la déduplication par `id` côté client protège contre un doublon si un produit est
inséré entre deux pages. Le bouton disparaît dès que `products.length >= total`.

## C. Démarrage à froid de l'API — `GET /health`

Le frontend (Vercel/Cloudflare) et l'API (Render) sont déployés séparément ; le service gratuit
Render peut dormir. Au montage de `App`, un appel `GET /health` (sans base de données) est lancé
avec un minuteur de 2,5 s.

```mermaid
sequenceDiagram
    autonumber
    actor V as Visiteur
    participant App as App.jsx
    participant C as api.client
    participant API as Router health

    V->>App: Charger l'application
    App->>App: Démarrer un minuteur de 2500 ms
    App->>C: checkHealth(signal) → GET /health (token = null)
    C->>API: Requête HTTP sans Authorization
    alt Réponse en moins de 2,5 s
        API-->>C: 200 {status: "ok", service: "PanierLocal API"}
        C-->>App: OK → clearTimeout, bannière jamais affichée
    else Toujours en attente après 2,5 s
        App-->>V: Bandeau « Le serveur démarre… Le premier chargement peut prendre jusqu'à 30 secondes. »
        Note over App,API: Le minuteur est annulé dès que /health répond finalement
    else Échec réseau ou abort au démontage
        C-->>App: Erreur ignorée (catch silencieux) + clearTimeout
    end
```
