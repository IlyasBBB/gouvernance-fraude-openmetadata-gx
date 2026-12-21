# Gouvernance des données et de l'IA pour la détection de la fraude aux paiements

![OpenMetadata 2.1.2](https://img.shields.io/badge/OpenMetadata-2.1.2-1F4E5F)
![Great Expectations 1.25](https://img.shields.io/badge/Great%20Expectations-1.25.0-1F4E5F)
![scikit-learn 1.6](https://img.shields.io/badge/scikit--learn-1.6.1-1F4E5F)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-1F4E5F)
![Python 3.12](https://img.shields.io/badge/Python-3.12-1F4E5F)
![Docker](https://img.shields.io/badge/Docker-Compose-1F4E5F)

Mini-projet du cours « Stratégie et gouvernance de la data et de l'IA », École Centrale Casablanca, option S2D (sciences des données). Auteur : **Ilyas Ben Alla**.

Une banque de détail marocaine veut remplacer son moteur de règles antifraude par un modèle d'apprentissage. Le cours chiffre l'enjeu à 150 M MAD de pertes par an, avec un moteur qui ne bloque que 40 % de la fraude (hypothèses illustratives), et découpe le projet en trois phases fermées chacune par un go/no go mesuré : les prérequis data (phase 0), un pilote sur les cartes (phase 1), puis le déploiement (phase 2).

Ce dépôt réalise les trois phases comme une seule chaîne, sur des données fictives :

- **un catalogue OpenMetadata** où chaque table, chaque colonne et le modèle lui-même sont décrits, ont un responsable et un terme de glossaire ;
- **une classification des données personnelles** fondée sur les lois marocaines 09-08 et 05-20, et une **pseudonymisation** appliquée en SQL et testée, utilisée par le prestataire comme par le modèle ;
- **des contrôles qualité Great Expectations** avec correction, quarantaine motivée et score traduit en dirhams et en décision : c'est la phase 0, l'énoncé du mini-projet ;
- **un pilote de scoring des cartes** de 6 mois en parallèle des règles, conduit selon le cycle de vie d'un système d'IA du cours : porte qualité, données pseudonymisées, équité, robustesse, registre du modèle et décision du comité IA. C'est la phase 1 ;
- **un déploiement aux virements instantanés et à la banque mobile**, avec un score calculé avant l'exécution et des variables qui croisent les silos (journal de la banque mobile, carte du même client, comptes mules), sans lever le pseudonyme. C'est la phase 2.

> **Le rapport complet est [`livrables/rapport_projet.pdf`](livrables/rapport_projet.pdf)** (79 pages mis en page avec LaTeX, phases 0, 1 et 2, captures comprises). La note au COMEX est [`livrables/rapport_qualite_comex.html`](livrables/rapport_qualite_comex.html). Ce README résume les résultats et sert de plan du dépôt.

## Résultats

### Phase 0 : les prérequis data

| Critère de passage en phase 1 (cours p. 31 et 33) | Données reçues | Après correction |
|---|---|---|
| Score qualité pondéré des 8 règles (seuil 98 %) | 97,83 % | 100 % |
| Complétude des 20 champs clés (seuil 98 %) | 99,80 % | 100 % |
| Lignes en doublon technique (seuil 0) | 200 | 0 |
| Historique de fraudes étiquetées (seuil 24 mois) | 24 mois, 111 fraudes | 24 mois, 111 fraudes |
| **Décision** | **GO sous conditions** | **GO** |

Ce que coûtent les défauts : 28 des 111 fraudes avérées (25 %) tombent sur une ligne défectueuse, pour 554 211,96 MAD de pertes. Ce sont précisément les exemples dont un modèle a besoin. Les doublons font compter 119 187,73 MAD deux fois, et 360 opérations inexploitables sont en quarantaine, dont 4 fraudes avérées.

Les 200 lignes en doublon et les 180 doublons supprimés ne se contredisent pas : 100 opérations ont été chargées deux fois sous le même identifiant (la règle R6 signale les deux copies, d'où 200 lignes), et 80 autres sous un nouvel identifiant, repérées par R7.

### Phase 1 : le pilote de scoring des cartes

| Pilote, 6 mois jamais vus à l'entraînement | Règles actuelles | Modèle retenu (gradient boosting) |
|---|---|---|
| Fraude bloquée, en montant (critère du cours : 50 %) | 28,9 % | **69,8 %** |
| Fraude bloquée, en nombre | 12,0 % | 55,1 % |
| Alertes (critère du cours : en baisse) | 1 528 | **360** |
| Précision des alertes | 2,2 % | 43,3 % |
| Cartes bloquées à tort | 970 | 186 |
| **Décision du comité IA** | | **GO sous conditions** |

Le modèle est choisi sur la période de validation, jamais sur le pilote : la règle de sobriété garde la régression logistique si elle passe 50 % et si le gradient boosting gagne moins de 3 points. En validation, la logistique atteint 57,6 % et le boosting 74,3 % : le boosting est retenu, et le pilote le confirme (la logistique y tombe à 49,5 %). Les critères du cours sont atteints, tout comme les garde-fous d'équité (aucun groupe d'âge ou de région bloqué à tort plus de 1,22 fois la moyenne), de dérive et de qualité. Un fraudeur qui découpe ses achats sous 1 000 MAD fait pourtant retomber la détection à 43,9 % : un réentraînement est exigé avant la production. Ramené à la banque du cours, le modèle ferait passer les pertes de 150 à 75,5 M MAD par an (105,5 M MAD dans un scénario prudent).

### Phase 2 : le déploiement aux virements instantanés et à la banque mobile

Le modèle cartes passe d'abord en production en version 1.1 : un cumul sur 7 jours et des fraudes fractionnées à l'entraînement lèvent la condition C1 (le test du fractionnement ne coûte plus que 13,7 points au lieu de 25,9). Un second modèle score ensuite chaque virement instantané et chaque paiement mobile **avant son exécution**, en une dizaine de millisecondes.

| Six derniers mois rejoués, tous canaux | Règles actuelles | Déploiement (cartes v1.1 + nouveaux canaux) |
|---|---|---|
| Fraude bloquée, en montant (critère du cours : 60 %) | 5,1 % | **89,9 %** |
| Virements instantanés | 0 % (alertes toutes après l'exécution) | 95,6 % |
| Paiements mobiles | 0 % | 73,8 % |
| Pertes sur 6 mois | 1 687 646 MAD | 178 763 MAD |
| Alertes | 2 051 | 631 |
| **Décision du comité IA** | | **GO sous conditions** |

Sur les virements, le moteur de règles lève ses alertes après le départ des fonds : il repère une partie de la fraude mais n'en bloque aucune. C'est la « détection trop tardive » du cours, mesurée. Les huit variables qui croisent les silos font la différence : sans elles, le modèle des nouveaux canaux retient 84,2 % de la fraude au lieu de 94,8 %, et ses pertes triplent. La règle de sobriété de la phase 1 aurait retenu la régression logistique (2,5 points d'écart) alors qu'elle triple les alertes ; elle a été complétée par une condition sur le volume d'alertes avant le rejeu. Réserve du comité : les clients de l'Oriental sont retenus à tort 1,85 fois plus que la moyenne, sur 11 clients. Ramené à la banque du cours, le déploiement ferait passer les pertes de 150 à 25,3 M MAD par an (70,3 M MAD dans un scénario prudent), sous la cible de 120 M MAD du mois 18.

Les chiffres viennent de [`livrables/score_qualite.json`](livrables/score_qualite.json) (phase 0), [`livrables/phase1/resultats_pilote.json`](livrables/phase1/resultats_pilote.json) (phase 1) et [`livrables/phase2/resultats_deploiement.json`](livrables/phase2/resultats_deploiement.json) (phase 2). Les rapports sont produits à partir de ces fichiers.

## Où trouver chaque livrable

**Phase 0, les cinq étapes de l'énoncé** (partie I du rapport) :

| Étape | Ce qui a été fait | Où le voir |
|---|---|---|
| **1. Installer** | OpenMetadata 2.1.2 sous Docker, CSV chargés dans PostgreSQL, service ingéré (métadonnées, lineage, profilage) | [`docker/`](docker/), [`sql/01_schemas.sql`](sql/01_schemas.sql), [`sql/02_depot.sql`](sql/02_depot.sql), [`config/ingestion/`](config/ingestion/), captures [01](livrables/captures/01_service_postgres_ingere.png), [08](livrables/captures/08_lineage_depot_vers_prestataire.png) et [10](livrables/captures/10_profilage_completude.png) |
| **2. Documenter** | Tables et colonnes décrites, un propriétaire par table, équipes de gouvernance, glossaire unique de 33 termes approuvés couvrant 462 colonnes sur 462 | [`config/catalogue/`](config/catalogue/), [`docs/dictionnaire_donnees.md`](docs/dictionnaire_donnees.md), captures [02](livrables/captures/02_table_transactions_description.png) à [05](livrables/captures/05_glossaire_terme_fraude_averee.png) |
| **3. Classer** | 10 colonnes personnelles taguées (PII, loi 09-08, confidentialité), règle de pseudonymisation écrite, appliquée par une vue SQL, vérifiée par 6 tests | [`docs/regle_pseudonymisation.md`](docs/regle_pseudonymisation.md), [`sql/04_prestataire.sql`](sql/04_prestataire.sql), [`tests/test_pseudonymisation.py`](tests/test_pseudonymisation.py), captures [06](livrables/captures/06_tags_donnees_personnelles.png) à [09](livrables/captures/09_vue_prestataire_pseudonymisee.png) |
| **4. Contrôler** | 8 expectations socle (complétude, format, doublons, montants positifs) et 9 complémentaires, remédiation et quarantaine | [`notebooks/controle_qualite_gx.ipynb`](notebooks/controle_qualite_gx.ipynb) (exécuté), [`config/qualite/regles.yaml`](config/qualite/regles.yaml), [`sql/03_remediation.sql`](sql/03_remediation.sql) |
| **5. Restituer** | Résultats publiés dans OpenMetadata, score pondéré, note HTML au COMEX, rapport PDF | [`livrables/`](livrables/), captures [11](livrables/captures/11_data_quality_resultats_gx.png) et [12](livrables/captures/12_data_quality_apres_correction.png) |

**Phase 1, les six étapes du cycle de vie d'un système d'IA** (cours p. 105, partie II du rapport) :

| Étape | Livrable | Code et preuves |
|---|---|---|
| **1. Cadrer** | [fiche cas d'usage](docs/phase1/fiche_cas_usage.md), [business case](docs/phase1/business_case.md) | [`config/phase1/criteres_go.yaml`](config/phase1/criteres_go.yaml) |
| **2. Évaluer le risque** | [classification AI Act et analyse d'impact](docs/phase1/analyse_impact.md) | tags `Usage_IA` dans [`config/catalogue/classification.yaml`](config/catalogue/classification.yaml) |
| **3. Préparer les données** | [fiche des données](docs/phase1/fiche_donnees.md) | [`sql/10`](sql/10_depot_cartes.sql) à [`13`](sql/13_vues_controle_cartes.sql), [`porte_qualite.py`](src/phase1/porte_qualite.py), [`variables.py`](src/phase1/variables.py), captures [16](livrables/captures/16_p1_vue_entrainement_pseudonymisee.png) et [17](livrables/captures/17_p1_porte_qualite_cartes.png) |
| **4. Valider** | [fiche modèle](docs/phase1/fiche_modele.md) | [`modele.py`](src/phase1/modele.py), [`controles_ia.py`](src/phase1/controles_ia.py), [`notebooks/phase1_pilote_cartes.ipynb`](notebooks/phase1_pilote_cartes.ipynb) (exécuté) |
| **5. Déployer** | [décision du comité IA](docs/phase1/comite_ia.md) | [`pilote.py`](src/phase1/pilote.py), [`publier_om.py`](src/phase1/publier_om.py), captures [13](livrables/captures/13_p1_registre_modele_ia.png) à [15](livrables/captures/15_p1_lineage_modele.png) |
| **6. Suivre et retirer** | [tableau de suivi et journal d'incidents](docs/phase1/suivi_et_incidents.md) | figures dans [`livrables/phase1/`](livrables/phase1/) |

**Phase 2, le même cycle de vie appliqué aux nouveaux canaux** (partie III du rapport) :

| Étape | Livrable | Code et preuves |
|---|---|---|
| **0. Lever les conditions de la phase 1** | [levée des conditions](docs/phase2/levee_conditions.md), [dossier CNDP](docs/phase2/dossier_cndp.md), [notice des analystes](docs/phase2/notice_analystes.md) | [`conditions_phase1.py`](src/phase2/conditions_phase1.py) |
| **1. Cadrer** | [fiche cas d'usage](docs/phase2/fiche_cas_usage.md) | [`config/phase2/criteres_go.yaml`](config/phase2/criteres_go.yaml) |
| **2. Évaluer le risque** | [analyse d'impact](docs/phase2/analyse_impact.md) | classification des IBAN, capture [22](livrables/captures/22_p2_tags_iban_beneficiaire.png) |
| **3. Préparer les données** | porte qualité et vue 360 du client | [`sql/14`](sql/14_depot_canaux.sql) à [`16`](sql/16_vues_canaux.sql), [`porte_qualite_canaux.py`](src/phase2/porte_qualite_canaux.py), [`variables_canaux.py`](src/phase2/variables_canaux.py), capture [21](livrables/captures/21_p2_porte_qualite_canaux.png) |
| **4. Valider** | [fiche modèle](docs/phase2/fiche_modele_canaux.md) | [`deploiement.py`](src/phase2/deploiement.py), [`notebooks/phase2_deploiement.ipynb`](notebooks/phase2_deploiement.ipynb) (exécuté) |
| **5 et 6. Déployer et suivre** | [décision du comité IA](docs/phase2/comite_ia.md) | [`publier_om.py`](src/phase2/publier_om.py), captures [19](livrables/captures/19_p2_registre_modele_canaux.png) et [20](livrables/captures/20_p2_lineage_modele_canaux.png) |

Le dossier [`livrables/`](livrables/) a son propre README qui décrit chaque fichier et chacune des 23 captures.

## Architecture

```mermaid
flowchart LR
    G["Générateurs<br/>phase 0, cartes, virements et mobile"] --> D["Zone de dépôt<br/>schéma depot"]
    D --> R["Remédiation<br/>sql/03, 11 et 15"]
    R --> O["Données corrigées<br/>operations, referentiel, fraude"]
    R --> Q["Quarantaine<br/>qualite"]
    O --> P["Vue prestataire<br/>pseudonymisée"]
    O --> V["Vues d'entraînement et pont<br/>entre canaux, ia, pseudonymisées"]
    D --> GX["Contrôles et porte qualité<br/>Great Expectations"]
    O --> GX
    GX --> S["score_qualite.json"]
    V --> M["Modèles de scoring<br/>cartes et nouveaux canaux"]
    M --> J["Journaux de décision,<br/>résultats des phases 1 et 2"]
    S --> L["Rapport PDF, note HTML,<br/>présentation"]
    J --> L
    GX --> OM[("OpenMetadata<br/>catalogue et registre IA")]
    M --> OM
    Y["config/*.yaml"] --> OM
    D -. ingestion, lineage, profilage .-> OM
```

Trois choix structurent le projet.

1. **Des défauts connus d'avance.** Les deux générateurs injectent des défauts de qualité et les listent un par un dans un manifeste : 2 240 défauts de 16 types en phase 0, 3 848 de 8 types en phase 1, 2 626 de 5 types en phase 2. On mesure donc ce que chaque règle détecte vraiment, au lieu de le supposer.
2. **La gouvernance écrite dans des fichiers.** Descriptions, rôles, glossaire, tags, lineage, règles qualité et critères de go sont décrits en YAML dans [`config/`](config/), versionnés et poussés dans OpenMetadata par script. Si le catalogue est réinstallé, la documentation revient en une commande.
3. **Des zones de données séparées.** Les fichiers reçus ne sont jamais modifiés. La correction produit de nouvelles tables, ce qui ne peut pas être corrigé part en quarantaine avec son motif, et le prestataire comme le modèle ne voient que des vues pseudonymisées.

## Démarche

### Phase 0 : les prérequis data

**Installer.** OpenMetadata tourne avec le Docker Compose officiel de la version 2.1.2, la base des transactions dans un conteneur PostgreSQL 16 séparé (`fraude-db`) sur le même réseau Docker. Les CSV sont chargés tels quels dans le schéma `depot`, toutes les colonnes en texte : un montant « 1 250,50 » doit arriver en base pour être mesuré, pas faire échouer le chargement. Le service est ingéré par trois workflows (métadonnées, lineage, profilage) ; les traitements qui ne sont pas des vues sont déclarés dans [`config/catalogue/lineage.yaml`](config/catalogue/lineage.yaml).

**Documenter.** À la fin de la phase 0, les 13 tables et vues et leurs 168 colonnes étaient décrites, avec un propriétaire, cinq équipes issues de l'organisation du cours et un glossaire de 18 termes, dont les trois que le cours demande de valider (fraude avérée, alerte, faux positif). La phase 1 a ajouté 14 tables et vues, 2 équipes et 8 termes au même catalogue, la phase 2 encore 17 tables et vues et 7 termes : le dictionnaire de données, exporté du catalogue lui-même, compte aujourd'hui 44 tables et 462 colonnes, toutes rattachées à un terme.

**Classer et protéger.** Deux classifications s'ajoutent à celle d'OpenMetadata : `Loi_09_08` (donnée personnelle, CIN soumis à autorisation de la CNDP, donnée bancaire) et `Confidentialite` (quatre niveaux internes, en application de la loi 05-20). La détection automatique d'OpenMetadata, testée à part, ne trouve que 4 colonnes personnelles sur 10 et ne reconnaît ni le CIN ni l'IBAN ([comparaison](docs/comparaison_classification.md)). La [règle de pseudonymisation](docs/regle_pseudonymisation.md) supprime les noms, le téléphone et l'e-mail, remplace le CIN et les identifiants par des pseudonymes HMAC-SHA256 à clé secrète, généralise la date de naissance et tronque l'adresse IP.

**Contrôler.** Chaque règle est décrite dans [`config/qualite/regles.yaml`](config/qualite/regles.yaml) avec sa dimension, sa criticité et sa justification métier. Le notebook les exécute par des checkpoints Great Expectations sur les données reçues, puis sur les données corrigées, et publie chaque résultat dans OpenMetadata.

| Règle | Contrôle | Données reçues | Après correction |
|---|---|---|---|
| R1 | Montant renseigné | 98,82 % | 100 % |
| R2 | Date renseignée | 99,31 % | 100 % |
| R3 | Date au format AAAA-MM-JJ HH:MM:SS | 94,11 % | 100 % |
| R4 | CIN bien formé | 98,53 % | 100 % |
| R5 | IBAN marocain bien formé | 98,82 % | 100 % |
| R6 | Identifiant unique | 98,04 % | 100 % |
| R7 | Même opération jamais chargée deux fois | 96,46 % | 100 % |
| R8 | Montant strictement positif | 99,12 % | 100 % |

Le script [`sql/03_remediation.sql`](sql/03_remediation.sql) normalise les formats, reprend le CIN et l'IBAN de chaque client dans un référentiel, supprime les doublons et met en quarantaine ce qui ne peut pas être corrigé sans revenir à la source : 9 640 lignes propres, 360 en quarantaine, 180 copies supprimées.

**Restituer.** Le score global est la moyenne des 8 règles socle pondérée par leur criticité (critique 3, majeure 2), avec les seuils du cours écrits dans [`config/qualite/score.yaml`](config/qualite/score.yaml). Les cas de test publiés dans OpenMetadata portent le nom de leur règle.

### Phase 1 : le pilote de scoring des cartes

**Cadrer et évaluer le risque.** La fiche cas d'usage et le business case reprennent les gabarits du cours (p. 29 et 30). Le modèle est hors haut risque au sens de l'AI Act, puisque la détection de fraude est exclue de l'annexe III, mais la loi 09-08 s'applique au profilage. Pour éviter qu'il serve un jour au crédit, ce qui le ferait passer en haut risque, sa finalité est écrite dans la vue d'entraînement et taguée dans le catalogue.

**Préparer les données.** Un second générateur produit l'historique de 3 000 cartes : 6 mois de chauffe, 24 mois étiquetés et 6 mois de pilote. Chaque client a ses habitudes, et les fraudeurs s'adaptent aux règles figées. Avant tout entraînement, une porte qualité Great Expectations rejoue la méthode de la phase 0 (100 % après correction). Le modèle ne lit qu'une vue pseudonymisée avec la clé de la phase 0 ; 21 variables sont calculées avec le seul passé de chaque carte.

**Valider et déployer.** Trois candidats (règles, régression logistique, gradient boosting) sont comparés sur un découpage dans le temps, avec un seuil qui minimise les pertes plus 120 MAD par alerte. Le modèle est ensuite mis à l'épreuve : équité par âge et région, quatre tests d'attaque, raisons de chaque alerte pour l'analyste. Il est inscrit au registre des systèmes d'IA d'OpenMetadata, avec ses variables reliées aux colonnes sources. Le comité IA décide à partir du tableau de bord du cours et de garde-fous fixés avant le pilote.

**Suivre.** La performance et la dérive des variables (PSI) sont suivies mois par mois, avec des seuils d'analyse et d'arrêt, un journal d'incidents et une règle de retrait.

### Phase 2 : le déploiement aux virements instantanés et à la banque mobile

**Lever les conditions.** Le modèle cartes v1.1 ajoute trois variables de cumul sur 7 jours et apprend sur 284 copies fractionnées des fraudes passées. Le dossier de demande d'autorisation à la CNDP et la notice des analystes sont rédigés.

**Gouverner les nouvelles sources.** Un troisième générateur produit, pour les mêmes 3 000 clients, 263 788 virements et paiements mobiles, 30 700 événements de sécurité de la banque mobile et 696 fraudes (prise de contrôle de compte, manipulation par un faux conseiller, vol de téléphone), avec 220 comptes mules réutilisés. Même chaîne qu'avant : dépôt brut, remédiation, quarantaine, porte qualité publiée dans OpenMetadata (100 % après correction), IBAN classés Secret. Une règle de plus, S1, vérifie que chaque opération retrouve son client parmi les porteurs de carte.

**Lever les silos sans lever le pseudonyme.** Les trois canaux sont rapprochés par la clé HMAC de la phase 0. Le modèle reçoit huit variables croisées : temps écoulé depuis l'enrôlement d'un appareil ou l'ajout d'un bénéficiaire, fraude récente sur la carte du même client, bénéficiaire déjà reconnu comme compte mule. Chacune n'utilise que ce qui était connu au moment de l'opération.

**Valider, déployer, suivre.** Mêmes candidats, même choix du seuil, latence mesurée opération par opération, équité, quatre nouveaux tests d'attaque, tableau de bord du mois 18 et décision du comité IA. Les deux variables venues des cartes n'apportent rien de mesurable : le comité demande de les retirer au premier réentraînement si cela se confirme (minimisation, loi 09-08).

## Organisation du dépôt

```
gouvernance-fraude/
├── livrables/        Ce qui se lit : rapport PDF, note HTML, présentation, captures, résultats des trois phases
├── docs/             Règle de pseudonymisation, dictionnaire de données, comparaison des classifications
│   ├── phase1/       Les six livrables du cycle de vie du modèle de scoring des cartes
│   └── phase2/       Levée des conditions, cycle de vie du modèle des nouveaux canaux, comité IA
├── notebooks/        Notebooks exécutés : contrôles qualité (phase 0), pilote (phase 1), déploiement (phase 2)
├── config/
│   ├── catalogue/    Descriptions, rôles, glossaire, classification, lineage (YAML poussé dans OpenMetadata)
│   ├── qualite/      Règles qualité et paramètres du score
│   ├── phase1/       Critères de go, porte qualité des cartes, catalogue des variables
│   ├── phase2/       Critères de go du mois 18, porte qualité des nouveaux canaux, libellés v1.1
│   └── ingestion/    Workflows d'ingestion OpenMetadata
├── sql/              01 à 05 pour la phase 0, 10 à 13 pour la phase 1, 14 à 16 pour la phase 2
├── src/
│   ├── generation/   Générateur du jeu de données de la phase 0
│   ├── phase1/       Générateur cartes, porte qualité, variables, modèles, contrôles IA, pilote, registre
│   ├── phase2/       Levée des conditions, générateur des canaux, porte qualité, variables croisées, déploiement
│   ├── catalogue/    Envoi de la configuration à OpenMetadata, export du dictionnaire
│   ├── qualite/      Calcul du score, nommage des cas de test
│   ├── restitution/  Rapport PDF, note HTML, présentation
│   └── captures/     Captures automatiques du catalogue
├── gx/               Contexte Great Expectations (suites, checkpoints, connexion à OpenMetadata)
├── data/raw/         Fichiers générés et manifestes des défauts
├── docker/           Docker Compose d'OpenMetadata 2.1.2 et de la base du projet
├── scripts/          Lancement complet, initialisation et ingestion OpenMetadata
└── tests/            37 tests : générateurs, pseudonymisation, score, phases 1 et 2
```

Les dossiers `livrables/`, `config/`, `sql/`, `src/`, `data/` et `gx/` ont chacun un court README.

## Lancer le projet

Prérequis : Docker (6 Go de mémoire et 4 processeurs au moins), Python 3.12, Node.js, une distribution LaTeX avec XeLaTeX (MiKTeX ou TeX Live) et, sous Windows, Git Bash.

```bash
cp .env.example .env                 # renseigner POSTGRES_PASSWORD et PSEUDO_HMAC_KEY
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt   # .venv/bin/python sous Linux
.venv/Scripts/python -m playwright install chromium
bash scripts/tout_lancer.sh
```

[`scripts/tout_lancer.sh`](scripts/tout_lancer.sh) démarre OpenMetadata et la base, génère et charge les données des trois phases, corrige, pseudonymise, ingère et documente le catalogue, exécute les trois notebooks, publie les modèles, prend les captures, produit le rapport, la note et la présentation, puis lance les tests. Le premier démarrage d'OpenMetadata télécharge plusieurs gigaoctets d'images. Interface : http://localhost:8585.

## Limites connues

- Les données sont fictives, générées avec des graines fixes. Les chiffres des phases 1 et 2 valident la méthode, pas la performance qu'auraient les modèles dans une vraie banque ; la simulation laisse aux fraudes des nouveaux canaux des traces nettes dans le journal mobile.
- Le k-anonymat de la vue du prestataire sur le couple (ville, tranche d'âge) vaut 2 : il faudrait regrouper les villes rares par région.
- La pseudonymisation et le profilage sont appliqués et testés, mais l'avis du DPO et du RSSI et l'autorisation de la CNDP restent à obtenir.
- Sur 587 dates mal formées, 291 ne sont rétablies qu'au jour près : l'heure ou les secondes avaient disparu dans le fichier source.
- Les six derniers mois sont rejoués sur des données passées : la réaction des fraudeurs au nouveau système et le rappel des clients par les analystes ne sont pas simulés. La latence est mesurée sur un portable, pas dans un vrai flux de paiement.
- Conditions encore ouvertes : l'écart d'équité régional de la phase 2 (C5) et le dépôt des dossiers à la CNDP (C2, C6), qui sont prêts mais ne peuvent pas être déposés dans le cadre du projet.
- Dans la simulation, le moteur de règles actuel ne lève jamais d'alerte sur les paiements mobiles : le « 0 % » des règles sur ce canal vient du jeu de données, et une banque réelle ferait sans doute mieux.
- L'interface d'OpenMetadata affiche « Rédigé par admin » sur certaines descriptions, car elle garde le premier auteur ; les modifications suivantes sont faites avec le compte d'Ilyas Ben Alla.

## Technologies et compétences

Gouvernance des données (catalogue, glossaire métier, rôles Data Owner et Data Steward, lineage), qualité des données (dimensions, règles, score pondéré, remédiation), protection des données personnelles (lois 09-08 et 05-20, pseudonymisation HMAC, k-anonymat), gouvernance de l'IA (cycle de vie, AI Act, équité, robustesse, explicabilité, suivi de dérive, registre de modèles), apprentissage automatique (scikit-learn, découpage temporel, choix du seuil par le coût), OpenMetadata (API REST, workflows d'ingestion), Great Expectations, PostgreSQL et SQL, Python (pandas, pytest, Playwright, matplotlib), Docker Compose.

## Auteur

Ilyas Ben Alla, élève ingénieur à l'École Centrale Casablanca, option sciences des données.
