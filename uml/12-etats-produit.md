# 12 — Diagramme d'états-transitions : cycle de vie d'un produit

Un `Product` possède un état de cycle de vie persisté par le booléen **`is_active`**. Il n'existe
aucune suppression physique via l'API : `DELETE /api/products/{id}` est une **désactivation
logique** (soft delete), réversible par `PATCH /api/products/{id}` avec `{"is_active": true}`.

## A. Diagramme d'états

```mermaid
stateDiagram-v2
    [*] --> Actif : POST /api/products (is_active = true)

    state "Actif (is_active = true)" as Actif
    state "Désactivé (is_active = false)" as Desactive

    Actif --> Actif : PATCH /api/products/{id}
    Actif --> Desactive : DELETE /api/products/{id} → 204
    Actif --> Desactive : PATCH /api/products/{id} {is_active: false} → 200

    Desactive --> Desactive : PATCH /api/products/{id}
    Desactive --> Desactive : DELETE /api/products/{id} → 204 (idempotent)
    Desactive --> Actif : PATCH /api/products/{id} {is_active: true} → 200

    Actif --> [*] : suppression du compte producteur (CASCADE, hors API)
    Desactive --> [*] : suppression du compte producteur (CASCADE, hors API)

    note right of Actif : Visible dans GET /api/products et GET /api/products/{id} · toujours visible dans GET /api/products/mine pour son producteur · modifiable par son producteur (200)
    note right of Desactive : Masqué du catalogue public (absent de GET /api/products, GET /api/products/{id} renvoie 404) · toujours visible dans GET /api/products/mine et modifiable
```

## B. Transitions, acteurs et réponses HTTP

| État initial | Action / endpoint | Acteur autorisé | Condition | État final | Réponse |
| --- | --- | --- | --- | --- | --- |
| *(aucun)* | `POST /api/products` | Producteur authentifié | Création valide | `Actif` | `201 ProductOut` |
| `Actif` | `PATCH /api/products/{id}` | Producteur **propriétaire** | Champs valides, non vides | `Actif` | `200 ProductOut` |
| `Actif` | `DELETE /api/products/{id}` | Producteur **propriétaire** | — | `Désactivé` | `204` sans corps |
| `Actif` | `PATCH /api/products/{id}` `{"is_active": false}` | Producteur **propriétaire** | — | `Désactivé` | `200 ProductOut` |
| `Désactivé` | `PATCH /api/products/{id}` | Producteur **propriétaire** | Champs valides, non vides | `Désactivé` | `200 ProductOut` |
| `Désactivé` | `DELETE /api/products/{id}` | Producteur **propriétaire** | — (idempotent, rien à modifier) | `Désactivé` | `204` sans corps |
| `Désactivé` | `PATCH /api/products/{id}` `{"is_active": true}` | Producteur **propriétaire** | — | `Actif` | `200 ProductOut` |

**Transitions refusées :**

| Situation | Statut | Détail |
| --- | --- | --- |
| Aucun JWT / JWT invalide ou expiré | `401` | `Authentification requise.` ou jeton invalide/expiré |
| JWT valide mais rôle `client` | `403` | `Accès interdit pour votre rôle.` |
| Produit inexistant | `404` | `Produit introuvable.` |
| Produit appartenant à un autre producteur | `404` | `Produit introuvable.` (même message : pas de fuite d'existence) |
| `PATCH` avec corps `{}` | `422` | `Aucune modification fournie.` |
| `PATCH` avec champ non nullable à `null` | `422` | `Le champ « ... » ne peut pas être nul.` |
| Stock/seuil non entiers pour `unit_type = unite` | `422` | Message d'entier obligatoire pour les produits à l'unité |
| Prix ≤ 0 ou quantités négatives / hors bornes | `422` | Message métier français |

## C. Invariants et effets de bord

- `is_active` vaut `true` à la création ; il n'est jamais `null`.
- Chaque transition ou modification met à jour `updated_at = utcnow()` (UTC naïf).
- Les invariants **prix / stock / seuil / type d'unité** sont validés sur l'**état fusionné**
  (valeur fournie ou valeur existante) avant toute mutation de l'ORM.
- `GET /api/products/mine` retourne les produits actifs **et** désactivés du producteur connecté,
  triés par `created_at DESC, id DESC`.
- `GET /api/products/{id}` et `GET /api/products` filtrent sur `is_active = true` : un produit
  désactivé est indiscernable d'un produit inexistant pour le public (`404`).
- La suppression d'un compte producteur (non exposée par l'API en Semaine 1) supprime ses
  produits en base via `ON DELETE CASCADE` lorsque les clés étrangères sont appliquées
  (PostgreSQL).
