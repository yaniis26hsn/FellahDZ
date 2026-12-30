# UML — PanierLocal (DZ-Fellah Lite)

Diagrammes rédigés en **Mermaid** (rendu natif sur GitHub), un fichier par diagramme pour éviter
les conflits de fusion. Le dossier contient deux ensembles complémentaires :

- **Conception (`v0`, 6 diagrammes, `01`–`06`)** : vision complète du MVP (panier, commandes,
  sous-commandes, anti-gaspi, saisonnalité, déploiement cible).
- **Détail d'implémentation Semaine 1 (9 diagrammes, `07`–`15`)** : fidèles au code réellement
  livré (authentification JWT, catalogue public, CRUD producteur, validation, permissions,
  composants).

## A. Diagrammes de conception (`v0` — 6 diagrammes)

| # | Diagramme | Fichier | Cœur métier couvert |
| --- | --- | --- | --- |
| 1 | Cas d'utilisation | [`01-cas-utilisation.md`](01-cas-utilisation.md) | Acteurs `Client` / `Producteur`, périmètre MVP, règles incluses |
| 2 | Classes | [`02-classes.md`](02-classes.md) | Entités persistées, enums, cardinalités, snapshot des commandes |
| 3 | Séquence | [`03-sequence-validation-commande.md`](03-sequence-validation-commande.md) | Validation du panier → 1 commande parente + N sous-commandes, erreurs |
| 4 | États-transitions | [`04-etats-sous-commande.md`](04-etats-sous-commande.md) | Cycle de vie de `SubOrder`, gardes, transitions interdites |
| 5 | Activité | [`05-activite-anti-gaspi-saisonnalite.md`](05-activite-anti-gaspi-saisonnalite.md) | Anti-gaspi -40 % dynamique, nettoyage CSV, badge de saisonnalité |
| 6 | Déploiement | [`06-deploiement.md`](06-deploiement.md) | Navigateur → Vercel/Cloudflare → Render → Neon/Supabase + CI |

## B. Diagrammes détaillés — implémentation Semaine 1 (9 diagrammes)

| # | Diagramme | Fichier | Contenu détaillé |
| --- | --- | --- | --- |
| 7 | Classes détaillées | [`07-classes-detaillees.md`](07-classes-detaillees.md) | Entités `User`/`Product` et `DecimalType`, index, schémas Pydantic, services, dépendances, hiérarchie d'erreurs |
| 8 | Modèle physique (ER) | [`08-modele-physique-er.md`](08-modele-physique-er.md) | Tables SQL `users`/`products`, colonnes, contraintes `CHECK`, index, FK, portabilité SQLite/PostgreSQL |
| 9 | Séquence authentification | [`09-sequence-authentification.md`](09-sequence-authentification.md) | Inscription (`409`/`422`), connexion (`401`), garde JWT `get_current_user` / `require_role` |
| 10 | Séquence CRUD produits | [`10-sequence-crud-produits.md`](10-sequence-crud-produits.md) | Création, `PATCH` avec fusion et invariants, `DELETE` logique, contrôle d'appartenance (`404`), réactivation |
| 11 | Séquence catalogue public | [`11-sequence-catalogue-public.md`](11-sequence-catalogue-public.md) | Recherche `q` échappée, filtres `category`/`producer_id`, pagination `limit`/`offset`, bannière cold-start `/health` |
| 12 | États d'un produit | [`12-etats-produit.md`](12-etats-produit.md) | Cycle de vie `is_active` : Actif ↔ Désactivé, idempotence du `DELETE`, visibilité catalogue |
| 13 | Activité validation produit | [`13-activite-validation-produit.md`](13-activite-validation-produit.md) | Chaîne formulaire → Pydantic → règles prix/quantités/unité sur l'état fusionné, erreurs `422` |
| 14 | Composants et paquetages | [`14-composants-paquetages.md`](14-composants-paquetages.md) | Frontend React/Vite, backend FastAPI, base de données, seed, Alembic, CI ; règle `Routes → Services → Models` |
| 15 | Matrice des permissions | [`15-matrice-permissions.md`](15-matrice-permissions.md) | Chaîne de garde JWT, matrice endpoint × rôle, routes frontend, règles de visibilité |

## Règles de cohérence

- **Fidélité au code** : les noms d'entités, champs, statuts et codes HTTP doivent correspondre au
  code réel. À chaque changement de modèle, de statut ou de flux, mettre à jour le diagramme dans
  la même PR.
- **Ciblage** : les diagrammes `01`–`06` portent sur le cœur métier cible (checkout,
  sous-commandes, anti-gaspi, nettoyage des données) ; les diagrammes `07`–`15` documentent
  précisément le périmètre livré en Semaine 1 (auth, catalogue public, CRUD producteur) et
  servent de référence d'implémentation.
- **Règles métier de référence** :
  - `unite` = quantité entière ; `poids` = décimal en kg ;
  - checkout atomique : 1 `Order` parente + N `SubOrder` indépendantes ;
  - remise **-40 %** si produit frais ET récolte > 48 h ET stock > seuil, calculée dynamiquement ;
  - machine à états des sous-commandes centralisée ; transition interdite → `409` ;
  - CSV « sale » nettoyé, import idempotent, badge « Produit de saison » + filtre `season=true` ;
  - Semaine 1 : suppression logique des produits (`is_active = false`), produit d'autrui
    indiscernable d'un produit inexistant (`404`), aucun secret dans le dépôt.

## Références

- `project/` — sujet et cahier des charges
- `plan/PLAN_20_JOURS.md` — planning 20 jours (2 sprints × 10 jours)
- `roadmap/week1.md` — détail de la Semaine 1
- `AGENTS.md` — conventions et règles non négociables du dépôt

> Statut : **v0 (conception initiale)** pour les diagrammes `01`–`06` ; **détaillé Semaine 1**
> (fidèle au code livré) pour les diagrammes `07`–`15`. À revoir au Jour 5 puis à vérifier une
> dernière fois avant la livraison pour garantir la fidélité au code.
