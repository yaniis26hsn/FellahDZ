# Rapport de Sprint 1 (Jours 1–10 — 2 blocs de 5 jours)

> Calendrier resserré : 20 jours au total (2 sprints de 10 jours, chacun en 2 blocs de 5 jours).
> Jalon de conception validé au **Jour 5** (dépôt GitHub, premier jet UML, Kanban).

## Objectifs du sprint

- Valider la conception : dépôt GitHub initialisé, premier jet des 6 diagrammes UML, tableau Kanban
  structuré.
- Mettre en place le socle technique : backend FastAPI + modèles SQLAlchemy, authentification JWT,
  squelette React/Vite/Tailwind, pipeline CI.
- Implémenter le MVP fonctionnel : catalogue producteur, panier unifié multi-producteurs,
  validation du panier avec éclatement en sous-commandes, remise anti-gaspi dynamique.

## Tâches accomplies par membre

| Membre | Tâches accomplies |
| --- | --- |
| _Membre 1_ (Backend/DB) | Modèles ORM (`User`, `Product`, `Cart`, `Order`, `SubOrder`, `SubOrderItem`, `SeasonalCalendar`), services `pricing`, `cart`, `orders`, `order_state`, endpoints FastAPI, machine à états des sous-commandes. |
| _Membre 2_ (Frontend/UX) | Setup Vite + React + Tailwind + Zustand, pages Accueil, Connexion/Inscription, Panier, Mes commandes, Tableau de bord producteur, gestion des états de chargement et d'erreur. |
| _Membre 3_ (DevOps/QA/Docs) | Initialisation Git/GitHub, workflow GitHub Actions (lint + tests + build), jeu de données CSV « sale » des saisons + script d'import/nettoyage, rédaction UML/ADR/README, seed de démonstration. |

## Démonstration de fin de sprint

- Parcours client : ajout de 1,5 kg de tomates (anti-gaspi -40 %) et de 2 pots de miel auprès de
  deux producteurs → 1 commande globale + 2 sous-commandes indépendantes.
- Parcours producteur : accepter puis faire évoluer une sous-commande.
- Tests : `pytest` (unitaires + intégration) et `npm run build` verts.

## Obstacles rencontrés

- Arrondis monétaires et différences SQLite/PostgreSQL pour les colonnes décimales → mise en place
  d'un type `NumericDecimal` et d'arrondis `Decimal` (`ROUND_HALF_UP`).
- Données du CSV des saisons très sales (doublons, casse, espaces, mois en toutes lettres) →
  normalisation NFKD + fusion et script idempotent.
- Gestion du cold start Render perçu comme une lenteur au premier appel → route `/health` et
  bannière d'attente côté frontend.

## Changement de cap et leçons apprises

- **Changement de cap** : le paiement en ligne et la gestion des livraisons, initialement
  envisagés, ont été retirés du périmètre pour concentrer le sprint sur les contraintes métier
  obligatoires (ventilation des commandes, typologie unité/poids, anti-gaspi, saisonnalité).
- **Leçon apprise** : centraliser les règles métier dans des services purs (`pricing`,
  `order_state`, `seasonality`) a rendu les tests unitaires rapides et a évité de dupliquer la
  logique entre le catalogue, le panier et le checkout.
