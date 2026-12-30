# 07 — Diagramme de classes détaillé (implémentation Semaine 1)

Vue détaillée du code réellement livré en Semaine 1 : **authentification JWT**, **catalogue
public** et **CRUD producteur** autour des entités `User` et `Product`. Le modèle cible complet
(panier, commandes, sous-commandes, saisonnalité) reste décrit dans
[`02-classes.md`](02-classes.md).

## A. Modèle de domaine et persistance

```mermaid
classDiagram
    direction LR

    class User {
        +int id
        +str email
        +str hashed_password
        +str full_name
        +str? farm_name
        +Role role
        +datetime created_at
        +list~Product~ products
    }

    class Product {
        +int id
        +int producer_id
        +str name
        +str? description
        +Category category
        +UnitType unit_type
        +Decimal price_per_unit
        +Decimal stock
        +bool is_fresh
        +datetime? harvest_date
        +Decimal waste_threshold
        +bool is_active
        +datetime created_at
        +datetime updated_at
        +User producer
        +str producer_name
        +str? farm_name
    }

    class DecimalType {
        <<TypeDecorator>>
        +int precision
        +int scale
        +load_dialect_impl(dialect)
        +process_bind_param(value, dialect)
        +process_result_value(value, dialect)
    }

    class Role {
        <<enumeration>>
        client
        producteur
    }

    class Category {
        <<enumeration>>
        fruits
        legumes
        autres
    }

    class UnitType {
        <<enumeration>>
        unite
        poids
    }

    User "1" --> "0..*" Product : propose
    User "1" --> "1" Role
    Product "1" --> "1" User : appartient à
    Product "1" --> "1" Category
    Product "1" --> "1" UnitType
    Product ..> DecimalType : price_per_unit, stock, waste_threshold

    note for User "Table users · email unique (ix_users_email) · hashed_password = bcrypt cost 12 · role = CHECK client/producteur · farm_name requis si producteur, forcé à NULL si client · created_at UTC naïf"
    note for Product "Table products · FK producer_id vers users.id ON DELETE CASCADE · index (producer_id, is_active), (category, is_active), name · is_active = suppression logique · producer_name et farm_name sont des propriétés calculées via la relation producer (joinedload)"
    note for DecimalType "NUMERIC(precision, scale) sur PostgreSQL · texte décimal à échelle fixe sur SQLite · arrondi ROUND_HALF_UP · price_per_unit = (12, 2), stock et waste_threshold = (12, 3)"
```

**Règles portées par le modèle :**

- `utcnow()` produit des dates **UTC naïves** (`datetime.now(UTC).replace(tzinfo=None)`) pour rester
  portable entre SQLite et PostgreSQL ; `updated_at` est rafraîchi à chaque mise à jour métier.
- Les enums sont persistés en **chaînes** (`native_enum=False`, `create_constraint=True`,
  `validate_strings=True`) : pas de type ENUM natif PostgreSQL à maintenir.
- `Product.producer_name` et `Product.farm_name` sont des **propriétés dérivées** de
  `producer.full_name` / `producer.farm_name`, jamais stockées ; elles sont chargées via
  `joinedload(Product.producer)` pour éviter les requêtes N+1.
- Il n'existe **aucune suppression physique** de produit dans l'API : `DELETE` bascule
  `is_active` à `False` (voir [`12-etats-produit.md`](12-etats-produit.md)).

## B. Couche applicative (schémas, services, dépendances, routes)

```mermaid
classDiagram
    direction TB

    class Settings {
        +str app_name
        +str environment
        +str database_url
        +str secret_key
        +int access_token_expire_minutes
        +str cors_origins
        +list~str~ cors_origin_list()
        +bool is_production()
    }

    class UserRegister {
        +EmailStr email
        +str password
        +str full_name
        +Role role
        +str? farm_name
    }

    class UserLogin {
        +EmailStr email
        +str password
    }

    class UserOut {
        +int id
        +EmailStr email
        +str full_name
        +Role role
        +str? farm_name
        +datetime created_at
    }

    class TokenOut {
        +str access_token
        +str token_type
        +int expires_in
        +UserOut user
    }

    class ProductCreate {
        +str name
        +str? description
        +Category category
        +UnitType unit_type
        +Decimal price_per_unit
        +Decimal stock
        +bool is_fresh
        +datetime? harvest_date
        +Decimal waste_threshold
    }

    class ProductUpdate {
        +str? name
        +str? description
        +Category? category
        +UnitType? unit_type
        +Decimal? price_per_unit
        +Decimal? stock
        +bool? is_fresh
        +datetime? harvest_date
        +Decimal? waste_threshold
        +bool? is_active
    }

    class ProductOut {
        +int id
        +int producer_id
        +str producer_name
        +str? farm_name
        +str name
        +str? description
        +Category category
        +UnitType unit_type
        +Decimal price_per_unit
        +Decimal stock
        +bool is_fresh
        +datetime? harvest_date
        +Decimal waste_threshold
        +bool is_active
        +datetime created_at
    }

    class ProductListOut {
        +list~ProductOut~ items
        +int total
        +int limit
        +int offset
    }

    class DomainError {
        <<exception>>
        +int status_code
        +str detail
    }

    class BusinessValidationError {
        <<exception>>
    }
    class AuthenticationError {
        <<exception>>
    }
    class ForbiddenError {
        <<exception>>
    }
    class NotFoundError {
        <<exception>>
    }
    class ConflictError {
        <<exception>>
    }

    class security {
        <<module>>
        +str ALGORITHM
        +int BCRYPT_ROUNDS
        +hash_password(password) str
        +verify_password(plain, hashed) bool
        +create_access_token(subject, role, expires_delta) str
        +decode_access_token(token) dict
    }

    class deps {
        <<module>>
        +bearer_scheme
        +get_current_user(credentials, db) User
        +require_role(roles) Callable
    }

    class auth_service {
        <<module>>
        +find_user_by_email(db, email) User?
        +register_user(db, payload) User
        +authenticate_user(db, payload) User
        +build_token_response(user, expires_delta) TokenOut
    }

    class product_service {
        <<module>>
        +quantize_money(value) Decimal
        +quantize_quantity(value) Decimal
        +validate_product_price(price) Decimal
        +validate_product_quantities(unit_type, stock, waste_threshold) tuple
        +escape_like(term) str
        +list_public_products(db, q, category, producer_id, limit, offset) tuple
        +get_public_product(db, product_id) Product
        +list_producer_products(db, producer, limit, offset) tuple
        +create_product(db, producer, payload) Product
        +update_product(db, producer, product_id, payload) Product
        +deactivate_product(db, producer, product_id) None
    }

    class auth_router {
        <<router /api/auth>>
        +register(payload, db) TokenOut
        +login(payload, db) TokenOut
        +read_me(current_user) UserOut
    }

    class products_router {
        <<router /api/products>>
        +list_products(db, q, category, producer_id, limit, offset) ProductListOut
        +list_my_products(producer, db, limit, offset) ProductListOut
        +get_product(product_id, db) ProductOut
        +create_product(payload, producer, db) ProductOut
        +update_product(product_id, payload, producer, db) ProductOut
        +deactivate_product(product_id, producer, db) Response
    }

    class health_router {
        <<router>>
        +health_check() dict
        +api_health_check() dict
    }

    auth_router ..> auth_service
    auth_router ..> UserRegister
    auth_router ..> UserLogin
    auth_router ..> UserOut
    auth_router ..> TokenOut
    auth_router ..> deps

    products_router ..> product_service
    products_router ..> deps
    products_router ..> ProductCreate
    products_router ..> ProductUpdate
    products_router ..> ProductOut
    products_router ..> ProductListOut

    auth_service ..> security
    auth_service ..> User
    auth_service ..> UserRegister
    auth_service ..> UserLogin
    auth_service ..> UserOut
    auth_service ..> TokenOut
    auth_service ..> ConflictError
    auth_service ..> AuthenticationError

    product_service ..> Product
    product_service ..> User
    product_service ..> ProductCreate
    product_service ..> ProductUpdate
    product_service ..> BusinessValidationError
    product_service ..> NotFoundError

    deps ..> security
    deps ..> User
    deps ..> AuthenticationError
    deps ..> ForbiddenError

    DomainError <|-- BusinessValidationError
    DomainError <|-- AuthenticationError
    DomainError <|-- ForbiddenError
    DomainError <|-- NotFoundError
    DomainError <|-- ConflictError

    note for Settings "Chargé depuis l'environnement et backend/.env · secret_key ≥ 32 octets · access_token_expire_minutes 1..43200 · cors_origins = liste séparée par des virgules"
    note for UserRegister "email normalisé (trim + minuscules) · password 8..72 caractères ET ≤ 72 octets UTF-8 · full_name 2..120 espaces normalisés · farm_name obligatoire si role=producteur, ignoré si role=client"
    note for ProductCreate "name 2..160 normalisé · description ≤ 1000 nettoyée ou NULL · price_per_unit > 0, max 10 chiffres et 2 décimales · stock et waste_threshold ≥ 0, max 10 chiffres et 3 décimales · si unit_type=unite alors stock et waste_threshold entiers"
    note for ProductUpdate "mise à jour partielle (exclude_unset) · champs non nullables refusés à NULL : name, category, unit_type, price_per_unit, stock, is_fresh, waste_threshold, is_active · si unit_type=unite les quantités fournies sont entières"
    note for ProductOut "price_per_unit sérialisé en chaîne à 2 décimales · stock et waste_threshold en chaînes à 3 décimales · jamais de hashed_password dans UserOut"
    note for deps "get_current_user : Bearer obligatoire, JWT HS256 vérifié (exp, iat, sub, role requis), utilisateur rechargé en base · require_role : 403 si le rôle en base n'est pas autorisé · les erreurs remontent au handler global de main.py"
```

**Règle de dépendance appliquée :** `routers → services → models` (et `schemas` pour les
contrats d'entrée/sortie). Les routers ne contiennent aucune règle métier ; les services ne
connaissent ni FastAPI ni HTTP (ils lèvent les `DomainError` typées) ; `main.py` traduit ces
exceptions en réponses JSON `{"detail": ...}` et ajoute `WWW-Authenticate: Bearer` pour les 401.
