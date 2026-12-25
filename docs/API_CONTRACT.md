# Contrat d'API — PanierLocal (Semaine 1, v0.1)

> Source de vérité pour le frontend et le backend. À mettre à jour dans la même PR que tout
> changement d'endpoint, de payload ou de code d'erreur. Documentation interactive : `/docs`.

## 1. Généralités

| Élément | Valeur |
| --- | --- |
| URL locale | `http://localhost:8000` (configurable côté frontend via `VITE_API_URL`) |
| Format | JSON UTF-8, `Content-Type: application/json` |
| Authentification | `Authorization: Bearer <jwt>` (HS256, expiration `exp` = 60 min par défaut) |
| CORS | uniquement les origines listées dans `CORS_ORIGINS` (séparées par des virgules) |
| Nombres décimaux | `Decimal` sérialisés en **chaînes** : prix `"1200.00"` (2 décimales), stock / seuil `"60.500"` (3 décimales) |
| Dates | ISO 8601 en UTC sans fuseau (`"2026-12-24T08:00:00"`) ; les dates avec fuseau envoyées par le client sont converties en UTC naïf |
| Endpoints de santé | `GET /health` et `GET /api/health` → `200 {"status": "ok", "service": "PanierLocal API"}` (sans accès base de données) |

### 1.1 Enums

| Enum | Valeurs |
| --- | --- |
| `role` | `client`, `producteur` |
| `category` | `fruits`, `legumes`, `autres` |
| `unit_type` | `unite` (quantité entière), `poids` (décimal en kg) |

### 1.2 Format des erreurs

- **Erreur métier / HTTP** : `{"detail": "message en français"}` — par exemple
  `{"detail": "Produit introuvable."}`.
- **Validation Pydantic** (`422`) : `{"detail": [{"type": "...", "loc": ["body", "champ"], "msg": "...", "input": ...}]}`.
  Les messages personnalisés (règles métier) sont en français ; le frontend les affiche tels quels.

| Code | Signification dans l'API |
| --- | --- |
| `200` | Lecture ou modification réussie |
| `201` | Compte ou produit créé |
| `204` | Produit désactivé (aucun corps) |
| `401` | Jeton absent, invalide, expiré ou compte inexistant — en-tête `WWW-Authenticate: Bearer` |
| `403` | Jeton valide mais rôle insuffisant (ex. client sur une route producteur) |
| `404` | Ressource inexistante **ou n'appartenant pas** au producteur connecté (aucune fuite d'information) |
| `409` | Conflit : email déjà enregistré à l'inscription |
| `422` | Validation Pydantic ou règle métier (stock décimal pour `unite`, PATCH vide, etc.) |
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
  "stock": "60.500",
  "is_fresh": true,
  "harvest_date": "2026-12-22T10:00:00",
  "waste_threshold": "10.000",
  "is_active": true,
  "created_at": "2026-12-25T10:00:00.123456"
}
```

**`ProductListOut`** : `{ "items": [ProductOut, ...], "total": 8, "limit": 50, "offset": 0 }`.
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
| `limit` | entier 1–100 | `50` | Taille de page |
| `offset` | entier ≥ 0 | `0` | Décalage |

Tri : `created_at` décroissant puis `id` décroissant. Les produits désactivés sont exclus.
Exemple : `GET /api/products?q=tomate&category=legumes&limit=24&offset=0`.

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

## 4. Codes d'erreur — exemples

| Situation | Requête | Réponse |
| --- | --- | --- |
| Jeton absent | `GET /api/auth/me` | `401 {"detail": "Authentification requise."}` |
| Jeton invalide / expiré | `GET /api/auth/me` avec `Bearer x` | `401 {"detail": "Jeton d'authentification invalide ou expiré."}` |
| Mauvais rôle | `POST /api/products` avec un JWT client | `403 {"detail": "Accès interdit pour votre rôle."}` |
| Email déjà utilisé | `POST /api/auth/register` | `409 {"detail": "Un compte existe déjà avec cet email."}` |
| Produit d'un autre producteur | `PATCH /api/products/3` | `404 {"detail": "Produit introuvable."}` |
| Stock décimal pour `unite` | `POST /api/products` (`stock: "1.5"`) | `422` (détail Pydantic en français) |
| Produit désactivé consulté | `GET /api/products/3` | `404 {"detail": "Produit introuvable."}` |
| Identifiants incorrects | `POST /api/auth/login` | `401 {"detail": "Email ou mot de passe incorrect."}` |

---

## 5. Hors périmètre de la Semaine 1

Non implémentés à ce stade (jours 6–10) : panier (`/api/cart`), commandes (`/api/orders`),
sous-commandes (`/api/suborders`), remise anti-gaspi, saisonnalité (`/api/seasonality`),
filtre `season` et filtre `producer_id` dans l'UI. Le contrat sera étendu dans la même PR que leur
implémentation.
