-- Étape préalable : création de la base de données vierge (à exécuter sur la base postgres)
-- CREATE DATABASE supersmartmarket;

-- Suppression des tables existantes
DROP TABLE IF EXISTS ventes, clients, produits, employes, calendrier CASCADE;

CREATE TABLE calendrier (
    "date" INTEGER PRIMARY KEY,     -- Clé numérique Excel (ex: 45518)
    annee INTEGER,
    mois INTEGER,
    jour DATE,                      -- La vraie date formatée
    mois_nom VARCHAR(50),
    annee_mois VARCHAR(20),
    jour_semaine VARCHAR(20),
    trimestre VARCHAR(20)
);

CREATE TABLE employes (
    id_employe VARCHAR(50) PRIMARY KEY,
    employe VARCHAR(150),
    prenom VARCHAR(100),
    nom VARCHAR(100),
    date_debut INTEGER REFERENCES calendrier("date"), -- Jointure Calendrier
    hash_mdp VARCHAR(255),
    mail VARCHAR(150)
);

CREATE TABLE produits (
    ean BIGINT PRIMARY KEY,
    categorie VARCHAR(100),
    rayon VARCHAR(100),
    libelle_produit VARCHAR(255),
    prix NUMERIC(10,2)
);

CREATE TABLE clients (
    customer_id VARCHAR(50) PRIMARY KEY,
    date_inscription DATE
);

CREATE TABLE ventes (
    id_bdd VARCHAR(50) PRIMARY KEY,
    customer_id VARCHAR(50) REFERENCES clients(customer_id),
    id_employe VARCHAR(50) REFERENCES employes(id_employe),
    ean BIGINT REFERENCES produits(ean),
    date_achat INTEGER REFERENCES calendrier("date"), -- Jointure Calendrier
    id_ticket VARCHAR(50)
);

