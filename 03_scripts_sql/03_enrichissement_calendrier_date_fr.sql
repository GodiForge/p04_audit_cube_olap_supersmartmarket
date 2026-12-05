-- 1. Ajout de la colonne date_fr à la table calendrier
ALTER TABLE calendrier ADD COLUMN IF NOT EXISTS date_fr VARCHAR(15);

-- 2. Génération de la date au format JJ/MM/AAAA
UPDATE calendrier
SET date_fr = TO_CHAR(MAKE_DATE(annee, mois, EXTRACT(DAY FROM jour)::INTEGER), 'DD/MM/YYYY');

