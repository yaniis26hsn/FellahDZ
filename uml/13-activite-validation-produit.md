# 13 — Diagramme d'activité : validation d'un produit (création et mise à jour)

Chaîne de validation d'un produit producteur, de la soumission du formulaire React jusqu'à
l'écriture en base. La validation est **défensive à trois niveaux** : attributs HTML du formulaire
(indication UX), schémas Pydantic (contrat d'entrée), puis règles métier du service sur l'état
fusionné pour un `PATCH`.

## A. Diagramme d'activité

```mermaid
flowchart TD
    START(["Soumission ProductForm<br/>requête producteur authentifiée"]) --> PAYLOAD["buildPayload<br/>chaînes décimales · description vide → null<br/>harvest_date ISO ou null si non frais"]
    PAYLOAD --> METHOD{"POST /api/products<br/>ou PATCH /api/products/{id} ?"}

    METHOD -->|"POST"| PCREATE["Pydantic ProductCreate<br/>champs obligatoires présents"]
    METHOD -->|"PATCH"| PUPDATE["Pydantic ProductUpdate<br/>mise à jour partielle · champs non nullables ≠ null"]

    PCREATE --> PYDOK{"Validation Pydantic OK ?"}
    PUPDATE --> PYDOK

    PYDOK -->|"Non"| E422PYD["422 Unprocessable Entity<br/>detail FastAPI (liste de champs)<br/>normalisé en message français par api.client"]
    PYDOK -->|"Oui"| METHOD2{"Méthode ?"}

    METHOD2 -->|"POST"| PRICE["Prix fourni : validate_product_price"]
    METHOD2 -->|"PATCH"| OWNER["_get_owned_product<br/>SELECT WHERE id AND producer_id"]
    OWNER --> FOUND{"Produit possédé ?"}
    FOUND -->|"Non (inexistant ou autre producteur)"| E404["404 Produit introuvable."]
    FOUND -->|"Oui"| EMPTY{"updates = model_dump(exclude_unset)<br/>corps vide ?"}
    EMPTY -->|"Oui"| E422EMPTY["422 Aucune modification fournie."]
    EMPTY -->|"Non"| MERGE["Fusion avec l'état en base<br/>unit_type · stock · waste_threshold"]
    MERGE --> PRESENT{"price_per_unit fourni ?"}
    PRESENT -->|"Non"| QTY
    PRESENT -->|"Oui"| PRICE

    PRICE --> PRICEOK{"Prix fini, > 0<br/>et ≤ 99 999 999,99 ?"}
    PRICEOK -->|"Non"| E422PRICE["422 Le prix unitaire doit être<br/>strictement positif / trop élevé."]
    PRICEOK -->|"Oui"| QTY["validate_product_quantities"]

    QTY --> QTYOK{"Stock et seuil finis, ≥ 0<br/>et ≤ 9 999 999,999 ?"}
    QTYOK -->|"Non"| E422QTY["422 Stock/seuil négatif, non fini<br/>ou trop élevé."]
    QTYOK -->|"Oui"| UNIT{"unit_type = unite ?"}

    UNIT -->|"Oui"| INTEGRAL{"Stock et seuil entiers ?"}
    INTEGRAL -->|"Non"| E422UNIT["422 Pour un produit vendu à l'unité,<br/>stock et seuil doivent être des nombres entiers."]
    INTEGRAL -->|"Oui"| QUANT["Arrondi ROUND_HALF_UP<br/>prix → 0,01 · quantités → 0,001"]
    UNIT -->|"Non (poids)"| QUANT

    QUANT --> NULLS{"Champs obligatoires non nuls ?<br/>name, category, is_fresh, is_active"}
    NULLS -->|"Non"| E422NULL["422 Le champ « ... » ne peut pas être nul."]
    NULLS -->|"Oui"| MUTATE["Création ou mutation ORM<br/>POST : is_active = true<br/>PATCH : updated_at = utcnow()"]
    MUTATE --> COMMIT["commit() puis rechargement possédé<br/>joinedload(producer)"]
    COMMIT --> RESULT{"Méthode ?"}
    RESULT -->|"POST"| R201(["201 Created ProductOut"])
    RESULT -->|"PATCH"| R200(["200 OK ProductOut"])
```

> En pratique, pour `POST`, le contrôle « champs obligatoires non nuls » est déjà garanti par
> Pydantic (`ProductCreate` rend les champs requis non optionnels) ; la vérification explicite
> du service couvre surtout `PATCH` et reste une défense en profondeur.

## B. Règles de validation détaillées

| Champ | Contrainte HTML / UX (`ProductForm`) | Contrainte Pydantic | Règle service |
| --- | --- | --- | --- |
| `name` | requis, `minLength=2`, `maxLength=160` | 2..160, espaces normalisés | non nul sur `PATCH` |
| `description` | `maxLength=1000` | ≤ 1000, espaces normalisés, chaîne vide → `null` | — |
| `category` | liste `fruits` / `legumes` / `autres` | enum `Category` | non nulle sur `PATCH` |
| `unit_type` | liste `unite` / `poids` | enum `UnitType` | pilote la règle d'intégralité |
| `price_per_unit` | nombre, `min=0.01`, `step=0.01` | `Decimal > 0`, max 10 chiffres, 2 décimales | fini, > 0, ≤ `99999999.99`, quantifié `0.01` |
| `stock` | nombre ≥ 0, `step=1` si `unite` sinon `0.001` | `Decimal ≥ 0`, max 10 chiffres, 3 décimales | fini, ≥ 0, ≤ `9999999.999`, entier si `unite`, quantifié `0.001` |
| `waste_threshold` | nombre ≥ 0, `step=1` si `unite` sinon `0.001` | `Decimal ≥ 0`, max 10 chiffres, 3 décimales | idem `stock` |
| `is_fresh` | case à cocher (défaut vrai) | booléen | non nul sur `PATCH` |
| `harvest_date` | `datetime-local` affiché si `is_fresh` | normalisée en UTC naïve si fuseau fourni | `null` si non fournie |
| `is_active` | non exposé au formulaire | booléen (PATCH seulement) | non nul sur `PATCH` |

## C. Notes de comportement

- **Création** : `is_active` est toujours forcé à `true` ; `producer_id` provient exclusivement
  du JWT (`current_user.id`), jamais du corps de la requête.
- **Mise à jour partielle** : seuls les champs réellement présents dans le JSON sont appliqués
  (`exclude_unset`). Un champ non fourni conserve sa valeur en base ; un champ non nullable fourni
  à `null` est refusé (`422`) par Pydantic puis par le service.
- **Changement de `unit_type`** : si un produit `poids` devient `unite`, les valeurs de `stock` et
  `waste_threshold` fusionnées (nouvelles ou existantes) doivent être entières ; sinon `422` et
  aucune mutation n'est appliquée.
- **Atomicité** : toutes les vérifications ont lieu **avant** de modifier l'instance ORM ;
  `updated_at` n'est changé qu'en cas de succès, et un seul `commit()` clôt la mise à jour.
- **Format des réponses** : `ProductOut` sérialise `price_per_unit` en chaîne à 2 décimales et
  `stock` / `waste_threshold` en chaînes à 3 décimales ; le frontend ne convertit en `Number`
  que pour l'affichage (`lib/format.js`).
- **Message d'erreur 422** : Pydantic renvoie une liste de détails techniques ; `api/client.js`
  les traduit en libellés français (`Nom du produit : texte trop court`, etc.). Les
  `BusinessValidationError` du service renvoient déjà un `detail` français unique.
