# Online Retail Business Intelligence

## 1. Présentation du projet

Ce projet consiste à concevoir et réaliser un système décisionnel pour l'analyse des ventes d'une entreprise e-commerce à partir du dataset **Online Retail** (`Projet7.xlsx`).

La solution comprend :
- l'exploration et le nettoyage des données ;
- la conception d'un Data Warehouse relationnel sous PostgreSQL ;
- un pipeline ETL développé en Python ;
- des analyses OLAP avec Atoti ;
- une application interactive avec Streamlit ;
- un module bonus de prédiction des ventes avec Machine Learning.

## 2. Technologies utilisées

- **Python** : traitement et automatisation.
- **Pandas / NumPy** : manipulation et préparation des données.
- **PostgreSQL** : stockage du Data Warehouse.
- **Psycopg2** : connexion Python–PostgreSQL.
- **PygramETL** : chargement des dimensions.
- **Atoti** : cube et analyses OLAP.
- **Streamlit** : interface utilisateur.
- **Plotly** : visualisations interactives.
- **Scikit-learn** : modèle de prédiction des ventes (`RandomForestRegressor`).
- **OpenPyXL** : lecture des fichiers Excel.

## 3. Structure du projet

La structure utilisée dans le projet est organisée comme suit (les noms ou emplacements des scripts peuvent être adaptés à l'arborescence réelle) :

```text
Projet_LEBI_OnlineRetail/
├── app/
│   └── app.py
├── data/
│   ├── raw/
│   │   └── Projet7.xlsx
│   └── processed/
│       └── online_retail_clean.csv
├── database/
│   └── schema.sql
├── etl/
│   ├── 01_data_exploration.py
│   ├── 02_data_cleaning.py
│   ├── 03_etl.py
│   └── 04_fact_loading.py
├── olap/
│   └── 05_olap_analysis.ipynb
├── requirements.txt
└── README.md
```

> Si les scripts ETL se trouvent directement à la racine du projet au lieu du dossier `etl/`, conservez leur emplacement réel. L'application recherche les scripts à la racine et dans `etl/`.

## 4. Pré-requis

- Windows, Linux ou macOS.
- Python **3.12** (l'environnement de développement du projet a utilisé Python 3.12.16).
- PostgreSQL installé et démarré.
- Le dataset `Projet7.xlsx`.
- Un environnement virtuel Python recommandé.

## 5. Installation

### 5.1. Cloner ou copier le projet

Placez le dossier du projet dans votre répertoire de travail, puis ouvrez Anaconda Prompt ou un terminal à sa racine.

### 5.2. Activer l'environnement Conda

Le développement de ce projet a été réalisé avec **Anaconda**, dans un environnement Conda nommé `online_retail_bi` (Python 3.12.16).

Si cet environnement existe déjà :

```bash
conda activate online_retail_bi
```

Pour recréer un environnement équivalent sur une autre machine :

```bash
conda create -n online_retail_bi python=3.12.16
conda activate online_retail_bi
```

### 5.3. Installer les dépendances

Une fois l'environnement Conda activé, depuis la racine du projet :

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 6. Configuration de PostgreSQL

1. Démarrer le service PostgreSQL.
2. Créer une base de données, par exemple `OnlineRetailDW_Test` pour les essais.
3. Exécuter le script SQL de création du schéma (`database/schema.sql`) dans cette base.
4. Vérifier que les tables suivantes existent :
   - `dim_date`
   - `dim_produit`
   - `dim_client`
   - `dim_pays`
   - `fact_ventes`

L'application Streamlit demande les paramètres de connexion dans la barre latérale :
- Host ;
- Port ;
- Database ;
- Username ;
- Password.

Les scripts ETL `03_etl.py` et `04_fact_loading.py` lisent les variables d'environnement suivantes :

| Variable | Valeur par défaut |
|---|---|
| `ONLINE_RETAIL_DB_HOST` | `localhost` |
| `ONLINE_RETAIL_DB_PORT` | `5432` |
| `ONLINE_RETAIL_DB` | `OnlineRetailDW` |
| `ONLINE_RETAIL_DB_USER` | `postgres` |
| `ONLINE_RETAIL_DB_PASSWORD` | vide |

L'application transmet ces paramètres aux scripts ETL lors de leur exécution. Ne mettez pas votre mot de passe PostgreSQL directement dans le code ou dans le dépôt.

**Important :** dans la version actuelle de l'application, l'exécution ETL est volontairement autorisée uniquement lorsque la base sélectionnée est `OnlineRetailDW_Test` et que les tables du Data Warehouse sont vides. Cette vérification protège les données déjà chargées. Pour relancer un chargement de test, utilisez une base de test vide et recréez son schéma si nécessaire. Ne lancez pas l'ETL sur la base contenant les données à préserver.

## 7. Préparation des données et exécution de l'ETL

Le dataset source attendu est :

```text
data/raw/Projet7.xlsx
```

L'application permet de téléverser le fichier Excel, d'afficher un aperçu et de lancer le pipeline ETL.

Ordre d'exécution :

1. `01_data_exploration.py` : exploration du dataset.
2. `02_data_cleaning.py` : nettoyage et génération de `data/processed/online_retail_clean.csv`.
3. `03_etl.py` : chargement des dimensions.
4. `04_fact_loading.py` : chargement de la table de faits.

Le chargement de la table de faits est effectué par lots. Le script vérifie également que la table de faits n'est pas déjà remplie afin d'éviter un chargement en double.

## 8. Lancer l'application Streamlit

Depuis la racine du projet, avec l'environnement virtuel activé :

```bash
streamlit run app/app.py
```

L'application propose les modules suivants :

- **ETL Automation** : téléversement, aperçu du dataset, pré-vérification du Data Warehouse, exécution ETL et affichage des logs.
- **Sales Dashboard** : indicateurs clés, filtres, graphiques, aperçu et export CSV.
- **OLAP Analysis** : sélection des mesures, dimensions et opérations OLAP disponibles dans l'interface.
- **ML Prediction** : entraînement et évaluation du modèle, visualisation des prédictions et export du forecast.

## 9. Analyses OLAP avec Atoti

Le notebook se trouve dans :

```text
olap/05_olap_analysis.ipynb
```

Ouvrez-le avec JupyterLab ou Jupyter Notebook après avoir installé les dépendances. Il construit le cube Atoti à partir des données du Data Warehouse et permet d'étudier notamment :

- Roll-up ;
- Drill-down ;
- Slice ;
- Dice ;
- les ventes par période, produit et pays.

L'interface OLAP de Streamlit et le notebook Atoti sont deux composants distincts : le notebook utilise Atoti, tandis que certaines analyses de l'interface sont calculées à partir des données chargées dans l'application.

## 10. Module Machine Learning

Le module bonus utilise `RandomForestRegressor` pour prévoir les ventes quotidiennes à partir des données historiques et de variables temporelles / décalées (lags).

Les résultats affichés comprennent notamment :
- MAE (Mean Absolute Error) ;
- RMSE (Root Mean Squared Error) ;
- visualisation des valeurs réelles et prédites ;
- prévisions sur l'horizon configuré dans l'application ;
- export des prévisions en CSV.

Les prévisions sont des estimations et doivent être interprétées en tenant compte des limites du dataset et des erreurs de validation.

## 11. Vérifications réalisées

Sur la base de test `OnlineRetailDW_Test`, le pipeline ETL a été exécuté avec succès. Les volumes chargés lors de cette exécution étaient :

| Table | Nombre de lignes |
|---|---:|
| `dim_date` | 305 |
| `dim_produit` | 4 070 |
| `dim_client` | 4 373 |
| `dim_pays` | 38 |
| `fact_ventes` | 536 641 |

Une vérification des relations entre la table de faits et les dimensions a également été effectuée.

## 12. Remarques

- Le dataset Online Retail est un jeu de données historique de ventes au Royaume-Uni ; les montants d'origine sont exprimés en **GBP (£)**. Ne pas présenter les montants en TND sans conversion explicite et documentée.
- Les transactions annulées et les retours sont conservés dans le Data Warehouse et identifiés par des indicateurs. Leur inclusion dans les indicateurs dépend des filtres choisis.
- Les identifiants et mots de passe de base de données doivent être configurés localement et ne doivent pas être publiés dans le dépôt.
- Le fichier Excel source et les exports volumineux peuvent être exclus du ZIP si la taille du livrable est limitée ; préciser alors comment obtenir et placer le dataset.

## 13. Auteur et contexte académique

Projet académique de Business Intelligence – Online Retail.
