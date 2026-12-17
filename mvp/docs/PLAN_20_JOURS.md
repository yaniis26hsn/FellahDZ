# Plan resserré sur 20 jours — PanierLocal (DZ-Fellah Lite)

> Calendrier initial : 4 semaines à temps partiel (2 sprints de 2 semaines).
> Calendrier adapté : **20 jours ouvrés**, soit **2 sprints de 10 jours**, chacun découpé en
> **2 blocs de 5 jours**. Les livrables et les critères d'évaluation restent identiques.

| Sprint | Jours | Blocs | Jalon |
| --- | --- | --- | --- |
| Sprint 1 | Jours 1–10 | Jours 1–5 · Jours 6–10 | Conception validée au **Jour 5** · Rapport `SPRINT_1.md` au **Jour 10** |
| Sprint 2 | Jours 11–20 | Jours 11–15 · Jours 16–20 | Application en ligne au **Jour 15** · Soutenance au **Jour 20** |

## Sprint 1 — Jours 1 à 10

### Bloc A — Jours 1 à 5 (socle + conception)

| Jour | Objectif | Responsable principal |
| --- | --- | --- |
| J1 | Dépôt GitHub public, 3 membres ajoutés, protection de `main`, Kanban public (`À faire / En cours / En revue / Terminé`) avec tickets assignés, squelette CI, `.env.example` | DevOps |
| J2 | Rédaction du 1er jet des 6 diagrammes UML (Mermaid) dans `docs/UML.md` + modèles ORM | Backend + DevOps |
| J3 | Auth JWT + bcrypt (inscription, connexion, rôles client/producteur, `/me`), pages Login/Register React | Backend + Frontend |
| J4 | Catalogue producteur (CRUD, désactivation), page d'accueil avec recherche/catégories/badges | Backend + Frontend |
| J5 | **Jalon de conception** : PR de revue (UML + socle), premier merge sur `main`, comptes de démo et seed initial | Tous |

### Bloc B — Jours 6 à 10 (cœur métier + tests)

| Jour | Objectif | Responsable principal |
| --- | --- | --- |
| J6 | Panier unifié multi-producteurs + validation typologie `unite` (entier) / `poids` (décimal kg) | Backend + Frontend |
| J7 | Checkout transactionnel : 1 commande parente + N sous-commandes + snapshot des prix et remises | Backend |
| J8 | Machine à états des sous-commandes + tableau de bord producteur ; calcul anti-gaspi dynamique -40 % | Backend + Frontend |
| J9 | Import/nettoyage CSV saisons + badge « Produit de saison » + filtre accueil ; seed réaliste | Backend + DevOps |
| J10 | Tests : ≥ 5 unitaires + ≥ 2 intégration, CI verte, démo interne, rédaction de `docs/SPRINT_1.md` | Tous |

## Sprint 2 — Jours 11 à 20

### Bloc C — Jours 11 à 15 (durcissement + première mise en ligne)

| Jour | Objectif | Responsable principal |
| --- | --- | --- |
| J11 | Revue sécurité : 401/403/404/409/422, RBAC + ownership, CORS, validation Pydantic | Backend |
| J12 | Performance : index, prévention N+1, verrouillage concurrence ; UX : spinners, erreurs, responsive | Backend + Frontend |
| J13 | **Alembic** : migrations complètes pour recréer le schéma depuis zéro (écart à combler) | Backend |
| J14 | Déploiement : Neon/Supabase + Render + Vercel/Cloudflare Pages, variables d'environnement et seed de production | DevOps |
| J15 | **Jalon en ligne** : vérifications `/health`, CORS, comptes de démo, parcours complet sur l'URL publique | Tous |

### Bloc D — Jours 16 à 20 (docs, répétition, soutenance)

| Jour | Objectif | Responsable principal |
| --- | --- | --- |
| J16 | Finalisation README (liens live, badges CI, comptes démo, lien Kanban, noms des membres), ADR vérifié | Docs |
| J17 | Vérification UML vs code réel, DEPLOYMENT.md, captures d'écran, support 8–12 slides | Docs + Tous |
| J18 | Répétition de la démo en ligne + **audit blanc individuel** : navigation commentée, modification live, diagnostic d'un bug simulé | Tous |
| J19 | Corrections finales, CI verte sur `main`, fusion des dernières PR, rédaction de `docs/SPRINT_2.md` | Tous |
| J20 | Répétition générale, gel du dépôt, **soutenance et démonstration** | Tous |

## Répartition indicative des 3 membres

| Membre | Périmètre | Livrables attitrés |
| --- | --- | --- |
| **Membre 1 — Backend/DB** | Modèles, services (`pricing`, `cart`, `orders`, `order_state`, `seasonality`), sécurité, tests, Alembic | API `/docs`, migrations, seed |
| **Membre 2 — Frontend/UX** | Pages React, Zustand, formulaires, états de chargement/erreur, responsive, cold start | Application déployée, captures |
| **Membre 3 — DevOps/Docs** | CI GitHub Actions, déploiement Render/Vercel/Neon, CSV des saisons, UML, ADR, README, rapports | Pipeline verte, docs et slides |

Chaque membre reste capable de naviguer dans tout le code pour l'audit individuel.

## Risques et parades liées au resserrement

| Risque | Parade |
| --- | --- |
| Déploiement découvert trop tard | Déployer dès le Jour 14 (bloc C) et non à la fin ; garder les Jours 16–19 pour les aléas |
| Migrations Alembic oubliées | Les traiter au Jour 13 comme une tâche bloquante (exigence explicite du livrable 3.2) |
| Historique Git non conforme (trop tard pour rattraper) | Branches `feat/` et PR relues dès le Jour 1, commits réguliers et équilibrés |
| Audit individuel échoué faute de compréhension du code | 15 min par jour de lecture croisée ; répétition blanche au Jour 18 |
| CI rouge la veille de la soutenance | Ne jamais merger sans CI verte ; geler les fonctionnalités au Jour 17 |
