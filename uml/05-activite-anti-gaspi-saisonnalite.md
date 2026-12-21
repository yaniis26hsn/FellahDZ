# 05 — Diagramme d'activité : anti-gaspi dynamique, import CSV et saisonnalité

Trois flux d'activité du cœur métier : le **calcul dynamique anti-gaspi** (sans cron), l'**import /
nettoyage du CSV des saisons**, et la **vérification de saisonnalité** à l'affichage.

## A. Calcul dynamique de la remise anti-gaspi (-40 %)

Effectué à chaque lecture (catalogue, panier) et au checkout, avec un `now` injecté (déterministe
pour les tests).

```mermaid
flowchart TD
    A(["Produit lu ou checkout"]) --> B{"Produit frais ?"}
    B -- Non --> N["Prix normal<br/>discount_percent = 0"]
    B -- Oui --> C{"harvest_date renseignée ?"}
    C -- Non --> N
    C -- Oui --> D{"Récolte dater de plus de 48 h ?"}
    D -- Non --> N
    D -- Oui --> E{"Stock supérieur au seuil ?"}
    E -- Non --> N
    E -- Oui --> R["Remise anti-gaspi -40 %<br/>final_unit_price = arrondi(price x 0,60, 2)"]
    N --> Z(["Prix final retourné"])
    R --> Z
```

**Règle exacte :** la remise s'applique si **toutes** les conditions sont vraies :
`is_fresh = true` ET `harvest_date` renseignée ET `now - harvest_date > 48 h` (strict) ET
`stock > waste_threshold` (strict). Le résultat n'est jamais stocké sur `Product`.

## B. Import et nettoyage du CSV « sale » des saisons (idempotent)

```mermaid
flowchart TD
    S(["Lire une ligne du CSV"]) --> T["Nettoyer : trim, minuscules,<br/>suppression des accents, ponctuation remplacée,<br/>espaces multiples réduits"]
    T --> U{"Mois valides ?"}
    U -- Non --> V["Ignorer la ligne<br/>et l'ajouter au rapport"]
    U -- Oui --> W{"Doublon de normalized_name ?"}
    W -- Oui --> M["Fusionner les mois"]
    W -- Non --> I["Préparer l'entrée"]
    M --> X[("UPSERT seasonal_calendar")]
    I --> X
    X --> Y(["Rapport d'import : lues / importées / ignorées"])
    V --> Y
```

**Règles de nettoyage :**

- normalisation du nom : minuscules, suppression des accents (NFKD), ponctuation remplacée par des
  espaces, espaces multiples réduits ;
- mois acceptés en chiffres ou en noms français (`6`, `6;7`, `juin;juillet`, `Toute l'année`),
  convertis en liste de mois 1–12 ;
- fusion des doublons sur `normalized_name` ;
- lignes invalides ignorées avec motif dans le rapport ;
- script ré-exécutable sans créer de doublons.

## C. Vérification de saisonnalité à l'affichage

```mermaid
flowchart TD
    P(["Produit du catalogue"]) --> Q["Normaliser le nom du produit"]
    Q --> R{"Entrée trouvée dans SeasonalCalendar ?"}
    R -- Non --> S["is_in_season = false"]
    R -- Oui --> T{"Mois courant présent dans months ?"}
    T -- Oui --> V["is_in_season = true<br/>badge « Produit de saison »"]
    T -- Non --> S
    V --> W(["Affiché ; conservé par le filtre season=true"])
    S --> W
```
