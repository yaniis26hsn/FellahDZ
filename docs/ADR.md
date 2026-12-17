# Journal des Décisions d'Architecture (ADR) — PanierLocal

## ADR-001 — Modélisation commande parente / sous-commandes & concurrence

**Contexte** : un panier peut contenir des produits de plusieurs producteurs. Lors de la validation,
chaque producteur doit suivre sa propre commande indépendamment, tout en conservant une commande
globale côté client. Il faut aussi éviter la survente lorsque deux clients valident simultanément.

**Options envisagées**

1. Une table `orders` unique avec une colonne `producer_id` (une ligne par producteur) et un
   groupement applicatif : simple, mais pas de notion de commande parente ni de référence client.
2. Une commande parente `orders` + des sous-commandes `sub_orders` + des lignes
   `sub_order_items` (aproche retenue).
3. Statuts stockés sur la commande parente et recalculés sur les sous-commandes : source de
   vérité dupliquée et risque d'incohérence.

**Décision** : option 2.

- `Order` porte la référence (`CMD-000001`), le client et les totaux globaux.
- `SubOrder` porte le statut (`en_attente`, `acceptee`, `en_preparation`, `prete`, `livree`,
  `refusee`), le producteur et ses totaux. Le statut parent est **dérivé** à la volée
  (`derive_order_status`) pour éviter toute désynchronisation.
- `SubOrderItem` stocke un **snapshot** du nom, du type d'unité, du prix unitaire, du pourcentage
  de remise et du prix final. Les commandes passées restent exactes même si le produit évolue.
- Le checkout est **atomique** : il s'exécute dans une transaction et verrouille les lignes
  produit avec `SELECT ... FOR UPDATE` sous PostgreSQL (ignoré par SQLite en local/tests), puis
  vérifie le stock et le décrémente. La machine à états des sous-commandes est centralisée dans
  `services/order_state.py` et toute transition interdite renvoie `409`.
- Les montants utilisent `Decimal` (type custom `NumericDecimal` : `NUMERIC` sur PostgreSQL, arrondi
  maîtrisé sur SQLite) pour éviter les erreurs de flottants.

**Conséquences** : modèle normalisé côté client, statuts indépendants côté producteur, et
possibilité d'étendre facilement (paiement, livraison) par sous-commande.

---

## ADR-002 — Anti-gaspi dynamique, saisonnalité et intégration de données externes

**Contexte** : la remise de -40 % doit s'appliquer automatiquement aux produits frais récoltés
depuis plus de 48 h dont le stock dépasse un seuil, sans cron job payant. Le badge « Produit de
saison » dépend d'un fichier CSV « sale » (casse incohérente, espaces superflus, accents,
doublons).

**Options envisagées**

1. Colonne `discount_percent` mise à jour par un cron/Cloud Scheduler : coût et complexité pour un
   MVP, et remise figée même si le stock ou la date changent.
2. Calcul à la volée à chaque lecture et au checkout (approche retenue).
3. Stocker le calendrier des saisons en dur dans le code : difficile à maintenir et non conforme à
   l'intégration externe attendue.

**Décision** : option 2 pour la remise, avec un module de nettoyage pour le CSV.

- `services/pricing.py` calcule `Pricing(unit_price, final_price, discount_percent, is_anti_waste)`
  à partir de `is_fresh`, `harvest_date`, `now`, `stock` et `waste_threshold`. La comparaison est
  stricte (`> 48 h` et `stock > seuil`), les prix sont arrondis au centime (`ROUND_HALF_UP`).
- La même fonction est utilisée pour le catalogue, le panier et le checkout : la remise affichée
  est exactement celle facturée.
- `services/seasonality.py` normalise les noms (NFKD, sans accents, minuscules, ponctuation
  remplacée par des espaces, espaces multiples réduits), accepte les mois en chiffres ou en noms
  français (`juin;juillet`, `6;7`, `Toute l'année`), fusionne les doublons et ignore les lignes
  invalides. L'import est idempotent et disponible en CLI (`python -m app.scripts.import_seasons`).
- La table `seasonal_calendar` est petite : elle est chargée en une requête et mise en cache le
  temps de la requête pour éviter les N+1. Les colonnes filtrées (`producer_id`, `name`,
  `category`, `status`) sont indexées.

**Conséquences** : zéro tâche planifiée, remise toujours juste, import répétable sans doublon.
Évolution possible : mise en cache HTTP du calendrier ou import périodique si le CSV grandit.

---

## ADR-003 — Sécurité, RBAC et adaptation aux hébergements gratuits

**Contexte** : l'application doit être déployée uniquement sur des offres gratuites sans carte
bancaire (Render pour le backend, Vercel/Cloudflare Pages pour le frontend, Neon/Supabase pour
PostgreSQL), tout en assurant une authentification JWT, un hachage robuste et un contrôle d'accès
strict.

**Options envisagées**

1. Sessions serveur + cookies : nécessite un stockage partagé et une gestion CSRF.
2. JWT signés HS256 stockés dans `localStorage` (approche retenue pour le MVP).

**Décision**

- **Authentification** : JWT HS256 (PyJWT) avec expiration configurable (`ACCESS_TOKEN_EXPIRE_MINUTES`),
  `SECRET_KEY` injectée par variable d'environnement (aucun secret dans le dépôt, `.env` ignoré).
  Mots de passe hachés avec **bcrypt** (jamais stockés en clair).
- **Autorisation** : dépendances FastAPI `get_current_user` + `require_role(...)` (RBAC) et
  vérifications d'appartenance (« ownership ») : un producteur ne peut modifier que ses produits
  et ses sous-commandes ; un client n'accède qu'à son panier et à ses commandes (403/404 sans
  fuite d'information).
- **Validation** : schémas Pydantic stricts (quantités, dates, prix, nom d'exploitation requis pour
  un producteur) + validation des formulaires côté React. Requêtes exclusivement via l'ORM
  SQLAlchemy (pas de concaténation SQL).
- **CORS** : origines autorisées lues depuis `CORS_ORIGINS` (localhost en dev, URL Vercel/Cloudflare
  en production uniquement).
- **Contraintes gratuites** :
  - Render endort le service après 15 min d'inactivité → route légère `GET /health` pingée au
    chargement du frontend, bannière d'attente si la réponse dépasse 2,5 s (cold start ~30 s).
  - Le disque de Render est éphémère → aucun upload de fichier n'est stocké localement ; le CSV
    des saisons est versionné dans l'image et importé en base.
  - Base SQLite en local/tests, PostgreSQL (Neon/Supabase, persistant) en production via la seule
    variable `DATABASE_URL` ; le même code SQLAlchemy fonctionne sur les deux (URL `sqlite://` ou
    `postgresql+psycopg://...`).
  - Frontend statique compatible Vercel/Cloudflare Pages avec redirections SPA (`vercel.json`,
    `public/_redirects`).

**Conséquences** : déploiement 100 % gratuit, pas de secret exposé, séparation claire des rôles.
Limite assumée pour le MVP : le JWT en `localStorage` est vulnérable en cas de XSS ; un passage à
un cookie `httpOnly` + `SameSite` est recommandé post-MVP.
