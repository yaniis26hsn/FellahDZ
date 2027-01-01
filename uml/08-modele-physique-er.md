# 08 — Modèle physique de données (ER) — schéma Semaine 1

Schéma relationnel exact créé par la migration Alembic `0001_initial`
(`backend/alembic/versions/0001_initial.py`) : tables `users` et `products`, contraintes,
index et clés étrangères. Les tables du Sprint 1 (`carts`, `cart_items`, `orders`, `sub_orders`,
`sub_order_items`, `seasonal_calendar`) sont ajoutées par la migration
`0002_cart_orders_seasonality` (`backend/alembic/versions/0002_cart_orders_seasonality.py`) et
décrites dans [`02-classes.md`](02-classes.md).

```mermaid
erDiagram
    USERS ||--o{ PRODUCTS : "propose (0..N)"

    USERS {
        int id PK "INTEGER · clé primaire auto-incrémentée"
        string email UK "VARCHAR(255) NOT NULL · index unique ix_users_email · normalisé en minuscules"
        string hashed_password "VARCHAR(255) NOT NULL · bcrypt cost 12 · jamais exposé par l'API"
        string full_name "VARCHAR(120) NOT NULL"
        string farm_name "VARCHAR(160) NULL · requis si role = producteur · NULL si client"
        string role "VARCHAR(20) NOT NULL · CHECK role IN (client, producteur)"
        datetime created_at "DATETIME NOT NULL · UTC naïf"
    }

    PRODUCTS {
        int id PK "INTEGER · clé primaire auto-incrémentée"
        int producer_id FK "INTEGER NOT NULL · FK users.id · ON DELETE CASCADE"
        string name "VARCHAR(160) NOT NULL · index ix_products_name"
        text description "TEXT NULL"
        string category "VARCHAR(20) NOT NULL · CHECK category IN (fruits, legumes, autres)"
        string unit_type "VARCHAR(20) NOT NULL · CHECK unit_type IN (unite, poids)"
        decimal price_per_unit "DECIMAL(12,2) NOT NULL · NUMERIC PostgreSQL / texte SQLite · > 0"
        decimal stock "DECIMAL(12,3) NOT NULL · >= 0 · entier si unit_type = unite"
        boolean is_fresh "BOOLEAN NOT NULL · défaut applicatif true"
        datetime harvest_date "DATETIME NULL · UTC naïf · utilisé pour l'anti-gaspi (jours suivants)"
        decimal waste_threshold "DECIMAL(12,3) NOT NULL · >= 0 · entier si unit_type = unite"
        boolean is_active "BOOLEAN NOT NULL · défaut applicatif true · suppression logique"
        datetime created_at "DATETIME NOT NULL · UTC naïf"
        datetime updated_at "DATETIME NOT NULL · UTC naïf · rafraîchi à chaque PATCH/DELETE"
    }
```

## Index et contraintes

| Table | Élément | Définition SQL | Usage |
| --- | --- | --- | --- |
| `users` | `PRIMARY KEY (id)` | `id INTEGER` | Identifiant interne |
| `users` | `ix_users_email` | `UNIQUE (email)` | Unicité de compte + recherche au login |
| `users` | `role_enum` | `CHECK (role IN ('client', 'producteur'))` | Rôle métier (enum non natif) |
| `products` | `PRIMARY KEY (id)` | `id INTEGER` | Identifiant interne |
| `products` | `FK producer_id` | `REFERENCES users(id) ON DELETE CASCADE` | Appartenance au producteur |
| `products` | `ix_products_name` | `INDEX (name)` | Recherche / tri par nom |
| `products` | `ix_products_producer_active` | `INDEX (producer_id, is_active)` | Catalogue `/api/products/mine` et filtrage public |
| `products` | `ix_products_category_active` | `INDEX (category, is_active)` | Filtre catégorie du catalogue public |
| `products` | `category_enum` | `CHECK (category IN ('fruits', 'legumes', 'autres'))` | Catégorie |
| `products` | `unit_type_enum` | `CHECK (unit_type IN ('unite', 'poids'))` | Typologie de quantité |

## Portabilité SQLite / PostgreSQL

- **`DecimalType`** (TypeDecorator SQLAlchemy) : `NUMERIC(p, s)` sur PostgreSQL, `VARCHAR(40)`
  contenant le décimal formaté sur SQLite ; dans les deux cas, la valeur relue est un `Decimal`
  quantifié avec `ROUND_HALF_UP`. Aucun `float` n'est utilisé pour l'argent.
- **Enums** : `native_enum=False` + `create_constraint=True` + `validate_strings=True` ; les
  valeurs sont stockées en texte (`values_callable`), donc identiques sur les deux moteurs.
- **Dates** : `DateTime` naïf en UTC (`utcnow()`), pas de type `TIMESTAMP WITH TIME ZONE`
  spécifique à PostgreSQL.
- **Développement / tests** : SQLite (`backend/panierlocal.db` en local, SQLite en mémoire pour
  pytest). **Cible déployée** : PostgreSQL via `DATABASE_URL` (psycopg), sans changement de code.
- **Migration** : `alembic upgrade head` crée les deux tables ; `downgrade base` supprime les
  index puis les tables dans l'ordre inverse des dépendances.

## Relations

- Un `User` de rôle `producteur` possède **0..N** `Product` (`products.producer_id`).
- Un `Product` appartient à **exactement 1** `User` ; la contrainte `ON DELETE CASCADE` supprime
  ses produits lorsqu'un compte producteur est supprimé là où les clés étrangères sont appliquées
  (PostgreSQL ; aucune route API ne supprime de compte à ce stade).
- Les produits inactifs (`is_active = false`) restent en base et visibles pour leur producteur
  via `/api/products/mine`, mais sont exclus du catalogue public.
