# 09 — Diagramme de séquence : inscription, connexion et requête authentifiée

Flux d'authentification implémentés en Semaine 1 : `POST /api/auth/register`,
`POST /api/auth/login`, `GET /api/auth/me` et la chaîne de garde JWT utilisée par toutes les
routes protégées (`Authorization: Bearer <token>`).

## A. Inscription — `POST /api/auth/register`

```mermaid
sequenceDiagram
    autonumber
    actor U as Visiteur
    participant FE as Frontend React
    participant R as Router auth
    participant P as Schéma UserRegister
    participant S as Service auth
    participant SEC as security bcrypt
    participant DB as Base de données

    U->>FE: Soumettre le formulaire d'inscription
    FE->>R: POST /api/auth/register (email, password, full_name, role, farm_name)
    R->>P: Validation Pydantic

    alt Données invalides
        P-->>R: ValidationError
        R-->>FE: 422 Unprocessable Entity (liste detail)
        FE-->>U: Messages français normalisés par api.client
    else Données valides
        R->>S: register_user(db, payload)
        S->>DB: SELECT user WHERE email = email normalisé
        alt Email déjà utilisé
            S-->>R: ConflictError 409
            R-->>FE: 409 detail "Un compte existe déjà avec cet email."
            FE-->>U: Alerte d'erreur
        else Email disponible
            S->>SEC: hash_password(password)
            SEC-->>S: hash bcrypt (coût 12, sel aléatoire)
            S->>DB: INSERT user + commit
            alt IntegrityError (course concurrente)
                S->>DB: rollback
                S-->>R: ConflictError 409
                R-->>FE: 409 detail "Un compte existe déjà avec cet email."
            else Commit réussi
                S->>DB: refresh(user)
                S->>SEC: create_access_token(user.id, role)
                SEC-->>S: JWT HS256 (sub, role, iat, exp)
                S-->>R: TokenOut (access_token, token_type=bearer, expires_in, user)
                R-->>FE: 201 Created TokenOut
                FE->>FE: setAuthToken + store Zustand persisté (localStorage)
                FE-->>U: Session ouverte, redirection
            end
        end
    end
```

**Validations portées par `UserRegister` :** email normalisé (espaces supprimés, minuscules) ;
mot de passe de 8 à 72 caractères **et** au plus 72 octets UTF-8 (limite bcrypt) ; nom complet
nettoyé de 2 à 120 caractères ; `farm_name` obligatoire si `role = producteur` et forcé à `null`
si `role = client`.

## B. Connexion — `POST /api/auth/login`

```mermaid
sequenceDiagram
    autonumber
    actor U as Utilisateur
    participant FE as Frontend React
    participant R as Router auth
    participant P as Schéma UserLogin
    participant S as Service auth
    participant SEC as security bcrypt
    participant DB as Base de données

    U->>FE: Saisir email et mot de passe
    FE->>R: POST /api/auth/login
    R->>P: Validation Pydantic (email normalisé, password 1..256)
    alt Données invalides
        P-->>R: ValidationError
        R-->>FE: 422
        FE-->>U: Message français
    else Données valides
        R->>S: authenticate_user(db, payload)
        S->>DB: SELECT user WHERE email = email normalisé
        alt Utilisateur absent
            S-->>R: AuthenticationError 401
            R-->>FE: 401 detail "Email ou mot de passe incorrect." + WWW-Authenticate Bearer
            FE-->>U: Message d'erreur générique
        else Utilisateur trouvé
            S->>SEC: verify_password(password, hashed_password)
            alt Mot de passe incorrect
                SEC-->>S: false
                S-->>R: AuthenticationError 401
                R-->>FE: 401 detail "Email ou mot de passe incorrect."
            else Mot de passe valide
                SEC-->>S: true
                S->>SEC: create_access_token(user.id, user.role)
                SEC-->>S: JWT HS256 (sub, role, iat, exp)
                S-->>R: TokenOut
                R-->>FE: 200 OK TokenOut
                FE->>FE: setAuthToken + store Zustand persisté
                FE-->>U: Redirection (accueil ou /producteur)
            end
        end
    end
```

**Point de sécurité :** le même message `401` est renvoyé pour un email inconnu ou un mot de
passe erroné (pas d'énumération de comptes). Le JWT vit
`ACCESS_TOKEN_EXPIRE_MINUTES` minutes (configurable, borné à 1..43200) ; `expires_in` est fourni
en secondes dans la réponse.

## C. Requête protégée — chaîne `get_current_user` / `require_role`

Exemple : `GET /api/auth/me` ou `GET /api/products/mine` (rôle `producteur` requis).

```mermaid
sequenceDiagram
    autonumber
    actor U as Utilisateur
    participant FE as Frontend React
    participant R as Route protégée
    participant D as deps (Bearer + rôle)
    participant SEC as security JWT
    participant DB as Base de données

    U->>FE: Ouvrir une page ou lancer une action protégée
    FE->>R: Requête HTTP + Authorization: Bearer JWT
    R->>D: Dépendance get_current_user
    alt En-tête absent ou schéma différent de Bearer
        D-->>FE: 401 detail "Authentification requise." + WWW-Authenticate Bearer
    else Jeton présent
        D->>SEC: decode_access_token(token)
        SEC->>SEC: Vérifier signature HS256, exp, iat, sub, role requis
        alt Jeton invalide ou expiré
            SEC-->>D: AuthenticationError 401
            D-->>FE: 401 detail "Jeton d'authentification invalide ou expiré."
        else Jeton valide
            SEC-->>D: payload (sub, role, iat, exp)
            D->>D: Convertir sub en int
            D->>DB: db.get(User, user_id)
            alt Compte introuvable
                D-->>FE: 401 detail "Compte introuvable ou jeton invalide."
            else Compte trouvé
                D-->>R: current_user (utilisateur ORM)
                opt Route avec require_role
                    R->>D: role_dependency(current_user)
                    alt Rôle en base non autorisé
                        D-->>FE: 403 detail "Accès interdit pour votre rôle."
                    else Rôle autorisé
                        D-->>R: current_user autorisé
                    end
                end
                R-->>FE: 200 Réponse métier
            end
        end
    end
    opt 401 reçu côté frontend sur une action protégée
        FE->>FE: logout() (token + user effacés) puis redirection /login
    end
```

**Notes :**

- `HTTPBearer(auto_error=False)` : l'absence d'en-tête est traitée par notre code (401 français
  homogène) plutôt que par la réponse par défaut de FastAPI.
- Le rôle est **relu en base** via `current_user.role` pour l'autorisation ; le claim `role` du
  JWT doit être présent au décodage mais ne suffit pas à autoriser une action.
- Le frontend persiste `token` et `user` dans `localStorage` (clé `panierlocal-auth`) et
  revalide la session au démarrage via `GET /api/auth/me` (`refreshMe`) ; un `401` purge la
  session.
- Le handler global `DomainError` de `main.py` sérialise `{"detail": message}` et ajoute
  `WWW-Authenticate: Bearer` pour les 401.
