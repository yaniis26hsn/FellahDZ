# UML — PanierLocal (DZ-Fellah Lite)

Premier jet (`v0`) des **6 diagrammes UML** du projet, rédigés en **Mermaid** (rendu natif sur
GitHub). Chaque diagramme est dans son propre fichier pour éviter les conflits de fusion ; ils
seront assemblés dans `docs/UML.md` (ou déplacés dans `docs/uml/`) lors de la revue du Jour 5.

| # | Diagramme | Fichier | Cœur métier couvert |
| --- | --- | --- | --- |
| 1 | Cas d'utilisation | [`01-cas-utilisation.md`](01-cas-utilisation.md) | Acteurs `Client` / `Producteur`, périmètre MVP, règles incluses |
| 2 | Classes | [`02-classes.md`](02-classes.md) | Entités persistées, enums, cardinalités, snapshot des commandes |
| 3 | Séquence | [`03-sequence-validation-commande.md`](03-sequence-validation-commande.md) | Validation du panier → 1 commande parente + N sous-commandes, erreurs |
| 4 | États-transitions | [`04-etats-sous-commande.md`](04-etats-sous-commande.md) | Cycle de vie de `SubOrder`, gardes, transitions interdites |
| 5 | Activité | [`05-activite-anti-gaspi-saisonnalite.md`](05-activite-anti-gaspi-saisonnalite.md) | Anti-gaspi -40 % dynamique, nettoyage CSV, badge de saisonnalité |
| 6 | Déploiement | [`06-deploiement.md`](06-deploiement.md) | Navigateur → Vercel/Cloudflare → Render → Neon/Supabase + CI |

## Règles de cohérence

- **Fidélité au code** : les noms d'entités, champs, statuts et codes HTTP doivent correspondre au
  code réel. À chaque changement de modèle, de statut ou de flux, mettre à jour le diagramme dans
  la même PR.
- **Ciblage** : les diagrammes comportementaux portent sur le cœur métier (checkout, sous-commandes,
  anti-gaspi, nettoyage des données) — pas sur le CRUD ou la connexion basique.
- **Règles métier de référence** :
  - `unite` = quantité entière ; `poids` = décimal en kg ;
  - checkout atomique : 1 `Order` parente + N `SubOrder` indépendantes ;
  - remise **-40 %** si produit frais ET récolte > 48 h ET stock > seuil, calculée dynamiquement ;
  - machine à états des sous-commandes centralisée ; transition interdite → `409` ;
  - CSV « sale » nettoyé, import idempotent, badge « Produit de saison » + filtre `season=true`.

## Références

- `project/` — sujet et cahier des charges
- `plan/PLAN_20_JOURS.md` — planning 20 jours (2 sprints × 10 jours)
- `roadmap/week1.md` — détail de la Semaine 1
- `AGENTS.md` — conventions et règles non négociables du dépôt

> Statut : **v0 (conception initiale)**. À revoir au Jour 5 puis à vérifier une dernière fois
> avant la livraison pour garantir la fidélité au code.
