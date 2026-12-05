-- 6. Création de la table Logs
DROP TABLE IF EXISTS logs CASCADE;

CREATE TABLE logs (
    id_log SERIAL PRIMARY KEY,
    id_user VARCHAR(100),
    "date" INTEGER REFERENCES calendrier("date"),
    action VARCHAR(50),
    table_insert VARCHAR(50),
    id_ligne VARCHAR(100),
    champs VARCHAR(100),
    detail TEXT
);

-- Import des données du CSV dans la table logs
COPY logs (id_user, "date", action, table_insert, id_ligne, champs, detail)
FROM 'C:/temp/p4_output_csv/logs.csv'
WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');

