# Audit d'un environnement de données — Erreur sur le Cube OLAP (SuperSmartMarket)

> **Projet 4 — Data Engineer (OpenClassrooms)**  
> **Auteur :** Mikael Godinho (Data Engineer)  
> **Destinataire :** Hugo — Responsable du pôle Business Intelligence (SuperSmartMarket)  
> **Date :** Septembre 2026

---

## Table des matières

1. [Résumé exécutif et contexte de la mission](#1-résumé-exécutif-et-contexte-de-la-mission)
2. [Architecture actuelle du système d'information](#2-architecture-actuelle-du-système-dinformation)
3. [Modélisation en étoile (Schémas Draw.io & Prototype final)](#3-modélisation-en-étoile-schémas-drawio--prototype-final)
4. [Dictionnaire des données](#4-dictionnaire-des-données)
5. [Organisation du dépôt Git](#5-organisation-du-dépôt-git)
6. [MODOP — Mode opératoire de reproduction](#6-modop--mode-opératoire-de-reproduction)
7. [Résultats observés](#7-résultats-observés)
8. [Constats d'audit et analyse des écarts](#8-constats-daudit-et-analyse-des-écarts)
9. [Recommandations techniques et sécurisation SQL](#9-recommandations-techniques-et-sécurisation-sql)
10. [Plan d'action, coûts et matrice d'évolution stratégique](#10-plan-daction-coûts-et-matrice-dévolution-stratégique)
11. [Glossaire technique et conclusion](#11-glossaire-technique-et-conclusion)

---

## 1. Résumé exécutif et contexte de la mission

**SuperSmartMarket** est une chaîne de supermarchés en France qui souhaite personnaliser l'expérience client (coupons ciblés, recommandations basées sur l'historique d'achat) tout en fiabilisant son pilotage financier. L'équipe Business Intelligence (BI) a détecté une instabilité critique dans l'historique du chiffre d'affaires affiché sur Power BI : les montants fluctuent rétroactivement sans explication apparente.

| Indicateur observé | Valeur |
| :--- | :--- |
| **CA initial calculé pour le 14 août 2024** | **275 186,59 €** |
| **CA constaté le 16 août 2024 (pour le 14 août)** | **284 243,88 €** |
| **Écart constaté** | **+9 057,29 €** |
| **Contexte métier** | Tous les magasins étaient **fermés le 15 août** |

- **Objectifs de l'audit :** confirmer mathématiquement les chiffres Power BI à partir des données brutes, identifier la cause racine de l'écart exact de **9 057,29 €** via l'analyse des logs système, et concevoir un prototype de base de données résilient sous **PostgreSQL**.
- **Conclusions principales :** l'instabilité n'est pas liée à un bug Power BI mais à un **retard de synchronisation ETL (batch de nuit)** — exactement **1 379 ventes** du 14 août ont été insérées le 15 août. L'audit révèle également l'utilisation d'un **identifiant technique orphelin** et une **vulnérabilité structurelle sur l'historique des prix** (absents de la table de faits `ventes`).

---

## 2. Architecture actuelle du système d'information

Le pipeline décisionnel de SuperSmartMarket s'appuie sur une architecture Microsoft en trois couches (représentation du schéma d'architecture fourni en Mission 1, également archivé dans [01_architecture_entreprise.jpg](./01_donnees_sources/01_architecture_entreprise.jpg)) :

```mermaid
flowchart LR
    OLTP[("Base de données en live - Microsoft SQL Server (OLTP)")]
    OLAP["Cube OLAP - Microsoft Azure Analysis Services"]
    ERP["Site internet et ERP de l'entreprise"]
    PBI["Serveur de DataViz - Microsoft Power BI"]

    OLTP --> OLAP
    OLTP --> ERP
    OLAP --> PBI
```

1. **Serveur OLTP (`Microsoft SQL Server`)** : base transactionnelle en production gérant les encaissements quotidiens, le site internet et l'ERP.
2. **Cube OLAP (`Microsoft Azure Analysis Services`)** : entrepôt analytique recevant les transferts depuis l'OLTP sous forme de schéma en étoile (table de faits `Ventes` + dimensions).
3. **DataViz (`Microsoft Power BI`)** : tableaux de bord décisionnels alimentés par le cube, sur lesquels l'anomalie rétroactive de chiffre d'affaires a été repérée.

### Méthodologie d'investigation (POC PostgreSQL)

Pour éviter toute saturation ou altération du serveur OLAP de production, l'audit a été mené sur un **prototype local isolé (POC)** sous **PostgreSQL** (administré via **DBeaver**) :
- Extraction et nettoyage des sources Excel (`Extraction+cube+OLAP` et `Logs`) vers CSV en Python ;
- Reconstruction manuelle du schéma en étoile avec contraintes de clés primaires (`PK`) et étrangères (`FK`) ;
- Chargement rapide et fiable en base via la commande PostgreSQL `COPY`.

---

## 3. Modélisation en étoile (Schémas Draw.io & Prototype final)

### 3.1 Modèle conceptuel initial (issu du diagramme `.drawio`)

Ce modèle reprend la structure relationnelle en étoile conçue dans le fichier `02_schema_etoile_prototype.drawio` autour de la table de faits `ventes` et des quatre tables de dimensions :

```mermaid
erDiagram
    CALENDRIER {
        date date_vente PK
        varchar jour
        integer mois
    }
    EMPLOYES {
        varchar id_employe PK
        varchar nom_employe
    }
    PRODUITS {
        bigint ean PK
        varchar nom_produit
        numeric prix
    }
    CLIENTS {
        varchar customer_id PK
        varchar nom_client
    }
    VENTES {
        varchar id_bdd PK
        varchar customer_id FK
        varchar id_employe FK
        bigint ean FK
        date date_vente FK
        varchar id_ticket
    }

    CALENDRIER ||--o{ VENTES : "definit"
    EMPLOYES ||--o{ VENTES : "encaisse"
    PRODUITS ||--o{ VENTES : "concerne"
    CLIENTS ||--o{ VENTES : "achete"
```

### 3.2 Modèle complet et sécurisé déployé sous PostgreSQL (Prototype final)

Le prototype final déployé dans PostgreSQL (et sauvegardé dans [09_dump_supersmartmarket_final.sql](./03_scripts_sql/09_dump_supersmartmarket_final.sql)) conserve toutes les colonnes métiers, utilise la clé numérique Excel (`INTEGER`) sur `calendrier."date"`, intègre la table `logs`, la colonne `date_fr`, la contrainte `NOT NULL` sur `employes.employe` et la colonne `prix_unitaire` figée par trigger dans `ventes` :

```mermaid
erDiagram
    CALENDRIER {
        integer date PK "Cle numerique Excel ex 45518"
        integer annee
        integer mois
        date jour
        varchar mois_nom
        varchar annee_mois
        varchar jour_semaine
        varchar trimestre
        varchar date_fr "Format JJ/MM/AAAA"
    }
    EMPLOYES {
        varchar id_employe PK
        varchar employe "NOT NULL apres securisation"
        varchar prenom
        varchar nom
        integer date_debut FK
        varchar hash_mdp
        varchar mail
    }
    PRODUITS {
        bigint ean PK
        varchar categorie
        varchar rayon
        varchar libelle_produit
        numeric prix
    }
    CLIENTS {
        varchar customer_id PK
        date date_inscription
    }
    VENTES {
        varchar id_bdd PK
        varchar customer_id FK
        varchar id_employe FK
        bigint ean FK
        integer date_achat FK
        varchar id_ticket
        numeric prix_unitaire "Fige par trigger trg_figer_prix"
    }
    LOGS {
        serial id_log PK
        varchar id_user
        integer date FK
        varchar action
        varchar table_insert
        varchar id_ligne
        varchar champs
        text detail
    }

    CALENDRIER ||--o{ VENTES : "date_achat"
    CALENDRIER ||--o{ EMPLOYES : "date_debut"
    CALENDRIER ||--o{ LOGS : "date"
    EMPLOYES ||--o{ VENTES : "encaisse"
    PRODUITS ||--o{ VENTES : "concerne"
    CLIENTS ||--o{ VENTES : "achete"
```

---

## 4. Dictionnaire des données

Synthèse issue du dictionnaire de données initial et du prototype PostgreSQL final :

### Table de faits : `ventes` (Feuille *« Vente Détail »*)

| Colonne source | Colonne SQL | Type (POC final) | Nature | Règle de gestion |
| :--- | :--- | :--- | :--- | :--- |
| `ID_BDD` | `id_bdd` | `VARCHAR(50)` | Élémentaire (`PK`) | Identifiant unique de la ligne de vente |
| `CUSTOMER_ID` | `customer_id` | `VARCHAR(50)` | Clé étrangère (`FK`) | Référence `clients(customer_id)` |
| `id_employe` | `id_employe` | `VARCHAR(50)` | Clé étrangère (`FK`) | Référence `employes(id_employe)` |
| `EAN` | `ean` | `BIGINT` (13) | Clé étrangère (`FK`) | Référence `produits(ean)` |
| `Date achat` | `date_achat` | `INTEGER` | Clé étrangère (`FK`) | Clé Excel (`45518`), référence `calendrier("date")` |
| `ID ticket` | `id_ticket` | `VARCHAR(50)` | Élémentaire | Un même ticket peut regrouper plusieurs `id_bdd` |
| *(Ajout sécurisation)* | `prix_unitaire` | `NUMERIC(10,2)` | Calculée (Trigger) | Prix catalogue figé à l'insertion par `trg_figer_prix` |

### Dimensions & Logs

| Table | Colonne SQL | Type | Nature | Règle de gestion / Signification |
| :--- | :--- | :--- | :--- | :--- |
| **`produits`** | `ean` | `BIGINT` (13) | `PK` | Code-barres unique du produit |
| | `categorie` | `VARCHAR(100)` | Élémentaire | Catégorie du produit |
| | `rayon` | `VARCHAR(100)` | Élémentaire | Rayon du magasin |
| | `libelle_produit` | `VARCHAR(255)` | Élémentaire | Libellé et description du produit |
| | `prix` | `NUMERIC(10,2)` | Élémentaire | Prix unitaire catalogue (`> 0`) |
| **`clients`** | `customer_id` | `VARCHAR(50)` | `PK` | Identifiant unique du client (ex. `CUST-...`) |
| | `date_inscription` | `DATE` | Élémentaire | Date d'inscription du client |
| **`calendrier`** | `"date"` | `INTEGER` | `PK` | Clé numérique calendaire Excel (unique) |
| | `annee`, `mois` | `INTEGER` | Élémentaire | Année et numéro de mois (`1` à `12`) |
| | `jour` | `DATE` | Élémentaire | Date réelle formatée (`AAAA-MM-JJ`) |
| | `mois_nom`, `annee_mois`, `jour_semaine`, `trimestre` | `VARCHAR` | Élémentaire | Attributs temporels de reporting |
| | `date_fr` *(ajout SQL)* | `VARCHAR(15)` | Calculée | Date formatée `JJ/MM/AAAA` |
| **`employes`** | `id_employe` | `VARCHAR(50)` | `PK` | Identifiant unique de l'employé |
| | `employe` | `VARCHAR(150)` | Élémentaire | Identifiant/nom court — **`NOT NULL` après correctif** |
| | `prenom`, `nom`, `hash_mdp`, `mail` | `VARCHAR` | Élémentaire | Informations nominatives et de compte |
| | `date_debut` | `INTEGER` | `FK` | Référence `calendrier("date")` |
| **`logs`** | `id_log` | `SERIAL` | `PK` | Identifiant séquentiel de log |
| | `id_user` | `VARCHAR(100)` | Élémentaire | Compte ayant déclenché l'action |
| | `"date"` | `INTEGER` | `FK` | Date de l'action dans les logs (`calendrier."date"`) |
| | `action`, `table_insert`, `id_ligne`, `champs`, `detail` | `VARCHAR` / `TEXT` | Élémentaire | Type d'opération (`INSERT`/`UPDATE`/`DELETE`), cible et détail |

---

## 5. Organisation du dépôt Git

Les scripts et sources suivis par Git sont numérotés dans l'ordre d'exécution. Les dossiers locaux d'archivage (`04_architecture_et_documentation/` et `05_livrables/`) sont exclus du suivi via [.gitignore](./.gitignore), et leur contenu essentiel est restitué dans ce `README.md`.

```text
p4_audit_cube_olap_supersmartmarket/
├── README.md
├── requirements.txt
├── .gitignore
├── 01_donnees_sources/
│   ├── 01_architecture_entreprise.jpg
│   ├── 02_Extraction_cube_OLAP_14_aout_2024.xlsx
│   └── 03_Logs_systeme.xlsx
├── 02_scripts_python/
│   ├── etl_utils.py
│   ├── 01_cube_olap_to_csv_minimaliste.py
│   ├── 02_cube_olap_to_csv_complet.py
│   └── 03_logs_to_csv.py
└── 03_scripts_sql/
    ├── 01_creation_bdd_et_tables.sql
    ├── 02_import_donnees_csv.sql
    ├── 03_enrichissement_calendrier_date_fr.sql
    ├── 04_requetes_validation_bi.sql
    ├── 05_creation_et_import_logs.sql
    ├── 06_requetes_audit_logs.sql
    ├── 07_securisation_schema_et_trigger.sql
    ├── 08_vues_reporting_et_audit.sql
    └── 09_dump_supersmartmarket_final.sql
```

---

## 6. MODOP — Mode opératoire de reproduction

### Prérequis

- **Python 3.10+** avec `pandas` et `openpyxl` ([requirements.txt](./requirements.txt))
- **PostgreSQL** (version 18 utilisée lors de l'export) avec `psql` / `pg_restore` ou **DBeaver**
- Sous Windows, les commandes SQL `COPY` pointent vers `C:/temp/p4_output_csv/` afin que le service système PostgreSQL dispose des droits de lecture sur les fichiers CSV.

### Option A — Restauration rapide du prototype final (recommandée)

Le fichier [09_dump_supersmartmarket_final.sql](./03_scripts_sql/09_dump_supersmartmarket_final.sql) est un dump PostgreSQL au format custom (`PGDMP`). Il inclut l'intégralité des tables, des données, du trigger `trg_figer_prix`, des contraintes et des vues finales.

```bash
# 1. Créer la base de données vierge
createdb -U postgres -E WIN1252 supersmartmarket

# 2. Restaurer le dump complet
pg_restore -U postgres -d supersmartmarket --no-owner --no-privileges 03_scripts_sql/09_dump_supersmartmarket_final.sql
```

> Sous **DBeaver** : créer la base `supersmartmarket`, faire clic droit sur la base → *Tools → Restore*, puis sélectionner `03_scripts_sql/09_dump_supersmartmarket_final.sql`.
>
> **Note :** Si vous restaurez le dump d'origine ci-dessus, réexécutez ensuite [03_enrichissement_calendrier_date_fr.sql](./03_scripts_sql/03_enrichissement_calendrier_date_fr.sql), [07_securisation_schema_et_trigger.sql](./03_scripts_sql/07_securisation_schema_et_trigger.sql) et [08_vues_reporting_et_audit.sql](./03_scripts_sql/08_vues_reporting_et_audit.sql) afin d'appliquer les correctifs sur `calendrier.jour`, `trg_figer_prix` (`INSERT OR UPDATE`) et `vue_analyse_ventes` (`v.prix_unitaire`).

---

### Option B — Exécution pas à pas du pipeline ETL et des scripts SQL

#### Étape 1 — Préparer l'environnement Python

```bash
python -m venv .venv
# Activation sous Linux/macOS :
source .venv/bin/activate
# Activation sous Windows (Invite de commandes cmd) :
# .venv\Scripts\activate.bat

pip install -r requirements.txt
```

#### Étape 2 — Générer les CSV depuis les fichiers Excel sources

Exécuter les scripts Python suivants pour générer les CSV complets prêts pour l'import PostgreSQL dans `C:/temp/p4_output_csv/` (UTF-8 sans BOM) :

```bash
# 1. Export complet du cube OLAP vers C:/temp/p4_output_csv/ (aligné sur les scripts SQL 01-02)
python 02_scripts_python/02_cube_olap_to_csv_complet.py

# 2. Nettoyage des logs système vers C:/temp/p4_output_csv/logs.csv (aligné sur le script SQL 05)
python 02_scripts_python/03_logs_to_csv.py

# (Optionnel — POC initial V1) Export minimaliste vers ./output_csv_minimaliste/ :
# python 02_scripts_python/01_cube_olap_to_csv_minimaliste.py
```

> **Note technique :** Les scripts `02_cube_olap_to_csv_complet.py` et `03_logs_to_csv.py` conservent les clés temporelles numériques Excel (`INTEGER`, ex. `45518` pour le `14/08/2024`) sur `calendrier."date"`, `employes.date_debut`, `ventes.date_achat` et `logs."date"`, tout en reconstruisant les vraies dates `YYYY-MM-DD` sur `calendrier.jour` et `clients.date_inscription`. Ils acceptent également l'option `--output-dir <dossier>` pour personnaliser l'emplacement de sortie.

#### Étape 3 — Initialiser la base PostgreSQL et charger le modèle en étoile

```bash
# Créer la base vierge (depuis la base postgres)
psql -U postgres -c "CREATE DATABASE supersmartmarket;"

# Exécuter les scripts SQL dans l'ordre sur la base supersmartmarket
psql -U postgres -d supersmartmarket -f 03_scripts_sql/01_creation_bdd_et_tables.sql
psql -U postgres -d supersmartmarket -f 03_scripts_sql/02_import_donnees_csv.sql
psql -U postgres -d supersmartmarket -f 03_scripts_sql/03_enrichissement_calendrier_date_fr.sql
```

#### Étape 4 — Valider les chiffres BI et auditer les logs

```bash
psql -U postgres -d supersmartmarket -f 03_scripts_sql/04_requetes_validation_bi.sql
psql -U postgres -d supersmartmarket -f 03_scripts_sql/05_creation_et_import_logs.sql
psql -U postgres -d supersmartmarket -f 03_scripts_sql/06_requetes_audit_logs.sql
```

#### Étape 5 — Déployer les correctifs de sécurisation et les vues

```bash
psql -U postgres -d supersmartmarket -f 03_scripts_sql/07_securisation_schema_et_trigger.sql
psql -U postgres -d supersmartmarket -f 03_scripts_sql/08_vues_reporting_et_audit.sql
```

---

## 7. Résultats observés

### 7.1 Validation de l'anomalie BI ([04_requetes_validation_bi.sql](./03_scripts_sql/04_requetes_validation_bi.sql))

#### 1) Chiffre d'affaires total du 14 août 2024

| `chiffre_affaires_14_aout` |
| :---: |
| **284243.88** |

- Le recalcul SQL confirme exactement les **284 243,88 €** affichés dans Power BI (écart de **+9 057,29 €** par rapport aux **275 186,59 €** initiaux). La piste d'un bug visuel Power BI est écartée.

#### 2) Top 10 des clients par chiffre d'affaires

| `customer_id` | `chiffre_affaires_total` |
| :--- | :---: |
| `CUST-JNSOZSFORR88` | 846.86 |
| `CUST-GM6VBAYAB8SF` | 666.86 |
| `CUST-L2ST2JHI7K9O` | 644.18 |
| `CUST-WU7ZKQJE4L17` | 608.93 |
| `CUST-9WM83101QDTI` | 582.03 |
| `CUST-ZMAOVX8XYGJY` | 576.39 |
| `CUST-3K66CV0OHH7Q` | 571.44 |
| `CUST-CG23SXJDRNYR` | 531.09 |
| `CUST-D8IOFHVUFX3Y` | 477.35 |
| `CUST-IHN1HQRI7PYJ` | 463.73 |

- Les jointures du modèle en étoile (`ventes` ↔ `produits` ↔ `clients`) s'exécutent sans erreur et valident la cohérence structurelle de la base.

#### 3) Chiffre d'affaires encaissé par employé (extrait Top 11)

| `nom_employe` | `chiffre_affaires_encaisse` | `part_pourcentage` |
| :--- | :---: | :---: |
| `aboulet` | 7818.82 | 2.75 |
| `ejacquier` | 7736.16 | 2.72 |
| `cdelisle` | 6995.14 | 2.46 |
| `pmanoury` | 6616.46 | 2.33 |
| `tarsenault` | 6483.84 | 2.28 |
| `adufresne` | 6361.22 | 2.24 |
| `adutertre` | 6133.34 | 2.16 |
| `pange` | 6112.37 | 2.15 |
| `alièvremont` | 6111.18 | 2.15 |
| `prodier` | 6094.62 | 2.14 |
| `sdeslys` | 5989.84 | 2.11 |

---

### 7.2 Audit des logs et cause racine ([06_requetes_audit_logs.sql](./03_scripts_sql/06_requetes_audit_logs.sql))

#### 1) Panorama global des modifications

| `action` | `table_cible` | `date_log` | `nombre_de_modifications` |
| :--- | :--- | :--- | :---: |
| `INSERT` | `Ventes` | 2024-08-14 | 199 990 |
| `INSERT` | `Ventes` | 2024-08-15 | 6 895 |
| `UPDATE` | `Produits` | 2024-08-14 | 575 |
| `INSERT` | `Client` | 2024-08-14 | 20 |
| `UPDATE` | `Employé` | 2024-08-14 | 7 |
| `DELETE` | `Employé` | 2024-08-14 | 2 |

#### 2) Croisement logs d'insertion vs dates réelles des tickets

| `action` | `table_cible` | `date_insertion_logs` | `date_vente` | `nombre_de_ventes` | `montant_total` |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `INSERT` | `Ventes` | 14/08/2024 | 14/08/2024 | **39 998** | **275 186,59 €** |
| `INSERT` | `Ventes` | 15/08/2024 | 14/08/2024 | **1 379** | **9 057,29 €** |

- `39 998 + 1 379 = 41 377` ventes et `275 186,59 + 9 057,29 = 284 243,88 €` : l'écart de **9 057,29 €** est expliqué au centime près par ce lot de rattrapage inséré le 15 août.

#### 3) Identification du compte responsable des insertions

| `identifiant_connexion` | `nom_employe` | `date_action` | `nombre_de_ventes_inserees` |
| :--- | :---: | :---: | :---: |
| `08c8b678f8e6f0caz05880ef4ebba10az` | *(vide / NULL)* | 14/08/2024 | 39 998 |
| `08c8b678f8e6f0caz05880ef4ebba10az` | *(vide / NULL)* | 15/08/2024 | 1 379 |

---

### 7.3 Vérification des vues déployées ([08_vues_reporting_et_audit.sql](./03_scripts_sql/08_vues_reporting_et_audit.sql))

#### Contrôle de complétude via `vue_audit_completude`

| `date_analyse` | `total_insertions_logs` | `total_ventes_en_base` | `ecart_lignes` |
| :---: | :---: | :---: | :---: |
| 15/08/2024 | 1 379 | 0 | **1 379** |
| 14/08/2024 | 39 998 | 41 377 | **-1 379** |

#### Aperçu de la vue unifiée `vue_analyse_ventes` (5 premières lignes)

| `identifiant_vente` | `date_achat` | `mois` | `libelle_produit` | `rayon` | `client` | `vendeur` | `montant_vente` |
| :--- | :---: | :--- | :--- | :--- | :--- | :--- | :---: |
| `HZDG8U15NNY7SI6HDK8NMFDEK7MOVUX31VY` | 14/08/2024 | août | `conf fraise / f bois all 205g` | `confitures` | `CUST-G42Z6WE8QLWJ` | `rbechard` | 4.60 |
| `1H51BRR800TK9DCIH8M9QCRH3LEAR0JWALJ` | 14/08/2024 | août | `1l nectar peche de vigne` | `jus` | `CUST-CUA37GP8GABQ` | `tarsenault` | 5.02 |
| `W6VNWK6ZX0D4QZ545ZD5Y0THWQQDBTXABXO` | 14/08/2024 | août | `ams complet 900g` | `pains speciaux emballes` | `CUST-NHWI0DGNESYI` | `egrosjean` | 1.96 |
| `58EC3JD1TDZZAVQZAW4AHFOUEKTR61ZLB70` | 14/08/2024 | août | `pattex colle 100% 100g` | `colles et adhesifs` | `CUST-IYXDMN7Q11O4` | `pmanoury` | 9.50 |
| `96FE6HA91BRDDF6XRI3O9B83M5PKIXCIXZV` | 14/08/2024 | août | `rouge toujours cerise` | `gemey` | `CUST-VR9O54A46EVF` | `vjacquier` | 11.30 |

---

## 8. Constats d'audit et analyse des écarts

Synthèse issue du rapport d'audit détaillé :

### Constats critiques

1. **Constat 1 — Désynchronisation des flux d'insertion (Cause du CA fluctuant)**  
   - *Description :* interruption ou retard du batch ETL de nuit (surcharge ou file d'attente serveur).  
   - *Preuve :* `39 998` ventes intégrées le 14 août (`275 186,59 €`) et un reliquat de `1 379` ventes du 14 août insérées le 15 août (`9 057,29 €`).  
   - *Impact :* indicateurs financiers incomplets et mouvants lors des consultations BI.

2. **Constat 2 — Profils orphelins et faille de traçabilité**  
   - *Description :* insertions massives réalisées par un identifiant technique absent du référentiel employés.  
   - *Preuve :* `08c8b678f8e6f0caz05880ef4ebba10az` a poussé les `41 377` ventes des 14 et 15 août sans aucun nom associé (`employe` vide/`NULL`).  
   - *Impact :* perte de traçabilité des actions en base et impossibilité d'auditer les encaissements par vendeur.

3. **Constat 3 — Vulnérabilité historique des prix**  
   - *Description :* le modèle en étoile initial ne stocke pas le prix dans `ventes` et dépend dynamiquement de `produits.prix`.  
   - *Preuve :* **575 `UPDATE`** sur `Produits` relevés dans les logs le 14 août. Par ailleurs, la corruption de certaines décimales en dates calendaires dans les logs Excel rend impossible le recalcul rétroactif exact des anciens prix écrasés sans historisation.  
   - *Impact :* toute mise à jour tarifaire dans le catalogue modifie rétroactivement l'historique comptable du chiffre d'affaires.

### Analyse et causes des écarts

- **Écart aux standards de gouvernance OLAP :** un entrepôt décisionnel doit garantir une fraîcheur de données surveillée et l'immuabilité des faits historiques.
- **Causes racines identifiées :** absence d'alerte/monitoring sur la complétude des batchs, absence de contrainte `NOT NULL` sur le référentiel employés, absence d'un mécanisme figeant le prix unitaire à la transaction.

---

## 9. Recommandations techniques et sécurisation SQL

Implémentées dans [07_securisation_schema_et_trigger.sql](./03_scripts_sql/07_securisation_schema_et_trigger.sql) et [08_vues_reporting_et_audit.sql](./03_scripts_sql/08_vues_reporting_et_audit.sql) :

| Priorité | Recommandation | Implémentation technique | Bénéfice attendu |
| :--- | :--- | :--- | :--- |
| **Priorité absolue** | **1. Contrôle continu de la complétude** | Vue SQL `vue_audit_completude` | Compare chaque jour `logs` vs `ventes` ; alerte immédiate si `ecart_lignes <> 0`. |
| **Priorité absolue** | **2. Sécurisation de l'historique financier** | Colonne `ventes.prix_unitaire` (`NOT NULL`) + Trigger `trg_figer_prix` (`set_prix_vente()`) | Fige automatiquement le prix catalogue à chaque `INSERT` et protège les `UPDATE` dans `ventes`. |
| **Priorité haute** | **3. Sécurisation du référentiel employé** | `ALTER TABLE employes ALTER COLUMN employe SET NOT NULL;` | Interdit la création de comptes anonymes ou orphelins non identifiés. |
| **Priorité haute** | **4. Simplification de la DataViz** | Vue dénormalisée `vue_analyse_ventes` | Met à plat le modèle en étoile pour Power BI en exposant le `prix_unitaire` figé. |

### Points de vigilance et priorité stratégique

- **Passivité des vues :** `vue_analyse_ventes` simplifie la lecture mais ne corrige pas les retards d'alimentation à la source (d'où la nécessité de `vue_audit_completude`).
- **Coût du Trigger en écriture :** un trigger `BEFORE INSERT OR UPDATE` ajoute une sollicitation CPU/I/O à chaque écriture et nécessite une documentation rigoureuse (si le trigger échoue, l'opération est bloquée).
- **Priorité stratégique OLAP :** redimensionner les ressources serveur (CPU/RAM), privilégier les batchs incrémentaux, mettre en place un monitoring proactif et isoler les flux d'écriture des requêtes Power BI.

---

## 10. Plan d'action, coûts et matrice d'évolution stratégique

### Plan d'action sur un Sprint de 2 semaines

| Phase | Période | Actions clés |
| :--- | :--- | :--- |
| **Phase 1 — Préparation & Sécurisation** | Semaine 1 (Jours 1–2) | Sauvegarde complète (`pg_dump`), tests en pré-production, ajout de `prix_unitaire` dans `ventes` et contrainte `NOT NULL` sur `employes`. |
| **Phase 2 — Automatisation & Vues** | Semaine 1 (Jours 3–5) | Déploiement de la fonction PL/pgSQL `set_prix_vente()`, du trigger `trg_figer_prix`, de `vue_analyse_ventes` et de `vue_audit_completude`. |
| **Phase 3 — Recette & Accompagnement** | Semaine 2 | Validation de la fraîcheur et de l'intégrité sur le serveur OLAP, recette des indicateurs Power BI avec l'équipe métier, transmission documentaire. |

- **Coût technologique direct :** **0 €** (SQL natif et moteurs Open Source, sans achat de licence).
- **Investissement en ressources internes :** **~ 7 jours/homme** (Data Engineer) + **~ 2 jours/homme** (Équipe BI).

### Matrice de décision à long terme

| Scénario d'évolution | Description technique | Avantages | Inconvénients / Risques | Coût estimé |
| :--- | :--- | :--- | :--- | :--- |
| **Option 1 : Évolution de l'existant (Azure + Correctifs)** | Maintien d'Azure Analysis Services, correctifs SQL (Triggers) et hausse dynamique RAM/CPU | Continuité d'outil BI, correctif immédiat, pas de serveur physique | Dépendance aux batchs (pas de temps réel), soumis au Cloud Act américain | **Faible à Moyen** (0 € licence, hausse facture cloud Azure) |
| **Option 2 : Modernisation avec Microsoft Fabric** | Migration de l'OLAP vers Microsoft Fabric (OneLake, DirectLake, MPP) | Temps réel (fin des décalages batch), très forte scalabilité, intégration native Power BI | Vendor lock-in Microsoft, refonte complète des flux d'intégration | **Élevé** (capacité de calcul Fabric + licences Premium) |
| **Option 3 : Souveraineté Numérique & Open-Source** | Cloud européen (OVH, Scaleway), base Open Source (ClickHouse / PostgreSQL optimisé), Apache Superset | Indépendance juridique (SecNumCloud, RGPD), 0 € licence propriétaire, rapidité d'agrégation | Conduite du changement (abandon de Power BI), infogérance et maintenance interne | **Licences : 0 €** (coût humain et d'exploitation élevé) |

---

## 11. Glossaire technique et conclusion

### Glossaire (extrait du rapport d'audit)

- **Trigger (Déclencheur) :** automatisation centralisant une règle métier lors d'un événement (`INSERT`, `UPDATE`, `DELETE`) sur une table.
- **Contrainte `NOT NULL` :** règle d'intégrité imposée à une colonne pour interdire l'enregistrement de valeurs nulles/vides.
- **Vue SQL (`VIEW`) :** requête enregistrée en lecture seule (`SELECT`) qui s'interroge comme une table virtuelle sans dupliquer les données sur disque.

### Conclusion

- **Diagnostic résolu :** le mystère des **9 057,29 €** est formellement expliqué par le décalage d'insertion de **1 379 ventes** du 14 août injectées le 15 août.
- **Socle décisionnel fiabilisé :** l'ajout du trigger `trg_figer_prix`, de la contrainte `NOT NULL`, de `vue_audit_completude` et de `vue_analyse_ventes` transforme une architecture fragile en un environnement auditable et pérenne pour SuperSmartMarket.
