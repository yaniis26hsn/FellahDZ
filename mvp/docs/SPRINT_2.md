# Rapport de Sprint 2 (Jours 11–20 — 2 blocs de 5 jours)

> Calendrier resserré : 20 jours au total (2 sprints de 10 jours, chacun en 2 blocs de 5 jours).
> Livraison finale et soutenance au **Jour 20**.

## Objectifs du sprint

- Durcir la qualité : tests d'intégration sur endpoints critiques, robustesse des erreurs
  (400/401/403/404/409/422), contrôles d'autorisation RBAC + ownership.
- Déployer l'application sur des offres 100 % gratuites (Neon/Supabase + Render + Vercel ou
  Cloudflare Pages).
- Finaliser la documentation (6 diagrammes UML, ADR, guide de déploiement, README avec comptes de
  démonstration et badges CI) et préparer la soutenance / l'audit de code.

## Tâches accomplies par membre

| Membre | Tâches accomplies |
| --- | --- |
| _Membre 1_ (Backend/DB) | Tests d'intégration (parcours multi-producteurs, rôles/ownership, typologie des quantités, saisonnalité), verrouillage `FOR UPDATE` au checkout, revue des statuts HTTP, script de seed réaliste. |
| _Membre 2_ (Frontend/UX) | Gestion des erreurs API et des formulaires, filtre « De saison » + recherche, édition de quantités (unité/poids), formulaires produits, transitions de statut, responsive et indicateurs de chargement. |
| _Membre 3_ (DevOps/QA/Docs) | Configuration de déploiement (Vercel/Cloudflare/Render), finalisation CI (lint + format + tests + build), UML/ADR/DEPLOYMENT/README, préparation du diaporama et des scénarios d'audit. |

## Bilan des tests

- Tests unitaires : tarification anti-gaspi (seuil 48 h, seuil de stock, arrondis), typologie
  unité/poids, normalisation/import saisonnier, machine à états.
- Tests d'intégration : éclatement 1 commande → 2 sous-commandes, remise facturée, décrément du
  stock, panier vidé, 401/403/404/409/422, filtre de saisonnalité.
- Pipeline CI verte sur `main` (badge README).

## Obstacles rencontrés

- Accès shell limité sur l'hébergement gratuit pour lancer le seed → prévu de lancer le seed
  depuis un poste local connecté à la base Neon (ou shell Render quand disponible).
- Problème de CORS entre les URLs de préversion Vercel et le backend Render → résolu en listant
  explicitement les origines dans `CORS_ORIGINS` et en redéployant.

## Changement de cap et leçons apprises

- **Changement de cap** : le stockage du JWT dans `localStorage` a été conservé pour le MVP, mais
  documenté comme dette technique (cible : cookie `httpOnly` + `SameSite`).
- **Changement de cap** : la génération de migrations Alembic a été reportée après le MVP ; le
  schéma est créé via `Base.metadata.create_all` au démarrage et le seed garantit un état
  reproductible. L'ajout d'Alembic est planifié comme première tâche post-soutenance.
- **Leçon apprise** : tester les règles métier au niveau service puis au niveau API a détecté tôt
  les écarts entre le prix affiché dans le panier et le prix facturé au checkout ; une seule
  fonction `compute_pricing` partagée garantit désormais la cohérence.
