# 04 — Diagramme d'états-transitions : cycle de vie d'une sous-commande

Entité centrale : **`SubOrder`** (sous-commande indépendante reçue par un producteur après le
checkout).

```mermaid
stateDiagram-v2
    [*] --> en_attente : création au checkout

    en_attente --> acceptee : accepter [producteur propriétaire]
    en_attente --> refusee : refuser [producteur propriétaire]
    acceptee --> en_preparation : préparer [producteur propriétaire]
    en_preparation --> prete : marquer prête [producteur propriétaire]
    prete --> livree : marquer livrée [producteur propriétaire]

    livree --> [*]
    refusee --> [*]

    note right of en_attente : Toute transition non listée renvoie 409 ; producteur non propriétaire 403 ou 404 ; client 403.
```

## Règles et gardes

- **Transitions autorisées uniquement** :
  - `en_attente → acceptee` ou `en_attente → refusee` ;
  - `acceptee → en_preparation` ;
  - `en_preparation → prete` ;
  - `prete → livree`.
- **États terminaux** : `livree` et `refusee` (aucune transition sortante).
- **Contrôle d'accès** : seul le **producteur propriétaire** de la sous-commande peut demander une
  transition ; un autre producteur reçoit `403`/`404`, un client reçoit `403`.
- **Transition interdite** : toute autre transition (ex. `acceptee → livree`, `refusee → acceptee`,
  modification d'une sous-commande déjà `livree`) renvoie **`409 Conflict`**.
- **Statut de la commande parente (`Order`)** : dérivé dynamiquement, jamais modifié directement :
  - toutes les sous-commandes `en_attente` → `en_attente` ;
  - toutes `refusee` → `refusee` ;
  - toutes `livree` → `livree` ;
  - sinon → `en_cours`.

## Implémentation

La table de transitions est centralisée dans un seul module (ex. `services/order_state.py`) ;
les routes et le tableau de bord producteur appellent cette même fonction.
