# Contrat d'API — PanierLocal (Sprint 1, v0.2)

> Source de vérité pour le frontend et le backend. À mettre à jour dans la même PR que tout
> changement d'endpoint, de payload ou de code d'erreur. Documentation interactive : `/docs`.

## 1. Généralités

| Élément | Valeur |
| --- | --- |
| URL locale | `http://localhost:8000` (configurable côté frontend via `VITE_API_URL`) |
| Format | JSON UTF-8, `Content-Type: application/json` |
| Authentification | `Authorization: Bearer <jwt>` (HS256, expiration `exp` = 60 min par défaut) |
| CORS | uniquement les origines listées dans `CORS_ORIGINS` (séparées par des virgules) |
| Nombres décimaux | `Decimal` sérialisés en **chaînes** : prix `"1200.00"` (2 décimales), quantités / stock / seuil `"1.500"` (3 décimales) |
| Dates | ISO 8601 en UTC sans fuseau (`"2026-12-24T08:00:00"`) ; les dates avec fuseau envoyées par le client sont converties en UTC naïf |
| Endpoints de santé | `GET /health` et `GET /api/health` → `200 {"status": "ok", "service": "PanierLocal API"}` (sans accès base de données) |

### 1.1 Enums

| Enum | Valeurs |
| --- | --- |
| `role` | `client`, `producteur` |
| `category` | `fruits`, `legumes`, `autres` |
| `unit_type` | `unite` (quantité entière), `poids` (décimal en kg) |
| `SubOrderStatus` | `en_attente`, `acceptee`, `en_preparation`, `prete`, `livree`, `refusee` |
| `OrderStatus` | `en_attente`, `en_cours`, `livree`, `refusee` (dérivé, jamais stocké) |

### 1.2 Format des erreurs

- **Erreur métier / HTTP** : `{"detail": "message en français"}` — par exemple
  `{"detail": "Produit introuvable."}`.
- **Validation Pydantic** (`422`) : `{"detail": [{"type": "...", "loc": ["body", "champ"], "msg": "...", "input": ...}]}`.
  Les messages personnalisés (règles métier) sont en français ; le frontend les affiche tels quels.

| Code | Signification dans l'API |
| --- | --- |
| `200` | Lecture ou modification réussie |
| `201` | Compte, produit, article de panier ou commande créé |
| `204` | Produit désactivé ou article de panier retiré (aucun corps) |
| `401` | Jeton absent, invalide, expiré ou compte inexistant — en-tête `WWW-Authenticate: Bearer` |
| `403` | Jeton valide mais rôle insuffisant (ex. client sur une route producteur, producteur sur `/api/cart`) |
| `404` | Ressource inexistante **ou n'appartenant pas** au propriétaire connecté (aucune fuite d'information) : produit, article de panier, commande, sous-commande |
| `409` | Conflit : email déjà enregistré, stock insuffisant au panier/checkout, transition de statut interdite |
| `422` | Validation Pydantic ou règle métier (stock décimal pour `unite`, quantité invalide, panier vide, produit indisponible, etc.) |
| `500` | Erreur interne — `{"detail": "Erreur interne du serveur."}`, aucune trace exposée |

### 1.3 Objets

**`UserOut`**

```json
{
  "id": 1,
  "email": "client@panierlocal.dz",
  "full_name": "Amina Benali",
  "role": "client",
  "farm_name": null,
  "created_at": "2026-12-25T10:00:00.123456"
}
```

**`TokenOut`** (`expires_in` en secondes)

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": { "...": "UserOut" }
}
```

**`ProductOut`**

```json
{
  "id": 2,
  "producer_id": 2,
  "producer_name": "Karim Bensaid",
  "farm_name": "Ferme El Baraka",
  "name": "Tomates de campagne",
  "description": "Tomates fermes et parfumées, cultivées en plein champ à Tipaza.",
  "category": "legumes",
  "unit_type": "poids",
  "price_per_unit": "140.00",
  "discount_percent": 40,
  "final_unit_price": "84.00",
  "is_anti_waste": true,
  "is_seasonal": false,
  "stock": "60.500",
  "is_fresh": true,
  "harvest_date": "2026-12-22T10:00:00",
  "waste_threshold": "10.000",
  "is_active": true,
  "created_at": "2026-12-25T10:00:00.123456"
}
```

- `discount_percent`, `final_unit_price`, `is_anti_waste` sont **calculés dynamiquement** à chaque
  lecture et au checkout ; ils ne sont jamais stockés sur `Product`.
- Règle anti-gaspi exacte : `is_fresh = true` **ET** `harvest_date` renseignée **ET**
  `now - harvest_date > 48 h` (strict) **ET** `stock > waste_threshold` (strict) → remise `40 %`,
  `final_unit_price = round(price_per_unit × 0,60, 2)` (`Decimal`, `ROUND_HALF_UP`). Sinon
  `discount_percent = 0`, `final_unit_price = price_per_unit`, `is_anti_waste = false`.
- `is_seasonal` est vrai si `normalize(product.name)` correspond à une entrée du calendrier
  `seasonal_calendar` et que le mois courant (UTC) figure dans ses mois.
- `ProductListOut` : `{ "items": [ProductOut, ...], "total": 8, "limit": 50, "offset": 0 }`.
  `total` compte tous les produits correspondant aux filtres, avant pagination.

---

## 2. Authentification — `/api/auth`

### `POST /api/auth/register` — créer un compte (public) → `201 TokenOut`

Requête :

```json
{
  "email": "producteur@exemple.dz",
  "password": "MotDePasse123!",
  "full_name": "Karim Bensaid",
  "role": "producteur",
  "farm_name": "Ferme El Baraka"
}
```

| Champ | Règles |
| --- | --- |
| `email` | email valide, insensible à la casse et aux espaces, unique (`409` sinon) |
| `password` | 8 à 72 caractères et **≤ 72 octets UTF-8** (limite bcrypt) |
| `full_name` | 2 à 120 caractères, espaces normalisés |
| `role` | `client` ou `producteur` |
| `farm_name` | 1 à 160 caractères, **obligatoire** si `role = producteur` ; ignoré (mis à `null`) pour un client |

- Le mot de passe est hashé avec **bcrypt** (coût 12) et n'est jamais renvoyé.
- Réponse : `TokenOut` (l'utilisateur est connecté automatiquement).
- Erreurs : `409 {"detail": "Un compte existe déjà avec cet email."}` ; `422` (ex. exploitation
  manquante pour un producteur).

### `POST /api/auth/login` — connexion (public) → `200 TokenOut`

```json
{ "email": "client@panierlocal.dz", "password": "Client123!" }
```

- Erreur `401` (email inconnu ou mot de passe incorrect, message identique pour les deux cas) :
  `{"detail": "Email ou mot de passe incorrect."}`.

### `GET /api/auth/me` — profil courant (authentifié) → `200 UserOut`

- Sans jeton ou jeton invalide → `401`.

### Jeton JWT

- Algorithme `HS256`, clé `SECRET_KEY` (≥ 32 octets, jamais dans le dépôt).
- Claims : `sub` (id utilisateur en chaîne), `role`, `iat`, `exp` (tous requis à la vérification).
- Le rôle effectif est relu depuis la base à chaque requête (un rôle modifié en base s'applique
  immédiatement).

---

## 3. Produits — `/api/products`

Tous les produits appartiennent à un producteur (`producer_id`). Les routes publiques ne renvoient
que les produits **actifs**. Un producteur ne voit et ne modifie que **ses** produits ; un produit
absent ou appartenant à un autre producteur renvoie le même `404`.

### `GET /api/products` — catalogue public (public) → `200 ProductListOut`

| Paramètre | Type | Défaut | Description |
| --- | --- | --- | --- |
| `q` | string (≤ 120) | — | Recherche insensible à la casse dans `name` et `description` (les caractères `%` et `_` sont traités littéralement) |
| `category` | enum `category` | — | Filtre catégorie ; valeur inconnue → `422` |
| `producer_id` | entier ≥ 1 | — | Filtre producteur |
| `season` | booléen | `false` | Si `true`, ne garde que les produits **de saison** (mois courant UTC) ; valeur non booléenne → `422` |
| `limit` | entier 1–100 | `50` | Taille de page |
| `offset` | entier ≥ 0 | `0` | Décalage |

Tri : `created_at` décroissant puis `id` décroissant. Les produits désactivés sont exclus.
Le filtre `season=true` s'applique après les autres filtres ; `total` reflète les produits retenus.
Exemple : `GET /api/products?q=tomate&category=legumes&season=true&limit=24&offset=0`.

### `GET /api/products/mine` — produits du producteur (rôle `producteur`) → `200 ProductListOut`

- Paramètres : `limit` (1–100, défaut 50), `offset` (≥ 0).
- Inclut les produits **désactivés** (`is_active: false`) pour permettre leur réactivation.
- `401` sans jeton valide, `403` pour un client connecté.

### `GET /api/products/{product_id}` — détail public → `200 ProductOut`

- Produit actif uniquement ; produit absent ou désactivé → `404 {"detail": "Produit introuvable."}`.
- `product_id` doit être un entier ≥ 1 (`422` sinon).

### `POST /api/products` — créer un produit (rôle `producteur`) → `201 ProductOut`

Requête (`ProductCreate`) :

```json
{
  "name": "Tomates de campagne",
  "description": "Tomates fraîches du champ.",
  "category": "legumes",
  "unit_type": "poids",
  "price_per_unit": "140.00",
  "stock": "60.5",
  "is_fresh": true,
  "harvest_date": "2026-12-24T08:00:00",
  "waste_threshold": "10"
}
```

| Champ | Obligatoire | Règles |
| --- | --- | --- |
| `name` | oui | 2–160 caractères après normalisation des espaces |
| `description` | non | ≤ 1000 caractères ; chaîne vide → `null` |
| `category` | oui | `fruits` \| `legumes` \| `autres` |
| `unit_type` | oui | `unite` \| `poids` |
| `price_per_unit` | oui | `> 0`, au plus 2 décimales (stocké arrondi `ROUND_HALF_UP`) |
| `stock` | oui | `≥ 0`, au plus 3 décimales ; **entier** si `unit_type = unite` |
| `is_fresh` | non (défaut `true`) | booléen |
| `harvest_date` | non (`null`) | date/heure ISO (convertie en UTC naïf) |
| `waste_threshold` | non (défaut `"0"`) | `≥ 0`, au plus 3 décimales ; **entier** si `unit_type = unite` |

- Le propriétaire (`producer_id`) est toujours l'utilisateur connecté ; le produit est créé actif.
- `producer_name` et `farm_name` sont renvoyés dans `ProductOut`.
- Erreurs : `401`, `403` (client), `422` (ex. `unit_type = unite` avec `stock = "1.5"`).

### `PATCH /api/products/{product_id}` — modifier un de ses produits (rôle `producteur` propriétaire) → `200 ProductOut`

- Corps : tout sous-ensemble des champs de `ProductCreate`, plus `is_active` (booléen) pour
  réactiver (`true`) ou désactiver (`false`) un produit.
- Les champs non fournis restent inchangés ; un corps vide `{}` → `422`
  `{"detail": "Aucune modification fournie."}`.
- `null` explicite refusé (`422`) pour tous les champs sauf `description` et `harvest_date`.
- La règle `unite` est vérifiée sur l'**état fusionné** : un produit `poids` avec `stock = "12.5"`
  ne peut pas passer à `unite` sans fournir un stock entier dans la même requête (`422`).
- Produit inexistant ou appartenant à un autre producteur → `404`. Client → `403`.

### `DELETE /api/products/{product_id}` — désactiver un de ses produits (rôle `producteur` propriétaire) → `204`

- Suppression **logique** (`is_active = false`), idempotente.
- Le produit disparaît du catalogue public et de `GET /api/products/{id}` (`404`), mais reste
  visible dans `GET /api/products/mine` avec `is_active: false`.
- Réactivation via `PATCH {"is_active": true}`.
- Produit d'un autre producteur ou inexistant → `404`.

---

## 4. Saisonnalité — `/api/seasonality`

### `GET /api/seasonality` — calendrier nettoyé (public) → `200 SeasonalListOut`

```json
{
  "items": [
    { "normalized_name": "miel de jujubier", "display_name": "Miel de jujubier", "months": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] },
    { "normalized_name": "tomates de campagne", "display_name": "Tomates de Campagne", "months": [6, 7, 8, 9] }
  ],
  "total": 2
}
```

- `months` : liste triée de mois 1–12.
- Les entrées proviennent du CSV « sale » versionné (`backend/data/saisons_algerie.csv`), nettoyé et
  importé de façon **idempotente** par `python -m app.scripts.import_seasons` (ou par le seed).
- Normalisation : minuscules, suppression des accents (NFKD), ponctuation → espaces, espaces
  multiples réduits ; mois acceptés en chiffres ou noms français (`6;7`, `juin;juillet`,
  `Toute l'année`) ; doublons fusionnés ; lignes invalides ignorées et listées dans le rapport CLI.

---

## 5. Panier — `/api/cart`

Panier **serveur** : un seul panier par client (`role = client`), isolé des autres clients.
Les articles renvoient le `ProductOut` courant (avec prix dynamique) et les totaux de ligne.
Toute route exige un JWT client : `401` sans jeton, `403` pour un producteur.

**`CartItemOut`**

```json
{
  "id": 10,
  "product": { "...": "ProductOut" },
  "quantity": "1.500",
  "line_subtotal": "210.00",
  "line_discount": "84.00",
  "line_total": "126.00"
}
```

**`CartOut`**

```json
{
  "id": 4,
  "items": [{ "...": "CartItemOut" }],
  "item_count": 1,
  "subtotal": "210.00",
  "total_discount": "84.00",
  "total": "126.00"
}
```

- `item_count` = nombre de lignes distinctes du panier.
- `subtotal` = somme des prix avant remise, `total_discount` = remise anti-gaspi totale,
  `total` = montant final. Panier vide : `{"id": null, "items": [], "item_count": 0, "subtotal": "0.00", "total_discount": "0.00", "total": "0.00"}`.

### `GET /api/cart` → `200 CartOut`

Retourne le panier du client connecté (panier vide si aucun article).

### `POST /api/cart/items` → `201 CartOut`

```json
{ "product_id": 2, "quantity": "1.5" }
```

- `product_id` entier ≥ 1 ; `quantity` > 0, au plus 3 décimales.
- `unite` : quantité **entière** ≥ 1 (`"1.5"` → `422`). `poids` : décimal kg (`"1.5"` accepté).
- Si le produit est déjà dans le panier, la quantité est **ajoutée** à la ligne existante.
- Produit absent → `404 {"detail": "Produit introuvable."}` ; produit désactivé → `422`.
- Quantité résultante supérieure au stock → `409` (message avec le stock disponible).
- La réponse est le panier complet mis à jour.

### `PATCH /api/cart/items/{item_id}` → `200 CartOut`

```json
{ "quantity": "2" }
```

- Remplace la quantité de la ligne possédée par le client connecté.
- `422` quantité invalide / produit indisponible, `409` stock insuffisant.
- Ligne absente ou appartenant à un autre client → `404` (même message).

### `DELETE /api/cart/items/{item_id}` → `204`

- Retire la ligne possédée par le client connecté, sans corps de réponse.
- Ligne absente ou appartenant à un autre client → `404`.

---

## 6. Commandes — `/api/orders`

Routes réservées au rôle `client` (`401` sans jeton, `403` pour un producteur).

**`SubOrderItemOut`** (instantané figé au checkout)

```json
{
  "id": 1,
  "product_id": 2,
  "product_name": "Tomates de campagne",
  "unit_type": "poids",
  "quantity": "1.500",
  "unit_price": "140.00",
  "discount_percent": 40,
  "final_unit_price": "84.00",
  "line_total": "126.00"
}
```

**`SubOrderOut`**

```json
{
  "id": 3,
  "order_id": 7,
  "order_reference": "CMD-000007",
  "client_id": 1,
  "client_name": "Amina Benali",
  "producer_id": 2,
  "producer_name": "Karim Bensaid",
  "farm_name": "Ferme El Baraka",
  "status": "en_attente",
  "subtotal": "210.00",
  "total_discount": "84.00",
  "total": "126.00",
  "created_at": "2027-01-01T10:00:00",
  "updated_at": "2027-01-01T10:00:00",
  "items": [{ "...": "SubOrderItemOut" }]
}
```

**`OrderOut`**

```json
{
  "id": 7,
  "reference": "CMD-000007",
  "client_id": 1,
  "status": "en_attente",
  "total_amount": "2526.00",
  "total_discount": "84.00",
  "created_at": "2027-01-01T10:00:00",
  "sub_orders": [{ "...": "SubOrderOut" }]
}
```

- `OrderOut.status` est **dérivé** des sous-commandes : toutes `en_attente` → `en_attente` ; toutes
  `refusee` → `refusee` ; toutes `livree` → `livree` ; sinon `en_cours`.
- `Order.total_amount` est le montant final payé (après remises) ; `total_discount` la somme des
  remises. Chaque `SubOrder` porte `subtotal`, `total_discount` et `total`.

### `POST /api/orders` — valider le panier (rôle `client`) → `201 OrderOut`

Aucun corps requis. Transaction **atomique** :

1. Charge le panier du client ; panier vide → `422 {"detail": "Votre panier est vide."}`.
2. Verrouille les lignes produits (`SELECT ... FOR UPDATE` sur PostgreSQL) et revérifie chaque
   ligne : quantité valide (sinon `422`), produit actif (sinon `422`), stock suffisant (sinon `409`
   avec le produit concerné).
3. Calcule les prix avec la **même** fonction anti-gaspi que le catalogue/panier.
4. Crée **1 commande parente** (`CMD-000001`, `CMD-000002`, …) et **1 sous-commande par producteur
   distinct**, chacune au statut `en_attente`, avec les instantanés `SubOrderItem` (nom, unité,
   quantité, prix unitaire, remise, prix final, total ligne).
5. Décrémente les stocks, vide le panier et valide la transaction. Toute erreur annule tout
   (aucune commande partielle, aucun stock modifié, panier conservé).

### `GET /api/orders` — commandes du client → `200 OrderListOut`

- Paramètres : `limit` (1–100, défaut 50), `offset` (≥ 0).
- `{"items": [OrderOut, ...], "total": 2, "limit": 50, "offset": 0}`, tri les plus récentes d'abord.
- Un client ne voit que ses propres commandes.

### `GET /api/orders/{order_id}` — détail d'une commande client → `200 OrderOut`

- Commande absente ou appartenant à un autre client → `404 {"detail": "Commande introuvable."}`.

---

## 7. Sous-commandes — `/api/suborders`

Routes réservées au rôle `producteur` (`401` sans jeton, `403` pour un client). Un producteur ne
voit et ne modifie que **ses** sous-commandes ; une sous-commande absente ou d'un autre producteur
renvoie le même `404`.

### `GET /api/suborders` — sous-commandes du producteur → `200 SubOrderListOut`

- Paramètres : `status` (enum `SubOrderStatus`, optionnel), `limit` (1–100, défaut 50),
  `offset` (≥ 0).
- `{"items": [SubOrderOut, ...], "total": 1, "limit": 50, "offset": 0}`, les plus récentes d'abord.

### `PATCH /api/suborders/{sub_order_id}/status` — transition de statut → `200 SubOrderOut`

```json
{ "status": "acceptee" }
```

Transitions autorisées (machine à états centralisée) :

- `en_attente → acceptee` ou `en_attente → refusee` ;
- `acceptee → en_preparation` ;
- `en_preparation → prete` ;
- `prete → livree` ;
- `livree` et `refusee` sont **terminales**.

- Transition interdite (y compris modifier une sous-commande terminale) →
  `409 {"detail": "Transition de statut interdite : ..."}`.
- Statut inconnu dans le corps → `422` (validation Pydantic).
- Sous-commande d'un autre producteur ou inexistante → `404`.
- Le statut de la commande parente est recalculé dynamiquement côté réponse (`OrderOut`).

---

## 8. Codes d'erreur — exemples

| Situation | Requête | Réponse |
| --- | --- | --- |
| Jeton absent | `GET /api/auth/me` | `401 {"detail": "Authentification requise."}` |
| Jeton invalide / expiré | `GET /api/auth/me` avec `Bearer x` | `401 {"detail": "Jeton d'authentification invalide ou expiré."}` |
| Mauvais rôle | `POST /api/products` avec un JWT client | `403 {"detail": "Accès interdit pour votre rôle."}` |
| Mauvais rôle panier | `GET /api/cart` avec un JWT producteur | `403 {"detail": "Accès interdit pour votre rôle."}` |
| Mauvais rôle sous-commandes | `GET /api/suborders` avec un JWT client | `403 {"detail": "Accès interdit pour votre rôle."}` |
| Email déjà utilisé | `POST /api/auth/register` | `409 {"detail": "Un compte existe déjà avec cet email."}` |
| Produit d'un autre producteur | `PATCH /api/products/3` | `404 {"detail": "Produit introuvable."}` |
| Stock décimal pour `unite` | `POST /api/products` (`stock: "1.5"`) | `422` (détail Pydantic en français) |
| Produit désactivé consulté | `GET /api/products/3` | `404 {"detail": "Produit introuvable."}` |
| Quantité décimale pour `unite` | `POST /api/cart/items` (`quantity: "1.5"`) | `422 {"detail": "Pour un produit vendu à l'unité, la quantité doit être un nombre entier."}` |
| Article d'un autre client | `PATCH /api/cart/items/10` | `404 {"detail": "Article de panier introuvable."}` |
| Panier vide | `POST /api/orders` | `422 {"detail": "Votre panier est vide."}` |
| Stock insuffisant | `POST /api/orders` | `409 {"detail": "Stock insuffisant pour « Tomates de campagne » (disponible : 1.000)."}` |
| Commande d'un autre client | `GET /api/orders/7` | `404 {"detail": "Commande introuvable."}` |
| Transition interdite | `PATCH /api/suborders/3/status` (`acceptee → livree`) | `409 {"detail": "Transition de statut interdite : acceptee → livree."}` |
| Sous-commande d'un autre producteur | `PATCH /api/suborders/3/status` | `404 {"detail": "Sous-commande introuvable."}` |
| Identifiants incorrects | `POST /api/auth/login` | `401 {"detail": "Email ou mot de passe incorrect."}` |

---

## 9. Hors périmètre du MVP

Non implémenté (hors périmètre assumé du Sprint 1) : paiement en ligne, suivi de livraison,
notifications/chat. Le backend du Sprint 1 couvre l'authentification, le catalogue, le panier
serveur, le checkout éclaté en sous-commandes, la machine à états, la remise anti-gaspi dynamique
et la saisonnalité (import CSV nettoyé, badge et filtre `season`).
