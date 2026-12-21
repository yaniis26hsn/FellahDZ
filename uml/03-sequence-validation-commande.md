# 03 — Diagramme de séquence : validation du panier et éclatement en sous-commandes

Flux critique : **le client valide son panier multi-producteurs** → création d'**une commande
parente** et d'**une sous-commande indépendante par producteur**, dans une seule transaction.

```mermaid
sequenceDiagram
    autonumber
    actor C as Client
    participant F as Frontend React
    participant API as FastAPI /api/orders
    participant S as Service orders.checkout
    participant P as Service pricing
    participant DB as PostgreSQL

    C->>F: Cliquer « Valider la commande »
    F->>API: POST /api/orders (Bearer JWT)
    API->>API: get_current_user + require_role(client)

    alt JWT invalide ou rôle incorrect
        API-->>F: 401 ou 403
        F-->>C: Message d'erreur
    else JWT valide
        API->>S: checkout(db, client)
        S->>DB: SELECT cart + cart_items du client

        alt Panier vide
            S-->>API: BusinessValidationError - panier vide
            API-->>F: 422 detail panier vide
        else Panier non vide
            S->>DB: SELECT products ... FOR UPDATE

            loop Pour chaque ligne du panier
                S->>S: validate_quantity(unit_type, quantity)

                alt Quantité invalide (ex. 1.5 pour unite)
                    S-->>API: BusinessValidationError
                    API-->>F: 422 detail quantité invalide
                else Quantité valide
                    alt Stock insuffisant
                        S-->>API: ConflictError
                        API-->>F: 409 detail stock insuffisant
                    else Stock suffisant
                        S->>P: compute_pricing(product, now)
                        P-->>S: unit_price, final_unit_price, discount_percent, is_anti_waste
                    end
                end
            end

            S->>DB: INSERT orders (1 commande parente)

            loop Pour chaque producteur distinct du panier
                S->>DB: INSERT sub_orders (statut en_attente)
                loop Pour chaque produit de ce producteur
                    S->>DB: INSERT sub_order_items (snapshot nom, unité, prix, remise, quantité)
                    S->>DB: UPDATE products SET stock = stock - quantity
                end
            end

            S->>DB: DELETE cart_items du client
            S->>DB: COMMIT

            S-->>API: OrderOut (1 commande parente + N sous-commandes)
            API-->>F: 201 Created
            F-->>C: Redirection vers /commandes et message de succès
        end
    end

    Note over S,DB: Transaction unique : toute erreur annule l'ensemble (rollback).
```

## Points clés

- **Atomicité / concurrence** : le checkout s'exécute dans une transaction ; les lignes produits
  sont verrouillées avec `SELECT ... FOR UPDATE` sous PostgreSQL pour empêcher la survente.
  Toute erreur (`422`, `409`) provoque le rollback complet.
- **Typologie** : `validate_quantity` vérifie `unite` (entier >= 1) ou `poids` (décimal > 0 kg) ;
  une quantité invalide renvoie `422`.
- **Prix et remise** : `compute_pricing(product, now)` est la **même fonction** que celle utilisée
  par le catalogue et le panier ; la remise anti-gaspi (-40 %) est donc identique à l'affichage et
  à la facturation.
- **Ventilation** : 1 `Order` parente + N `SubOrder` (une par producteur distinct) ; chaque
  `SubOrderItem` fige le snapshot des prix et de la remise.
- **Après succès** : le stock est décrémenté, le panier est vidé, la commande parente est renvoyée
  avec ses sous-commandes.
