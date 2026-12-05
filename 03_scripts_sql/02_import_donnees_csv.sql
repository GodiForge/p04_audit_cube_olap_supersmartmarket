-- Intégration des fichiers CSV dans PostgreSQL (ordre respectant les clés étrangères)
COPY calendrier FROM 'C:/temp/p4_output_csv/calendrier.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');
COPY employes FROM 'C:/temp/p4_output_csv/employes.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');
COPY produits FROM 'C:/temp/p4_output_csv/produits.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');
COPY clients FROM 'C:/temp/p4_output_csv/clients.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');
COPY ventes FROM 'C:/temp/p4_output_csv/ventes.csv' WITH (FORMAT csv, HEADER true, DELIMITER ',', ENCODING 'utf8');

