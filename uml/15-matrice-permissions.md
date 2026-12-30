# 15 — Matrice des permissions et chaîne de garde JWT

Référentiel des accès de la Semaine 1 : qui peut appeler quel endpoint, avec quel rôle, sous
quelle condition de propriété, et quel code HTTP est renvoyé en cas de refus. Complète les
diagrammes de séquence [`09-sequence-authentification.md`](09-sequence-authentification.md) et
[`10-sequence-crud-produits.md`](10-sequence-crud-produits.md).

## A. Chaîne de garde d'une requête

```mermaid
flowchart TD
    REQ(["Requête HTTP"]) --> CORS["CORSMiddleware<br/>origine dans CORS_ORIGINS · méthodes GET/POST/PATCH/DELETE/OPTIONS<br/>headers Authorization, Content-Type, Accept"]
    CORS --> PROT{"Route protégée ?"}

    PROT -->|"Non : /health, /api/health,<br/>/api/auth/register, /api/auth/login,<br/>GET /api/products, GET /api/products/{id}"| HANDLER["Handler de la route"]
    PROT -->|"Oui"| BEARER{"En-tête Authorization:<br/>Bearer présent ?"}

    BEARER -->|"Non"| E401A["401 Authentification requise."]
    BEARER -->|"Oui"| JWT{"JWT HS256 valide<br/>signature · exp · iat · sub · role"}

    JWT -->|"Non"| E401B["401 Jeton d'authentification<br/>invalide ou expiré."]
    JWT -->|"Oui"| USER{"sub converti en int<br/>et utilisateur présent en base ?"}

    USER -->|"Non"| E401C["401 Compte introuvable<br/>ou jeton invalide."]
    USER -->|"Oui"| ROLE{"require_role :<br/>rôle en base autorisé ?"}

    ROLE -->|"Non"| E403["403 Accès interdit pour votre rôle."]
    ROLE -->|"Oui"| ROUTE2{"Route avec<br/>contrôle d'appartenance ?"}

    ROUTE2 -->|"Non : /api/auth/me,<br/>GET /api/products/mine, POST /api/products"| HANDLER
    ROUTE2 -->|"Oui : PATCH/DELETE /api/products/{id}"| OWN{"Produit WHERE id = {id}<br/>AND producer_id = current_user.id ?"}

    OWN -->|"Non"| E404["404 Produit introuvable.<br/>(inexistant ou propriétaire différent)"]
    OWN -->|"Oui"| VALID{"Validation Pydantic<br/>et règles métier ?"}

    VALID -->|"Non"| E422["422 Les données fournies sont invalides.<br/>(detail français ou liste de champs)"]
    VALID -->|"Oui"| HANDLER

    HANDLER --> OK(["Réponse 2xx<br/>200 · 201 · 204"])
    E401A --> MAP["Handler global DomainError<br/>{detail} + WWW-Authenticate: Bearer si 401"]
    E401B --> MAP
    E401C --> MAP
    E403 --> MAP
    E404 --> MAP
    E422 --> MAP
```

**Principes appliqués :**

- `HTTPBearer(auto_error=False)` : l'absence d'en-tête est gérée par `get_current_user` pour
  renvoyer un `401` français homogène avec `WWW-Authenticate: Bearer`.
- Le JWT est signé en **HS256** avec `SECRET_KEY` (≥ 32 octets) et contient `sub` (id
  utilisateur), `role`, `iat`, `exp` ; les quatre claims sont obligatoires au décodage.
- Le rôle est **relu en base** (`current_user.role`) pour l'autorisation ; le claim `role` du
  jeton n'est pas utilisé seul.
- Le contrôle d'appartenance est toujours fait **dans la requête SQL** (`Product.producer_id ==
  producer.id`), pas après coup en mémoire. Produit inexistant et produit d'un autre producteur
  renvoient le même `404` (pas de fuite d'existence).
- Aucune route ne renvoie `hashed_password` (`UserOut` n'expose que les champs publics).

## B. Matrice endpoint × rôle

Légende : **Anonyme** = sans JWT ; **Client** = JWT valide `role = client` ; **Producteur** =
JWT valide `role = producteur` ; **Propriétaire** = producteur dont l'id correspond à
`products.producer_id`.

| Endpoint | Anonyme | Client | Producteur (non propriétaire) | Producteur propriétaire | Erreurs principales |
| --- | --- | --- | --- | --- | --- |
| `GET /health` · `GET /api/health` | `200` | `200` | `200` | `200` | — (aucun accès base) |
| `POST /api/auth/register` | `201 TokenOut` | `201 TokenOut` | `201 TokenOut` | `201 TokenOut` | `422` champs invalides · `409` email déjà utilisé |
| `POST /api/auth/login` | `200 TokenOut` | `200 TokenOut` | `200 TokenOut` | `200 TokenOut` | `401` email ou mot de passe incorrect · `422` |
| `GET /api/auth/me` | `401` | `200 UserOut` | `200 UserOut` | `200 UserOut` | `401` jeton absent / invalide / expiré / compte supprimé |
| `GET /api/products` | `200 ProductListOut` (actifs seulement) | `200` | `200` | `200` | `422` query params invalides (`q > 120`, `limit` hors 1..100, `category` inconnue…) |
| `GET /api/products/{id}` | `200` si actif, sinon `404` | idem | idem | `200` si actif, sinon `404` | `404` produit inactif ou inexistant · `422` id < 1 |
| `GET /api/products/mine` | `401` | `403` | `200 ProductListOut` (ses produits, actifs **et** désactivés) | `200` | `401` · `403` rôle non producteur · `422` pagination |
| `POST /api/products` | `401` | `403` | `201 ProductOut` (créé pour lui-même) | `201` | `401` · `403` · `422` validation / règles prix-quantités-unité |
| `PATCH /api/products/{id}` | `401` | `403` | `404` | `200 ProductOut` | `401` · `403` · `404` (inexistant ou non possédé) · `422` (corps vide, champ nul, invariant violé) |
| `DELETE /api/products/{id}` | `401` | `403` | `404` | `204` sans corps (idempotent, désactivation logique) | `401` · `403` · `404` · `422` id < 1 |

> **Note** : `POST /api/products` n'a pas de contrôle d'appartenance sur une ressource existante ;
> le `producer_id` est toujours imposé depuis `current_user.id` et jamais lu dans le corps de la
> requête.

## C. Matrice des routes frontend

| Route React | Composant | Accès | Comportement |
| --- | --- | --- | --- |
| `/` | `Home` | Public | Catalogue public + recherche / catégorie / pagination ; CTA adapté si producteur connecté |
| `/login` | `Login` | Public | Formulaire de connexion, comptes de démo préremplissables ; si déjà connecté, redirige vers `from` ou `/producteur` (producteur) / `/` (client) |
| `/register` | `Register` | Public | Création de compte `client` ou `producteur` (nom de l'exploitation si producteur) |
| `/producteur` | `ProtectedRoute` → `ProducerDashboard` | Producteur connecté uniquement | Sans session : redirection vers `/login` (mémorise `from`) ; session `client` : écran « Accès réservé » ; session `producteur` : dashboard |
| `*` | `NotFound` | Public | Page 404 avec retour à l'accueil |

**Garde frontend = confort UX uniquement.** La sécurité réelle est appliquée côté serveur :
`ProtectedRoute` s'appuie sur `token` + `user.role` persistés dans `localStorage` (clé
`panierlocal-auth`), et toute réponse `401` d'une action protégée déclenche `logout()` puis la
redirection vers `/login`.

## D. Règles de visibilité des données

| Donnée / action | Règle |
| --- | --- |
| Catalogue public | Seuls les produits `is_active = true` sont listés et consultables par `GET /api/products/{id}` |
| Produits désactivés | Invisibles du public (`404` sur le détail), visibles et modifiables uniquement par leur producteur via `/api/products/mine` |
| Création de produit | `producer_id = current_user.id`, `is_active = true` ; champs `producer_id` / `is_active` non acceptés dans `ProductCreate` |
| Modification / suppression | Filtre SQL `id = {id} AND producer_id = current_user.id` ; sinon `404` |
| Profil utilisateur | `UserOut` : `id`, `email`, `full_name`, `role`, `farm_name`, `created_at` — jamais `hashed_password` |
| Mot de passe | Stocké uniquement en hash bcrypt (coût 12) ; limite 72 octets UTF-8 appliquée avant hachage ; jamais journalisé ni renvoyé |
| CORS | Origines strictement limitées à `CORS_ORIGINS` (liste séparée par virgules, issue de l'environnement) ; pas de wildcard `*` |
| Secrets | `SECRET_KEY`, `DATABASE_URL` etc. uniquement via variables d'environnement / `backend/.env` ignoré par Git ; `.env.example` fourni |
