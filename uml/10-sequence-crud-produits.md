# 10 — Diagramme de séquence : CRUD producteur et contrôle d'appartenance

Flux producteur de la Semaine 1 : création (`POST /api/products`), modification ou réactivation
(`PATCH /api/products/{id}`) et désactivation logique (`DELETE /api/products/{id}`). Toutes ces
routes exigent un JWT valide avec le rôle `producteur` **et** vérifient l'appartenance du produit
au producteur connecté.

## A. Création — `POST /api/products`

```mermaid
sequenceDiagram
    autonumber
    actor P as Producteur
    participant UI as ProducerDashboard
    participant API as Router products
    participant D as deps (require_role)
    participant SCH as Schéma ProductCreate
    participant S as Service products
    participant DB as Base de données

    P->>UI: Remplir ProductForm puis cliquer « Ajouter le produit »
    UI->>UI: buildPayload(form) — chaînes décimales, harvest_date ISO ou null
    UI->>API: POST /api/products (Bearer JWT) + body
    API->>D: require_role(producteur)

    alt JWT absent, expiré ou invalide
        D-->>UI: 401 (WWW-Authenticate: Bearer)
        UI->>UI: logout() + redirection /login
    else Rôle différent de producteur
        D-->>UI: 403 detail "Accès interdit pour votre rôle."
        UI-->>P: Alerte d'erreur française
    else Producteur authentifié
        API->>SCH: Validation Pydantic (types, bornes, champs)
        alt Données invalides
            SCH-->>API: ValidationError
            API-->>UI: 422 (detail FastAPI normalisé par api.client)
            UI-->>P: Alerte d'erreur
        else Données valides
            API->>S: create_product(db, producer, payload)
            S->>S: validate_product_price(price_per_unit)
            S->>S: validate_product_quantities(unit_type, stock, waste_threshold)

            alt Règle métier violée (prix, quantités, unité)
                S-->>API: BusinessValidationError 422
                API-->>UI: 422 detail français
                UI-->>P: Alerte d'erreur
            else Règles respectées
                S->>DB: INSERT product (producer_id = producer.id, is_active = true) + commit
                S->>DB: SELECT produit créé avec joinedload(producer) (contrôle d'appartenance)
                S-->>API: Product (Decimal quantifiés)
                API-->>UI: 201 Created ProductOut (Decimal sérialisés en chaînes)
                UI->>UI: Ajout en tête de liste + message de succès + reset formulaire
                UI-->>P: Confirmation « produit ajouté » — le produit est éligible au catalogue public
            end
        end
    end
```

**Branche `unite` :** `validate_product_quantities` exige un stock et un seuil entiers et renvoie
sinon le message `Pour un produit vendu à l'unité, le stock et le seuil anti-gaspi doivent être
des nombres entiers.` (422). En mode `poids`, les décimales sont acceptées et quantifiées à
3 décimales (`ROUND_HALF_UP`).

## B. Modification, réactivation, désactivation et propriété

```mermaid
sequenceDiagram
    autonumber
    actor P as Producteur
    participant UI as ProducerDashboard
    participant API as Router products
    participant D as deps (require_role)
    participant SCH as Schéma ProductUpdate
    participant S as Service products
    participant DB as Base de données

    alt Modification ou réactivation
        P->>UI: Cliquer « Modifier » puis enregistrer, ou « Réactiver »
        UI->>API: PATCH /api/products/{id} (Bearer JWT) + champs
    else Désactivation
        P->>UI: Cliquer « Désactiver » puis confirmer
        UI->>API: DELETE /api/products/{id} (Bearer JWT)
    end

    API->>D: require_role(producteur)
    alt Non authentifié
        D-->>UI: 401
        UI->>UI: logout() + redirection /login
    else Rôle client ou autre
        D-->>UI: 403 detail "Accès interdit pour votre rôle."
        UI-->>P: Alerte d'erreur
    else Producteur authentifié
        opt PATCH
            API->>SCH: Validation Pydantic partielle
            Note over SCH: champs non nullables refusés à NULL · quantités unite entières si unit_type fourni
            alt Corps invalide
                SCH-->>API: ValidationError
                API-->>UI: 422
                UI-->>P: Alerte d'erreur
            end
        end

        API->>S: update_product / deactivate_product
        S->>DB: SELECT product WHERE id = {id} AND producer_id = producer.id (joinedload producer)

        alt Produit inexistant OU appartenant à un autre producteur
            S-->>API: NotFoundError 404
            API-->>UI: 404 detail "Produit introuvable."
            Note over S,UI: Même réponse 404 dans les deux cas (pas de fuite d'existence)
            UI-->>P: Alerte d'erreur
        else Produit appartenant au producteur connecté
            alt DELETE
                S->>S: Si is_active = true alors is_active = false, updated_at = utcnow
                S->>DB: commit si modifié
                S-->>API: None
                API-->>UI: 204 No Content
                UI->>UI: Ligne mise à jour « Désactivé » + message de succès
                UI-->>P: Confirmation — produit masqué du catalogue public
            else PATCH
                S->>S: updates = model_dump(exclude_unset = true)
                alt Aucun champ fourni (corps {})
                    S-->>API: BusinessValidationError 422
                    API-->>UI: 422 detail "Aucune modification fournie."
                    UI-->>P: Alerte d'erreur
                else Au moins un champ
                    S->>S: Fusion unit_type / stock / waste_threshold avec l'état en base
                    S->>S: validate_product_quantities et validate_product_price
                    alt Invariant violé
                        S-->>API: BusinessValidationError 422
                        API-->>UI: 422 detail français
                        UI-->>P: Alerte d'erreur
                    else Invariants valides
                        S->>S: Appliquer les champs + updated_at = utcnow
                        S->>DB: commit
                        S->>DB: Recharger le produit possédé (joinedload producer)
                        S-->>API: Product
                        API-->>UI: 200 OK ProductOut
                        UI->>UI: Remplacer la ligne éditée + message de succès
                        UI-->>P: Confirmation — réactivé si is_active = true
                    end
                end
            end
        end
    end
```

## Récapitulatif des contrôles

| Contrôle | Où | Résultat en cas d'échec |
| --- | --- | --- |
| JWT présent, signé HS256, non expiré | `deps.get_current_user` | `401` |
| Rôle `producteur` en base | `deps.require_role(Role.PRODUCTEUR)` | `403` |
| Validité des champs / bornes Pydantic | `ProductCreate` / `ProductUpdate` | `422` |
| Propriété `product_id` + `producer_id` | `_get_owned_product` | `404` (même message si inexistant) |
| `PATCH` vide | `update_product` (`exclude_unset`) | `422` « Aucune modification fournie. » |
| Règles prix / quantités / unité | `validate_product_price` / `validate_product_quantities` | `422` |
| `DELETE` déjà désactivé | `deactivate_product` | `204` (idempotent) |

Le frontend `ProducerDashboard` recharge la liste via `GET /api/products/mine?limit=100` au
montage et après `reloadKey` ; toute réponse `401` déclenche `logout()` puis
`navigate('/login', { replace: true })`.
