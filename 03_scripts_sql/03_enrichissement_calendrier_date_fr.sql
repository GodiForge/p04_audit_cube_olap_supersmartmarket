-- 1. Assainissement de la colonne jour et annee_mois (corrige l'artefact Excel 1900-01-XX si présent)
UPDATE calendrier
SET
    jour = MAKE_DATE(annee, mois, EXTRACT(DAY FROM jour)::INTEGER),
    annee_mois = TO_CHAR(MAKE_DATE(annee, mois, 1), 'YYYY-MM')
WHERE EXTRACT(YEAR FROM jour) = 1900
   OR annee_mois ~ '^[0-9]+$';

-- 2. Ajout de la colonne date_fr à la table calendrier
ALTER TABLE calendrier ADD COLUMN IF NOT EXISTS date_fr VARCHAR(15);

-- 3. Génération de la date au format JJ/MM/AAAA
UPDATE calendrier
SET date_fr = TO_CHAR(jour, 'DD/MM/YYYY');
