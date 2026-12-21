# 02 — Diagramme de classes (modèle de données)

Entités métier persistées, enums, associations et méthodes clés. Ce diagramme sert de plan
directeur aux modèles SQLAlchemy.

```mermaid
classDiagram
    direction LR

    class User {
        +int id
        +string email
        +string hashed_password
        +string full_name
        +string farm_name
        +Role role
        +datetime created_at
    }

    class Product {
        +int id
        +int producer_id
        +string name
        +string description
        +Category category
        +UnitType unit_type
        +Decimal price_per_unit
        +Decimal stock
        +bool is_fresh
        +datetime harvest_date
        +Decimal waste_threshold
        +bool is_active
        +datetime created_at
        +compute_pricing(now) Pricing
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
        +string reference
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
        +apply_transition(target) bool
    }

    class SubOrderItem {
        +int id
        +int sub_order_id
        +int product_id
        +string product_name
        +UnitType unit_type
        +Decimal quantity
        +Decimal unit_price
        +int discount_percent
        +Decimal final_unit_price
        +Decimal line_total
    }

    class SeasonalCalendar {
        +int id
        +string normalized_name
        +string display_name
        +string months
        +is_in_season(month) bool
    }

    class Pricing {
        <<ValueObject>>
        +Decimal unit_price
        +Decimal final_unit_price
        +int discount_percent
        +bool is_anti_waste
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

    class SubOrderStatus {
        <<enumeration>>
        en_attente
        acceptee
        en_preparation
        prete
        livree
        refusee
    }

    class OrderStatus {
        <<enumeration>>
        en_attente
        en_cours
        livree
        refusee
    }

    User "1" --> "0..*" Product : propose
    User "1" --> "0..1" Cart : possède
    User "1" --> "0..*" Order : passe
    User "1" --> "0..*" SubOrder : traite

    Cart "1" *-- "0..*" CartItem : contient
    CartItem "0..*" --> "1" Product : référence

    Order "1" *-- "1..*" SubOrder : ventile
    SubOrder "1" *-- "1..*" SubOrderItem : détaille
    SubOrderItem "0..*" --> "0..1" Product : snapshot de

    Product ..> SeasonalCalendar : correspond par nom normalisé
    Product ..> Pricing : calcule
    Order ..> OrderStatus : dérive

    User "1" --> "1" Role
    Product "1" --> "1" Category
    Product "1" --> "1" UnitType
    SubOrder "1" --> "1" SubOrderStatus
```

## Notes de conception

- **Montants et quantités** : toujours `Decimal` (jamais `float`), arrondis monétaires à 2 décimales
  avec `ROUND_HALF_UP`. En JSON, les valeurs `Decimal` sont sérialisées en chaînes.
- **Typologie des quantités** : `UnitType.unite` impose une quantité entière >= 1 ;
  `UnitType.poids` accepte un décimal > 0 (kg).
- **`SubOrderItem` est un snapshot** : nom du produit, type d'unité, quantité, prix unitaire,
  pourcentage de remise, prix final et total de ligne sont figés au checkout. Une commande passée
  reste exacte même si le produit change ou est désactivé ; `product_id` peut devenir `NULL` si un
  produit est supprimé.
- **`OrderStatus` est dérivé** des sous-commandes (`derive_status()`), jamais stocké comme source de
  vérité :
  - toutes `en_attente` → `en_attente` ;
  - toutes `refusee` → `refusee` ;
  - toutes `livree` → `livree` ;
  - sinon → `en_cours`.
- **`Pricing`** est un objet valeur non persisté, retourné par `compute_pricing(product, now)`.
  Aucune remise anti-gaspi n'est stockée sur `Product` : elle est recalculée dynamiquement.
- **`SeasonalCalendar`** est relié fonctionnellement à `Product` par
  `normalize_name(product.name) == normalized_name` ; `months` stocke les mois (1–12) où le produit
  est de saison. Le champ `normalized_name` est unique.
- **Index** prévus : clés étrangères (`producer_id`, `client_id`, `cart_id`, `order_id`,
  `sub_order_id`, `product_id`) et colonnes filtrées (`Product.category`, `Product.name`,
  `SubOrder.status`, `SeasonalCalendar.normalized_name`).
