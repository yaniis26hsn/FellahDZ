# Modélisation UML — PanierLocal (DZ-Fellah Lite)

Tous les diagrammes sont rédigés en **Mermaid** (rendu natif sur GitHub) et sont fidèles au code
réel du dossier `backend/app` et `frontend/src`.

## 1. Diagramme de cas d'utilisation

```mermaid
flowchart LR
    Client(["👤 Client"])
    Producteur(["🌱 Producteur"])

    subgraph PanierLocal["PanierLocal — périmètre du MVP"]
        UC1["S'inscrire / se connecter"]
        UC2["Consulter le catalogue"]
        UC3["Filtrer par catégorie, recherche,<br/>« Produit de saison »"]
        UC4["Gérer son panier unifié<br/>(quantités unité / poids)"]
        UC5["Valider la commande<br/>→ 1 commande + N sous-commandes"]
        UC6["Consulter ses commandes<br/>ventilées par producteur"]
        UC7["Gérer son catalogue<br/>(créer / modifier / désactiver)"]
        UC8["Suivre ses sous-commandes<br/>(machine à états)"]
        UC9["Importer le calendrier<br/>des saisons (CSV nettoyé)"]
    end

    Client --> UC1
    Client --> UC2
    Client --> UC3
    Client --> UC4
    Client --> UC5
    Client --> UC6

    Producteur --> UC1
    Producteur --> UC2
    Producteur --> UC3
    Producteur --> UC7
    Producteur --> UC8

    UC3 -. "inclut" .-> UC9
    UC4 -. "inclut" .-> UC3
    UC5 -. "étend" .-> UC4
    UC4 -. "inclut" .-> UC4
```

> Lecture : le client remplit un panier multi-producteurs (avec typologie unité / poids), puis le
> valide : le système crée une commande parente et une sous-commande indépendante par producteur.
> Le producteur ne voit que les sous-commandes qui le concernent.

## 2. Diagramme de classes (modèle de données)

```mermaid
classDiagram
    direction LR

    class User {
        +int id
        +str email
        +str hashed_password
        +str full_name
        +str farm_name
        +Role role
        +datetime created_at
    }

    class Product {
        +int id
        +int producer_id
        +str name
        +str description
        +Category category
        +UnitType unit_type
        +Decimal price_per_unit
        +Decimal stock
        +bool is_fresh
        +datetime harvest_date
        +Decimal waste_threshold
        +bool is_active
        +compute_pricing(now) Pricing
    }

    class SeasonalCalendar {
        +int id
        +str normalized_name
        +str display_name
        +str months
        +is_in_season(month) bool
    }

    class Cart {
        +int id
        +int client_id
        +datetime created_at
    }

    class CartItem {
        +int id
        +int cart_id
        +int product_id
        +Decimal quantity
    }

    class Order {
        +int id
        +str reference
        +int client_id
        +Decimal total_amount
        +Decimal total_discount
        +datetime created_at
        +derive_status() OrderStatus
    }

    class SubOrder {
        +int id
        +int order_id
        +int producer_id
        +SubOrderStatus status
        +Decimal subtotal
        +Decimal total_discount
        +Decimal total
        +datetime created_at
        +datetime updated_at
        +apply_transition(target)
    }

    class SubOrderItem {
        +int id
        +int sub_order_id
        +int product_id
        +str product_name
        +UnitType unit_type
        +Decimal quantity
        +Decimal unit_price
        +int discount_percent
        +Decimal final_unit_price
        +Decimal line_total
    }

    User "1" --> "0..*" Product : propose
    User "1" --> "0..1" Cart : possède
    Cart "1" *-- "0..*" CartItem : contient
    CartItem "*" --> "1" Product : référence
    User "1" --> "0..*" Order : passe
    Order "1" *-- "1..*" SubOrder : ventile
    User "1" --> "0..*" SubOrder : traite (producteur)
    SubOrder "1" *-- "1..*" SubOrderItem : détaille
    SubOrderItem "*" --> "0..1" Product : snapshot
    Product ..> SeasonalCalendar : correspond par nom normalisé
```

Notes :

- `SubOrderItem` conserve un **snapshot** du nom, du type d'unité et des prix au moment du
  checkout (y compris `discount_percent`), afin que les commandes passées restent exactes même si
  le produit change ou est désactivé.
- `SeasonalCalendar` est reliée fonctionnellement à `Product` via `normalize_name(product.name)`.

## 3. Diagramme de séquence — Validation du panier et éclatement des commandes

```mermaid
sequenceDiagram
    autonumber
    actor C as Client (navigateur)
    participant F as Frontend React<br/>(Cart.jsx + Zustand)
    participant API as FastAPI<br/>POST /api/orders
    participant S as Service orders.checkout
    participant DB as PostgreSQL / SQLite
    participant P as pricing.compute_pricing

    C->>F: Clique « Valider la commande »
    F->>API: POST /api/orders (Bearer JWT)
    API->>API: get_current_user + require_role(client)
    API->>S: checkout(db, client)
    S->>DB: SELECT cart + cart_items du client

    alt Panier vide
        S-->>API: BusinessValidationError("Votre panier est vide.")
        API-->>F: 422 {"detail": "..."}
        F-->>C: Message d'erreur
    else Panier non vide
        S->>DB: SELECT products ... FOR UPDATE (verrouillage)
        loop Pour chaque ligne du panier
            S->>S: validate_quantity(unit_type, quantity)
            alt Quantité invalide (ex. 1.5 pour unité)
                S-->>API: BusinessValidationError
                API-->>F: 422
            else Stock insuffisant
                S-->>API: ConflictError
                API-->>F: 409
            end
            S->>P: compute_pricing(product, now)
            P-->>S: unit_price, final_price, discount_percent
        end

        S->>DB: INSERT orders (1 commande globale)
        loop Pour chaque producteur distinct du panier
            S->>DB: INSERT sub_orders (statut en_attente)
            loop Pour chaque produit de ce producteur
                S->>DB: INSERT sub_order_items (snapshot prix/remise)
                S->>DB: UPDATE products SET stock = stock - quantité
            end
        end
        S->>DB: DELETE cart_items du client
        S->>DB: COMMIT (transaction atomique)

        opt Producteur notifié (hors MVP : consulté via GET /api/suborders)
            S-->>API: OrderOut (1 order, N sub_orders)
            API-->>F: 201 Created
            F-->>C: Redirection /commandes + message de succès
        end
    end
```

## 4. Diagramme d'états-transitions — Cycle de vie d'une Sous-Commande

```mermaid
stateDiagram-v2
    [*] --> en_attente : Création au checkout

    en_attente --> acceptee : Accepter\n[producteur propriétaire]
    en_attente --> refusee : Refuser\n[producteur propriétaire]

    acceptee --> en_preparation : Préparer\n[producteur propriétaire]
    en_preparation --> prete : Marquer prête\n[producteur propriétaire]
    prete --> livree : Marquer livrée\n[producteur propriétaire]

    livree --> [*]
    refusee --> [*]

    note right of en_attente
        Garde : seule la sous-commande
        d'un producteur donné peut être
        modifiée par ce producteur (403 sinon).
        Toute transition non listée → 409.
    end note
```

Statut parent dérivé (`Order.status`) : `en_attente` si toutes les sous-commandes sont en attente,
`livree` si toutes sont livrées, `refusee` si toutes sont refusées, sinon `en_cours`.

## 5. Diagramme d'activité — Calcul dynamique Anti-Gaspi + vérification de saisonnalité

```mermaid
flowchart TD
    A([Lecture d'un produit]) --> B{Produit frais ?}
    B -- Non --> N1[Prix normal<br/>discount = 0]
    B -- Oui --> C{harvest_date renseignée ?}
    C -- Non --> N1
    C -- Oui --> D{now - harvest_date > 48 h ?}
    D -- Non --> N1
    D -- Oui --> E{stock > waste_threshold ?}
    E -- Non --> N1
    E -- Oui --> R[Remise anti-gaspi<br/>discount = 40 %<br/>final_price = round(price × 0,60)]
    N1 --> Z[Prix final affiché]
    R --> Z

    A --> S1[Normaliser le nom du produit]
    S1 --> S2{Entrée trouvée dans SeasonalCalendar ?}
    S2 -- Non --> S4[is_in_season = false]
    S2 -- Oui --> S3{mois courant ∈ months ?}
    S3 -- Oui --> S5[Badge « Produit de saison »<br/>is_in_season = true]
    S3 -- Non --> S4
    S5 --> F[Produit renvoyé par l'API]
    S4 --> F
    Z --> F
    F --> G{Requête GET /api/products?season=true ?}
    G -- Oui --> H[Conserver uniquement les produits de saison]
    G -- Non --> I[Liste complète]
```

Le calcul est effectué **à chaque lecture** (catalogue, panier) et **au checkout** pour figer la
remise dans `sub_order_items.discount_percent`. Aucun cron job n'est nécessaire.

## 6. Diagramme de déploiement (avec composants)

```mermaid
flowchart LR
    subgraph Client["Poste client"]
        B["Navigateur web<br/>React SPA (JS/CSS)"]
    end

    subgraph Vercel["Vercel / Cloudflare Pages (gratuit)"]
        FE["Frontend<br/>build statique Vite<br/>routes SPA (rewrites)"]
    end

    subgraph Render["Render — Web Service gratuit"]
        BE["Backend FastAPI<br/>uvicorn app.main:app"]
        SVC["Services métier<br/>pricing · seasonality · cart · orders · order_state"]
        BE --> SVC
    end

    subgraph Neon["Neon / Supabase (gratuit)"]
        PG[("PostgreSQL<br/>users · products · carts · orders<br/>sub_orders · sub_order_items · seasonal_calendar")]
    end

    CSV["backend/data/saisons_algerie.csv<br/>importé au seed / via script"]
    GH["GitHub Actions<br/>CI : lint + tests + build"]

    B -- "HTTPS" --> FE
    FE -- "HTTPS · REST/JSON<br/>Authorization: Bearer JWT" --> BE
    BE -- "TLS · SQL (SQLAlchemy + psycopg)" --> PG
    CSV -. "import nettoyé" .-> BE
    GH -. "CI sur push / PR main" .-> FE
    GH -. "CI sur push / PR main" .-> BE
```
