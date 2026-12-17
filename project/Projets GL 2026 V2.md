**PROJETS GL 2025/2026**

Table des matières  
[1\. Liste des projets	2](#1.-liste-des-projets)

[Projet 1 : DZ-Cowork — Réservation de Salles de Travail & Espaces d’Étude	2](#projet-1-:-dz-cowork-—-réservation-de-salles-de-travail-&-espaces-d’étude)

[Projet 2 : DZ-MedQueue — File d’Attente Intelligente pour Cabinets Médicaux	2](#projet-2-:-dz-medqueue-—-file-d’attente-intelligente-pour-cabinets-médicaux)

[Projet 3 : ColocDZ — Gestionnaire de Dépenses Partagées & Simplification de Dettes	3](#projet-3-:-colocdz-—-gestionnaire-de-dépenses-partagées-&-simplification-de-dettes)

[Projet 4 : DZ-StageTrack — Portail de Stages & Matching de Compétences	3](#projet-4-:-dz-stagetrack-—-portail-de-stages-&-matching-de-compétences)

[Projet 5 : CoVoitCampus — Covoiturage Universitaire Inter-Communes	4](#projet-5-:-covoitcampus-—-covoiturage-universitaire-inter-communes)

[Projet 6 : LinkPulse — Raccourcisseur d’URL & Analytics de Campagnes	5](#projet-6-:-linkpulse-—-raccourcisseur-d’url-&-analytics-de-campagnes)

[Projet 7 : EventCheck — Billetterie & Contrôle d’Accès QR Code pour Clubs Étudiants	5](#projet-7-:-eventcheck-—-billetterie-&-contrôle-d’accès-qr-code-pour-clubs-étudiants)

[Projet 8 : QuizArena — Plateforme d’Évaluations Chronométrées & Classements	6](#projet-8-:-quizarena-—-plateforme-d’évaluations-chronométrées-&-classements)

[Projet 9 : PanierLocal (DZ-Fellah Lite) — Circuit Court & Commandes Groupées	7](#projet-9-:-panierlocal-\(dz-fellah-lite\)-—-circuit-court-&-commandes-groupées)

[2\. Spécifications Non Fonctionnelles (Communes à tous les projets)	7](#2.-spécifications-non-fonctionnelles-\(communes-à-tous-les-projets\))

[2.1 Architecture et Qualité du Code	7](#2.1-architecture-et-qualité-du-code)

[2.2 Tests et Fiabilité	8](#2.2-tests-et-fiabilité)

[2.3 Sécurité (Exigences Explicites)	9](#2.3-sécurité-\(exigences-explicites\))

[2.4 Performance et Disponibilité	9](#2.4-performance-et-disponibilité)

[2.5 DevOps, Outils Gratuits et Déploiement en Ligne	10](#2.5-devops,-outils-gratuits-et-déploiement-en-ligne)

[3\. Livrables	11](#3.-livrables)

[3.1 Code Source et Environnement	11](#3.1-code-source-et-environnement)

[3.2 Scripts de Base de Données	11](#3.2-scripts-de-base-de-données)

[3.3 Documentation Technique et Modélisation UML	12](#3.3-documentation-technique-et-modélisation-uml)

[3.4 Documentation de Gestion de Projet (Agile)	13](#3.4-documentation-de-gestion-de-projet-\(agile\))

[3.5 Démonstration Finale et Soutenance	13](#3.5-démonstration-finale-et-soutenance)

[4\. Critères d'Évaluation	13](#4.-critères-d'évaluation)

[4.1 Axe 1 : Ingénierie et Qualité Technique (40 points)	14](#4.1-axe-1-:-ingénierie-et-qualité-technique-\(40-points\))

[4.2 Axe 2 : Réalisation Fonctionnelle, UX et Déploiement (35 points)	14](#4.2-axe-2-:-réalisation-fonctionnelle,-ux-et-déploiement-\(35-points\))

[4.3 Axe 3 : Gestion de Projet, UML et Professionnalisme (25 points)	15](#4.3-axe-3-:-gestion-de-projet,-uml-et-professionnalisme-\(25-points\))

[4.4 Résumé de la Notation	15](#4.4-résumé-de-la-notation)

# **1\. Liste des projets**  {#1.-liste-des-projets}

## Projet 1 : DZ-Cowork — Réservation de Salles de Travail & Espaces d’Étude {#projet-1-:-dz-cowork-—-réservation-de-salles-de-travail-&-espaces-d’étude}

* **Pitch** : Plateforme permettant à des étudiants ou freelances de réserver des créneaux horaires dans des salles de coworking ou boxes de révision universitaires.

* **Compétences GL ciblées** : Gestion des conflits temporels (chevauchements), concurrence d’accès, transactions SQL.

* **MVP (3 étudiants)** : Auth (Étudiant / Gestionnaire) ; CRUD des salles (capacité, équipements) ; Recherche de disponibilité par date/heure ; Réservation et annulation de créneau.

* **Contraintes Métier Obligatoires** :

  1. *Anti-chevauchement atomique* : deux utilisateurs ne peuvent jamais réserver la même salle sur des créneaux qui se croisent (vérification transactionnelle côté BDD).

  2. *Tarification dynamique & Quota* : tarif réduit de \-30 % aux heures creuses (08h–11h) ou avec email universitaire, et limite de 2 réservations actives par utilisateur.

* **Intégration Externe Gratuite** : Import d’un fichier jours\_feries\_dz.json (ou API gratuite Nager.Date / calendrier local) qui bloque automatiquement les salles fermées ou applique un tarif week-end/férié.

* **Ciblage UML :** Séquence (réservation et vérification de conflit) \| États-Transitions (cycle d'une Réservation) \| Activité (algorithme anti-chevauchement \+ tarif dynamique).


---

## Projet 2 : DZ-MedQueue — File d’Attente Intelligente pour Cabinets Médicaux {#projet-2-:-dz-medqueue-—-file-d’attente-intelligente-pour-cabinets-médicaux}

* **Pitch** : Application de gestion de file d’attente en temps réel pour un cabinet médical (le patient prend un ticket à distance et suit son heure estimée de passage sans attendre 3h sur place).

* **Compétences GL ciblées** : Machine à états stricte, calcul dynamique en cascade, gestion des priorités.

* **MVP** : Auth (Secrétaire/Médecin \+ Patient) ; Création de journée de consultation ; Prise de ticket en ligne ; Tableau de bord temps réel d’appel du patient suivant.

* **Contraintes Métier Obligatoires** :

  1. *Estimation dynamique en cascade* : chaque motif a une durée standard (Contrôle \= 10 min, Consultation \= 20 min, Urgence \= prioritaire en tête de file). Si un patient est marqué « Absent » ou prend du retard, l’heure estimée de tous les suivants est recalculée.

  2. *Machine à états stricte* : EN\_ATTENTE \--\> APPELE \--\> EN\_CONSULTATION \--\> TERMINE (ou ABSENT), interdisant les transitions illégales.

* **Intégration Externe Gratuite** : Génération de ticket avec QR Code (côté client/serveur sans service payant) \+ import initial d’un CSV normalisé de spécialités médicales et durées moyennes.

* **Ciblage UML** : Séquence (prise de ticket ou insertion urgence \+ recalcul) \| États-Transitions (cycle d'un Ticket) \| Activité (recalcul en cascade des heures estimées).


---

## Projet 3 : ColocDZ — Gestionnaire de Dépenses Partagées & Simplification de Dettes {#projet-3-:-colocdz-—-gestionnaire-de-dépenses-partagées-&-simplification-de-dettes}

* **Pitch** : Outil (façon Tricount/Splitwise) pour colocataires ou groupes d’étudiants en voyage afin de noter les dépenses communes et calculer qui doit combien à qui en un minimum de virements.

* **Compétences GL ciblées** : Algorithmique pure (optimisation de graphe de dettes), précision décimale financière (Decimal vs float), tests unitaires rigoureux.

* **MVP** : Auth ; Création de groupes de dépenses ; Ajout de membres ; Saisie de dépenses partagées (parts égales ou personnalisées) ; Tableau d’équilibre et plan de remboursement.

* **Contraintes Métier Obligatoires** :

  1. *Algorithme de simplification des dettes* : réduire le nombre total de transactions de remboursement (ex. : si A doit 500 DA à B et B doit 500 DA à C, le système propose directement A \--\> C : 500 DA).

  2. *Arithmétique exacte* : gestion des centimes/dinars sans perte d’arrondi (la somme des parts doit toujours égaler exactement le montant payé).

* **Intégration Externe Gratuite** : Appel à l’API gratuite **Frankfurter API** (*api.frankfurter.dev/v2* , sans clé ni carte) pour convertir une dépense saisie en EUR/USD vers le DZD au taux du jour, avec mise en cache en base pour éviter les appels répétés.

* **Ciblage UML** : Séquence (ajout dépense en devise \+ cache/API taux de change) \| États-Transitions (cycle d'un Règlement) \| Activité (algorithme de simplification des dettes).


---

## Projet 4 : DZ-StageTrack — Portail de Stages & Matching de Compétences {#projet-4-:-dz-stagetrack-—-portail-de-stages-&-matching-de-compétences}

* **Pitch** : Plateforme mettant en relation étudiants et entreprises algériennes pour des stages/PFE avec suivi structuré des candidatures et score de compatibilité.

* **Compétences GL ciblées** : RBAC strict multi-rôles, normalisation des données, algorithme de scoring/matching.

* **MVP** : Profils (Étudiant / Entreprise) ; CV structuré en ligne ; Publication d’offres de stage ; Candidature en 1 clic et tableau de suivi.

* **Contraintes Métier Obligatoires** :

  1. *Cycle de candidature & Ciblage* : statuts stricts (Reçue \--\> En étude \--\> Entretien \--\> Acceptée/Refusée) \+ possibilité pour l’entreprise de restreindre une offre à une liste d’écoles/universités partenaires.

  2. *Score de matching* : calcul d’un pourcentage de correspondance entre les compétences (tags normalisés) de l’étudiant et celles exigées par l’offre.

* **Intégration Externe Gratuite** :

  * Import d’un fichier CSV/JSON normalisé des **spécialités universitaires** (listes déroulantes propres).

  * Enrichissement automatique du profil étudiant via l’**API publique GitHub** (api.github.com/users/{username}, gratuite) pour afficher ses dépôts publics et langages principaux.

* **Ciblage UML** : Séquence (mise à jour profil \+ appel API GitHub avec cache) \| États-Transitions (cycle d'une Candidature) \| Activité (filtrage par établissement \+ calcul du score de matching).


---

## Projet 5 : CoVoitCampus — Covoiturage Universitaire Inter-Communes {#projet-5-:-covoitcampus-—-covoiturage-universitaire-inter-communes}

* **Pitch** : Application permettant aux étudiants d’un même pôle universitaire (ex. : USTHB, Amizour, Blida) de partager leurs trajets quotidiens domicile–campus.

* **Compétences GL ciblées** : Gestion de la concurrence sur les places, requêtes de filtrage, consommation d’API de cartographie gratuite.

* **MVP** : Auth (profil Conducteur/Passager) ; Publication d’un trajet (départ, campus d’arrivée, heure, places, prix) ; Recherche ; Demande et validation de réservation.

* **Contraintes Métier Obligatoires** :

  1. *Gestion atomique des places & Commission* : décrémentation sécurisée du nombre de places (impossible de réserver la dernière place en double) \+ option « Place Avant Confort » (+25 % sur le prix de base).

  2. *Règle de régulation horaire* : impossibilité pour un conducteur de publier deux trajets qui se chevauchent à moins de 2 heures d’intervalle.

* **Intégration Externe Gratuite** : Cartographie **Leaflet \+ OpenStreetMap** et API de routage gratuite **OSRM** (router.project-osrm.org, sans clé) pour calculer la distance réelle du trajet et suggérer un tarif conseillé basé sur un fichier prix\_carburant.json.

* **Ciblage UML** : Séquence (publication trajet \+ appel OSRM \+ prix conseillé) \| États-Transitions (cycle d'une Réservation) \| Activité (validation atomique des places et gestion de l'option Confort).


---

## Projet 6 : LinkPulse — Raccourcisseur d’URL & Analytics de Campagnes {#projet-6-:-linkpulse-—-raccourcisseur-d’url-&-analytics-de-campagnes}

* **Pitch** : Service complet (façon Bitly) permettant à des créateurs ou associations de générer des liens courts personnalisés avec règles d’expiration et tableau de bord analytique.

* **Compétences GL ciblées** : Encodage Base62, indexation haute performance en base de données, requêtes d’agrégation SQL (GROUP BY temporel), gestion des redirections HTTP.

* **MVP** : Auth ; Création d’URL courte (aléatoire ou alias personnalisé) ; Redirection rapide GET /{code} (HTTP 302\) ; Tableau de bord des clics par lien.

* **Contraintes Métier Obligatoires** :

  1. *Politiques d’expiration* : un lien peut être configuré avec une **date d’expiration** et/ou un **quota maximal de clics** (ex. : valable 100 clics). Au-delà, la redirection renvoie une page propre HTTP 410 (Gone).

  2. *Protection & Anti-collision* : génération de codes uniques Base62 \+ validation stricte anti-URL malveillantes / boucles de redirection.

* **Intégration Externe Gratuite** : Enrichissement des logs de clics par parsing du User-Agent (navigateur/OS) et API gratuite de géolocalisation IP (ipwho.is ou base locale avec fallback/timeout court pour ne pas ralentir la redirection) \+ génération de QR Code.

* **Ciblage UML** : Séquence (redirection GET /{code} \+ tâche asynchrone analytics) \| États-Transitions (cycle d'un Lien Court) \| Activité (contrôles de validité/sécurité lors de la création et du clic).


---

## Projet 7 : EventCheck — Billetterie & Contrôle d’Accès QR Code pour Clubs Étudiants {#projet-7-:-eventcheck-—-billetterie-&-contrôle-d’accès-qr-code-pour-clubs-étudiants}

* **Pitch** : Plateforme pour les clubs scientifiques et associations afin de gérer les inscriptions à leurs conférences/hackathons avec billets QR Code signés et application de scan à l’entrée.

* **Compétences GL ciblées** : Cryptographie appliquée (signatures HMAC/JWT), gestion de stock critique sans surbooking, interface mobile-first de validation.

* **MVP** : Auth (Organisateur / Participant) ; Création d’événement avec catégories de billets (Standard, Étudiant, Staff) ; Réservation de billet ; Page « Scanner » côté organisateur.

* **Contraintes Métier Obligatoires** :

  1. *Zéro surbooking & Unicité* : transaction atomique lors de la réservation (un utilisateur ne peut réserver qu’1 billet par événement, et le quota par catégorie ne peut jamais être dépassé).

  2. *Validation anti-fraude* : le QR code contient un token signé cryptographiquement. Au 1er scan, le billet passe de VALIDE à UTILISE (avec horodatage). Tout 2e scan affiche une alerte rouge « Déjà scanné à HH:MM ».

* **Intégration Externe Gratuite** : API météo **Open-Meteo** (api.open-meteo.com, 100 % gratuite, **sans clé API**) pour afficher automatiquement les prévisions météo sur la fiche de l’événement si celui-ci a lieu en extérieur dans les 7 prochains jours.

* **Ciblage UML** : Séquence (scan QR Code à l'entrée \+ vérification HMAC \+ mise à jour atomique) \| États-Transitions (cycle d'un Billet) \| Activité (réservation anti-surbooking \+ signature du QR Code).


---

## Projet 8 : QuizArena — Plateforme d’Évaluations Chronométrées & Classements {#projet-8-:-quizarena-—-plateforme-d’évaluations-chronométrées-&-classements}

* **Pitch** : Application permettant aux enseignants ou tuteurs de créer des quiz chronométrés (pour révisions ou tests techniques) avec correction automatique sécurisée côté serveur.

* **Compétences GL ciblées** : Sécurité anti-triche côté serveur, parsing/validation robuste de fichiers importés, calculs statistiques.

* **MVP** : Auth (Enseignant / Étudiant) ; Création de quiz et questions (QCM) ; Passage du quiz avec chronomètre ; Correction et classement (Leaderboard).

* **Contraintes Métier Obligatoires** :

  1. *Chronométrage et correction côté serveur* : les bonnes réponses ne sont jamais envoyées dans l’API au début du quiz. Le backend enregistre started\_at et rejette (ou pénalise) toute soumission dépassant started\_at \+ duree\_max \+ marge\_reseau.

  2. *Score pondéré* : barème configurable (ex. : \+2 pts bonne réponse, \-0.5 pt mauvaise réponse) \+ tirage aléatoire d’un sous-ensemble de questions par niveau de difficulté.

* **Intégration Externe Gratuite** : Import en masse de questions depuis un **fichier CSV/JSON « sale »** (avec génération d’un rapport d’importation listant les lignes rejetées et pourquoi) \+ option d’import de questions tech depuis l’API gratuite **Open Trivia DB** (opentdb.com).

* **Ciblage UML** : Séquence (démarrage tentative sans corrigé \+ soumission et contrôle chrono serveur) \| États-Transitions (cycle d'une Tentative) \| Activité (nettoyage et validation ligne par ligne du CSV d'import).


---

## Projet 9 : PanierLocal (DZ-Fellah Lite) — Circuit Court & Commandes Groupées {#projet-9-:-panierlocal-(dz-fellah-lite)-—-circuit-court-&-commandes-groupées}

* **Pitch** : Marketplace simplifiée reliant petits producteurs locaux et consommateurs en circuit court, centrée sur la commande multi-producteurs et la lutte contre le gaspillage.

* **Compétences GL ciblées** : Modélisation commande parente / sous-commandes, typage hétérogène (unité vs poids), nettoyage de données externes.

* **MVP** : Auth (Producteur / Client) ; Catalogue de produits par producteur ; Panier unifié multi-producteurs ; Tableau des commandes ventilées par producteur.

* **Contraintes Métier Obligatoires** :

  1. *Typologie & Ventilation* : gestion des produits « à l’unité » (quantité entière) et « au poids » (quantité décimale en kg, ex. 1.5 kg). Lors de la validation d’un panier contenant 2 producteurs, le système génère 1 commande globale client et 2 sous-commandes indépendantes (une par producteur).

  2. *Règle Anti-Gaspi automatique* : tout produit frais dont la date de récolte dépasse 48h et le stock est supérieur au seuil défini bénéficie automatiquement d’une remise de **\-40 %** affichée dynamiquement (sans nécessiter de cron job payant).

* **Intégration Externe Gratuite** : Script d’importation et de nettoyage d’un **fichier CSV « sale »** du calendrier des saisons des fruits et légumes en Algérie (casse incohérente, espaces superflus) permettant d’afficher le badge **« Produit de saison »** et de filtrer la page d’accueil.

* **Ciblage UML** : Séquence (validation panier \+ création commande parente et sous-commandes) \| États-Transitions (cycle d'une Sous-Commande) \| Activité (calcul dynamique Anti-Gaspi \+ vérification de saisonnalité).

# **2\. Spécifications Non Fonctionnelles (Communes à tous les projets)** {#2.-spécifications-non-fonctionnelles-(communes-à-tous-les-projets)}

Le projet est réalisé par **équipes de 3 étudiants**, sur une durée de **4 semaines à temps partiel** (organisée en **2 Sprints de 2 semaines**). Les exigences ci-dessous définissent les standards d’ingénierie opérationnelle attendus pour chaque projet, avec une contrainte stricte d’utilisation d’**outils et d’hébergements 100 % gratuits (sans carte bancaire)**.

## 2.1 Architecture et Qualité du Code {#2.1-architecture-et-qualité-du-code}

**2.1.1 Architecture Technique**

L’architecture doit être découplée, lisible et maintenable :

* **Backend** :

  * **Framework** : Python (**FastAPI** ou **Django REST Framework**).

  * **Base de données** : **PostgreSQL** hébergée gratuitement sur **Neon** ou **Supabase**. *(Note : si une équipe opte pour une architecture BaaS avec Firebase, elle devra se limiter à Firebase Auth / Firestore / Hosting gratuits, car les Cloud Functions exigent une carte bancaire).*

  * **API** : Exposition d’une API RESTful claire et documentée automatiquement (/docs), respectant les verbes HTTP (GET, POST, PUT/PATCH, DELETE) et les codes de statut standards (200, 201, 400, 401, 403, 404, 409, 422).

  * **Principe de conception** : Séparation claire des préoccupations en couches (Routes/Controllers \--\> Services / Logique Métier \--\> Models/Repositories). Aucune logique métier complexe ne doit résider directement dans les routes ou les vues.

* **Frontend** :

  * **Framework** : **React** (initialisé avec **Vite**).

  * **Gestion de l’état** : Context API de React ou Zustand (simple et adapté à la taille du projet).

  * **UI Framework** : **Tailwind CSS** ou **Material-UI**.

  * *(Optionnel / Bonus)* Support multilingue (Français/Arabe avec gestion RTL).

**2.1.2 Qualité et Maintenabilité du Code**

* **Conventions de codage (Linting et Formatage)** :

  * **Backend** : Utilisation obligatoire de black pour le formatage et de ruff (ou flake8) pour le linting.

  * **Frontend** : Utilisation obligatoire de ESLint et Prettier.

  * Les fichiers de configuration de ces outils doivent être présents dans le dépôt GitHub.

* **Gestion des dépendances** :

  * Backend : fichier requirements.txt (ou pyproject.toml) propre et à jour.

  * Frontend : fichier package.json propre, sans dépendances inutilisées.

* **Gestion de la configuration** :

  * Aucune information sensible (clé API, secret JWT, URL de base de données) ne doit apparaître en dur dans le code source.

  * Utilisation obligatoire de variables d’environnement (.env ignoré par Git) et fourniture d’un fichier modèle .env.example à jour.

## 2.2 Tests et Fiabilité {#2.2-tests-et-fiabilité}

**2.2.1 Tests Unitaires (TU)**

* **Couverture minimale** : Au moins **5 tests unitaires** pertinents par projet, ciblant exclusivement la **logique métier pure** (calculs tarifaires, algorithmes, transitions d’états, validation de règles spécifiques).

* **Framework** : pytest pour le backend Python.

* Les tests doivent être indépendants, déterministes et exécutables sans base de données de production.

**2.2.2 Tests d'Intégration**

* Au moins **2 tests d'intégration** backend (pytest avec TestClient / APITestCase) testant des endpoints critiques de bout en bout (de la requête HTTP jusqu’à l’interaction avec une base de données de test et la vérification de la réponse JSON/statut HTTP).

**2.2.3 Robustesse et Tests End-to-End (E2E)**

* **Robustesse** : L’application doit gérer proprement les erreurs (formulaires invalides, erreurs 400/401/403/404/409 de l’API, indisponibilité ou lenteur d’une API externe) sans jamais planter ni afficher d’écran blanc.

* *(Optionnel / Bonus)* Automatisation d’un ou deux scénarios critiques E2E avec **Playwright** ou **Cypress**.

## 2.3 Sécurité (Exigences Explicites) {#2.3-sécurité-(exigences-explicites)}

**2.3.1 Authentification et Autorisation**

* **Authentification** : Basée sur des tokens **JWT** (JSON Web Tokens) avec durée d’expiration définie.

* **Stockage des mots de passe** : Hachage systématique avec un algorithme robuste (bcrypt ou argon2). Le stockage en clair est un motif d’ajournement immédiat.

* **Autorisation (RBAC & Ownership)** : Protection stricte des routes côté serveur. Un utilisateur non authentifié ne peut pas accéder aux routes protégées, et un utilisateur A ne doit jamais pouvoir consulter, modifier ou supprimer les ressources privées d’un utilisateur B.

**2.3.2 Validation des Entrées**

* **Protection contre les injections SQL** : Utilisation systématique de l’ORM (SQLAlchemy ou Django ORM) ; aucune concaténation manuelle de requêtes SQL.

* **Validation stricte** : Validation de toutes les entrées client côté frontend et côté backend via des schémas typés (**Pydantic** pour FastAPI, **Serializers** pour Django REST Framework).

**2.3.3 Bonnes Pratiques**

* **CORS** : Configuration stricte des *Cross-Origin Resource Sharing* autorisant uniquement l’URL du frontend déployé en production et les URLs locales de développement (localhost).

## 2.4 Performance et Disponibilité {#2.4-performance-et-disponibilité}

**2.4.1 Performance de la Base de Données**

* **Indexation** : Ajout d’index sur les clés étrangères et sur les colonnes fréquemment utilisées dans les clauses WHERE / ORDER BY des recherches.

* **Requêtes efficaces** : Prévention du problème « N+1 » lors du chargement de listes d’objets liés (utilisation de joinedload/selectinload sous SQLAlchemy ou select\_related/prefetch\_related sous Django).

**2.4.2 Performance et Expérience Frontend**

* **Retours visuels** : Affichage systématique d’indicateurs de chargement (*spinners*, *skeletons*) lors des appels API.

* **Gestion du Cold Start (Render gratuit)** : Le backend gratuit s’endormant après 15 minutes d’inactivité (\~30s au réveil), le backend doit exposer une route légère GET /health et le frontend doit afficher un message d’attente clair si la première requête met plusieurs secondes.

* **Gestion des médias (le cas échéant)** : Le système de fichiers du plan gratuit de Render étant **éphémère**, il est interdit d’y sauvegarder des fichiers uploadés. Les images doivent être gérées via des URLs externes ou un service gratuit dédié (ex. : Cloudinary).

## 2.5 DevOps, Outils Gratuits et Déploiement en Ligne {#2.5-devops,-outils-gratuits-et-déploiement-en-ligne}

**2.5.1 Gestion de Version**

* **Git et GitHub** : Utilisation professionnelle et collaborative :

  * Travail sur des branches dédiées (feat/nom-fonctionnalite, fix/nom-bug).

  * Fusion dans main via **Pull Requests (PR)** relues et approuvées par au moins un autre membre de l’équipe.

  * Messages de commit clairs et répartition équilibrée des contributions entre les 3 membres.

**2.5.2 Intégration Continue (CI)**

* **Pipeline GitHub Actions** : Déclenchée automatiquement à chaque push ou Pull Request sur la branche principale (main).

* **Étapes obligatoires du pipeline** :

  1. **Linting** : Vérification automatique du formatage et de la qualité du code (Backend \+ Frontend).

  2. **Testing** : Exécution automatique des tests unitaires et d’intégration (pytest).

  3. **Build** : Vérification que le frontend compile sans erreur (npm run build).

* Le README.md du dépôt doit afficher les badges de statut du pipeline CI.

* *(Optionnel / Bonus)* Fourniture de Dockerfile et docker-compose.yml pour l’environnement de développement local.

**2.5.3 Déploiement Continu (CD) sur Plateformes Gratuites**

L’application finale doit être **déployée en ligne et publiquement accessible** le jour de la soutenance en utilisant exclusivement des offres gratuites :

* **Frontend** : **Vercel**, **Cloudflare Pages** ou **Firebase Hosting**.

* **Backend** : **Render** (Web Service gratuit).

* **Base de Données PostgreSQL** : **Neon** ou **Supabase** *(recommandés car persistants gratuitement au-delà de 30 jours, contrairement à la base PostgreSQL gratuite de Render qui expire au bout de 30 jours)*.

---

# **3\. Livrables** {#3.-livrables}

Le projet étant réalisé en **4 semaines (2 Sprints de 2 semaines)**, un jalon intermédiaire est fixé à la **fin de la Semaine 1** pour la validation de la conception (dépôt GitHub initialisé, premier jet des diagrammes UML commité, et tableau Kanban structuré).

L’ensemble des livrables doit être accessible depuis le dépôt GitHub public de l’équipe.

## 3.1 Code Source et Environnement {#3.1-code-source-et-environnement}

1. **Dépôt GitHub Public Complet** :

   * Code source complet (Backend et Frontend) avec un fichier .gitignore adapté (\_\_pycache\_\_, node\_modules, .env, etc.) et un .env.example.

   * Historique de commits propre, branches de fonctionnalités et Pull Requests documentées.

   * **README.md professionnel** à la racine contenant :

     * Présentation du projet et des 3 membres de l’équipe.

     * **Liens directs vers l’application déployée** (Frontend, API Backend et documentation /docs).

     * **Badges de statut** du pipeline GitHub Actions.

     * **Comptes de démonstration pré-remplis** (identifiants et mots de passe pour chaque rôle afin de tester immédiatement l’application en ligne).

     * Instructions claires d’installation et de lancement en local.

2. **Pipeline CI/CD Fonctionnel** :

   * Dossier .github/workflows/ contenant le fichier YAML de la pipeline GitHub Actions fonctionnelle et verte.

## 3.2 Scripts de Base de Données {#3.2-scripts-de-base-de-données}

* **Migrations ORM** : Fichiers de migrations (Alembic ou Django Migrations) permettant de recréer le schéma complet de la base de données depuis zéro.

* **Script de Seeding** : Un script dédié (ex. : seed.py ou commande Django) peuplant la base de données avec un jeu de données réaliste et cohérent (utilisateurs de test, données métier, données externes importées) permettant de démontrer toutes les fonctionnalités dès le premier lancement.

## 3.3 Documentation Technique et Modélisation UML {#3.3-documentation-technique-et-modélisation-uml}

Toute la documentation technique doit être regroupée dans un dossier /docs du dépôt. L’utilisation de **Mermaid** (rendu natif dans les fichiers Markdown sur GitHub) ou **PlantUML** est fortement recommandée afin de versionner la conception avec le code.

1. **Modélisation UML Ciblée (6 Diagrammes)** : Pour rester pragmatique et utile sur 4 semaines, les diagrammes comportementaux doivent porter uniquement sur le **cœur métier** du projet (ne pas modéliser de simples opérations CRUD ou de connexion basique).

   * **Diagramme de Cas d’Utilisation (Use Case)** : Représente les acteurs et délimite clairement le périmètre fonctionnel du MVP.

   * **Diagramme de Classes (Conception / Modèle de Données)** : Représente les entités métier persistées (attributs typés, méthodes clés, associations, cardinalités). Il sert de plan directeur aux modèles de l’ORM et remplace le schéma ER.

   * **Diagramme de Séquence (1 flux critique)** : Illustre les échanges chronologiques complets d’un cas d’utilisation critique (Frontend \--\> Backend \--\> BDD \--\> API externe / gestion de concurrence), incluant les cas alternatifs et d’erreur (alt / opt).

   * **Diagramme d’États-Transitions (State Machine)** : Modélise le cycle de vie strict de l’entité centrale du projet (états, événements, conditions de garde \[guard\] et transitions autorisées/interdites).

   * **Diagramme d’Activité** : Modélise le déroulement algorithmique ou décisionnel de la contrainte métier la plus complexe (ou du script de nettoyage/importation des données externes).

   * **Diagramme de Déploiement (intégrant les Composants)** : Représente l’architecture physique réelle déployée en ligne (Navigateur client, Frontend sur Vercel/Cloudflare/Firebase, Backend sur Render, PostgreSQL sur Neon/Supabase, API externes) et les protocoles utilisés (HTTPS/REST, TLS/PostgreSQL).

2. **Journal des Décisions d’Architecture (docs/ADR.md)** : Document synthétique (1 à 2 pages) justifiant 2 à 3 choix techniques majeurs de l’équipe (alternatives envisagées, solution retenue et justification) couvrant obligatoirement :

   1. Modélisation & Concurrence (structure des tables/statuts choisie pour la contrainte métier principale).

   2. Intégration Externe & Performance (stratégie de cache, timeout, gestion de panne d’API ou nettoyage de données, et indexation SQL).

   3. Sécurité & Déploiement (contrôle d’accès RBAC et adaptation aux contraintes de l’hébergement gratuit).

3. **Documentation de l’API RESTful** :

   * Générée automatiquement (Swagger/OpenAPI via FastAPI ou drf-spectacular pour Django) et consultable en ligne via l’endpoint /docs de l’API déployée.

4. **Guide de Déploiement (docs/DEPLOYMENT.md)** :

   * Procédure concise étape par étape expliquant comment déployer le frontend, le backend et la base de données sur les plateformes gratuites retenues, incluant la liste des variables d’environnement requises.

## 3.4 Documentation de Gestion de Projet (Agile) {#3.4-documentation-de-gestion-de-projet-(agile)}

1. **Tableau Kanban Public (GitHub Projects ou Trello)** :

   * Lien public présent dans le README.md.

   * Organisé par Sprints avec des colonnes claires (À faire, En cours, En revue, Terminé) et des tickets assignés aux membres.

2. **Rapports de Sprint Concis (docs/SPRINT\_1.md et docs/SPRINT\_2.md)** :

   * Un court rapport (1 à 2 pages max) à la fin de la Semaine 2 et de la Semaine 4 incluant : les objectifs du sprint, les tâches accomplies par chaque membre, les obstacles rencontrés et la section obligatoire **« Changement de Cap et Leçons Apprises »**.

## 3.5 Démonstration Finale et Soutenance {#3.5-démonstration-finale-et-soutenance}

1. **Application Déployée en Ligne** :

   * URL publique fonctionnelle du frontend (Vercel / Cloudflare Pages / Firebase Hosting).

   * URL publique fonctionnelle de l’API backend (Render) et de sa documentation (/docs).

2. **Support de Présentation** :

   * Diaporama clair et synthétique (8 à 12 slides) présentant le problème, les choix d’architecture (UML/ADR), le bilan Agile et une synthèse de la démonstration.

3. **Épreuve d’Audit de Code en Direct (Soutenance Orale)** :

   * Chaque membre du groupe devra démontrer individuellement sa maîtrise du code produit à travers trois exercices en direct :

     1. **Navigation commentée** dans un service ou un composant clé.

     2. **Modification en direct** d’une règle métier simple ou d’un endpoint.

     3. **Diagnostic d’un scénario de bug simulé** (traçage entre frontend, API et base de données).

---

# **4\. Critères d'Évaluation** {#4.-critères-d'évaluation}

L’évaluation finale est notée sur **100 points**, répartis en trois axes complémentaires. Une note individuelle peut être modulée au sein du groupe selon l’implication constatée sur GitHub, la gestion de projet et la prestation lors de l’audit de code en direct.

## 4.1 Axe 1 : Ingénierie et Qualité Technique (40 points) {#4.1-axe-1-:-ingénierie-et-qualité-technique-(40-points)}

| Critère | Détails de l'Évaluation | Points |
| :---- | :---- | :---- |
| **1.1. Architecture et Qualité du Code** | \- Séparation claire des couches (Routes / Services / Models) et composants React réutilisables. (4 pts)\- Respect strict du linting et du formatage (ruff/black, ESLint/Prettier). (3 pts)\- Gestion propre des variables d’environnement (.env.example, aucun secret commité). (3 pts) | **10** |
| **1.2. Base de Données et Performance** | \- Modèle relationnel normalisé et cohérent avec le diagramme de classes UML, migrations propres. (4 pts)\- Index pertinents, prévention des requêtes N+1 et gestion de l’atomicité/concurrence si requise. (4 pts)\- Script de *seeding* fonctionnel et jeu de données réaliste. (2 pts) | **10** |
| **1.3. Fiabilité et Tests Automatisés** | \- Au moins 5 tests unitaires (pytest) pertinents ciblant la logique métier pure. (4 pts)\- Au moins 2 tests d’intégration backend testant les endpoints critiques sur base de test. (4 pts)\- Robustesse globale : gestion propre des erreurs API (4xx/5xx) sans crash côté client ou serveur. (2 pts) | **10** |
| **1.4. Sécurité** | \- Authentification JWT fonctionnelle et hachage sécurisé des mots de passe (bcrypt/argon2). (4 pts)\- Contrôles d’autorisation stricts côté backend (RBAC / vérification d’appartenance des ressources). (4 pts)\- Validation rigoureuse des entrées (Pydantic/Serializers) et configuration CORS maîtrisée. (2 pts) | **10** |

## 4.2 Axe 2 : Réalisation Fonctionnelle, UX et Déploiement (35 points) {#4.2-axe-2-:-réalisation-fonctionnelle,-ux-et-déploiement-(35-points)}

| Critère | Détails de l'Évaluation | Points |
| :---- | :---- | :---- |
| **2.1. Complétude du MVP** | \- Toutes les fonctionnalités obligatoires du MVP sont implémentées, fluides et utilisables de bout en bout. | **12** |
| **2.2. Contraintes Métier et Données Externes** | \- Implémentation exacte et fidèle des règles métier spécifiques imposées par le sujet. (8 pts)\- Intégration fiable, sécurisée (timeout/cache/nettoyage) et pertinente de la source de données ou de l’API externe. (5 pts) | **13** |
| **2.3. UX/UI et Déploiement en Ligne** | \- Interface claire, responsive (desktop/mobile) avec retours visuels de chargement et gestion du *cold start*. (4 pts)\- Application déployée, accessible publiquement et stable sur des offres gratuites (Vercel/Cloudflare/Firebase \+ Render \+ Neon/Supabase). (6 pts) | **10** |

## 4.3 Axe 3 : Gestion de Projet, UML et Professionnalisme (25 points) {#4.3-axe-3-:-gestion-de-projet,-uml-et-professionnalisme-(25-points)}

| Critère | Détails de l'Évaluation | Points |
| :---- | :---- | :---- |
| **3.1. Méthodologie Agile, Git et CI** | \- Tableau Kanban bien tenu sur les 2 sprints et rapports de sprint complets incluant la section *« Changement de Cap »*. (3 pts)\- Historique Git propre, utilisation de branches et Pull Requests équilibrées entre les 3 membres. (3 pts)\- Pipeline GitHub Actions fonctionnel (linting \+ tests \+ build) avec badge vert dans le README.md. (2 pts) | **8** |
| **3.2. Modélisation UML et Documentation** | \- Les 6 diagrammes UML demandés (Cas d’utilisation, Classes, Séquence, États-Transitions, Activité, Déploiement) sont clairs, syntaxiquement justes et **strictement fidèles au code réel**. (5 pts)\- ADR.md bien argumenté, README.md complet, DEPLOYMENT.md et documentation API /docs à jour. (4 pts) | **9** |
| **3.3. Soutenance et Audit de Code** | \- Clarté de la présentation, respect du temps et qualité de la démonstration en ligne. (3 pts)\- Maîtrise technique individuelle lors de l’audit en direct (navigation, modification de code, débogage d’un scénario). (5 pts) | **8** |

## 4.4 Résumé de la Notation {#4.4-résumé-de-la-notation}

| Axe d'Évaluation | Points |
| :---- | :---- |
| **Axe 1 : Ingénierie et Qualité Technique** | **40** |
| **Axe 2 : Réalisation Fonctionnelle, UX et Déploiement** | **35** |
| **Axe 3 : Gestion de Projet, UML et Professionnalisme** | **25** |
| **TOTAL** | 100 |

