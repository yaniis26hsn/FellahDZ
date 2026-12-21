# 01 — Diagramme de cas d'utilisation

**Projet :** PanierLocal (DZ-Fellah Lite) — circuit court & commandes groupées multi-producteurs.

## Acteurs

| Acteur | Rôle dans le MVP |
| --- | --- |
| **Client** | S'authentifie, consulte/filtre le catalogue, gère son panier multi-producteurs, valide sa commande et consulte ses commandes ventilées. |
| **Producteur** | S'authentifie, gère son propre catalogue (créer / modifier / désactiver), consulte et fait évoluer ses sous-commandes. |
| **Script d'import (Admin technique)** | Importe et nettoie le CSV « sale » du calendrier des saisons en Algérie. |

**Préconditions :** toutes les actions protégées nécessitent un JWT valide ; l'accès aux ressources
est limité par le rôle (RBAC) et par l'appartenance (ownership).
**Hors périmètre MVP :** paiement en ligne, livraison, chat/notifications.

## Diagramme

```mermaid
flowchart LR
    Client(["👤 Client"])
    Producteur(["🌱 Producteur"])
    Admin(["⚙️ Script d'import / Admin"])

    subgraph PANIERLOCAL["PanierLocal — périmètre du MVP"]
        UC1["S'inscrire / se connecter"]
        UC2["Consulter le catalogue"]
        UC3["Rechercher et filtrer<br/>mot-clé, catégorie, producteur"]
        UC4["Filtrer « Produit de saison »"]
        UC5["Gérer son panier multi-producteurs"]
        UC6["Valider la commande"]
        UC7["Consulter ses commandes ventilées"]
        UC8["Gérer son catalogue<br/>créer, modifier, désactiver"]
        UC9["Suivre ses sous-commandes<br/>accepter, préparer, prête, livrer, refuser"]
        UC10["Importer et nettoyer le CSV des saisons"]
        UC11["Calculer la remise anti-gaspi -40 %"]
        UC12["Ventiler en 1 commande + N sous-commandes"]
        UC13["Vérifier la saisonnalité d'un produit"]
        UC14["Normaliser et fusionner les lignes CSV"]
        UC15["Valider la typologie unité / poids"]
    end

    Client --> UC1
    Client --> UC2
    Client --> UC3
    Client --> UC4
    Client --> UC5
    Client --> UC6
    Client --> UC7

    Producteur --> UC1
    Producteur --> UC2
    Producteur --> UC8
    Producteur --> UC9

    Admin --> UC10

    UC2 -.->|«include»| UC13
    UC4 -.->|«include»| UC13
    UC5 -.->|«include»| UC15
    UC6 -.->|«include»| UC15
    UC6 -.->|«include»| UC11
    UC6 -.->|«include»| UC12
    UC10 -.->|«include»| UC14
```

## Notes de lecture

- **UC6 « Valider la commande »** inclut systématiquement :
  - la validation de typologie (`unite` = entier, `poids` = décimal kg) ;
  - le calcul dynamique de la remise anti-gaspi (-40 %) ;
  - la ventilation en **1 commande globale + N sous-commandes** (une par producteur).
- **UC9** est limité aux sous-commandes du producteur connecté ; la machine à états interdit les
  transitions non prévues (`409`).
- **UC13** s'appuie sur le calendrier importé par **UC10** pour afficher le badge
  « Produit de saison » et alimenter le filtre de la page d'accueil.
- Les opérations CRUD ou de connexion basiques ne sont pas modélisées dans les diagrammes
  comportementaux (ciblage UML du sujet).
