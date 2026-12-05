-- =====================================================================
-- 1. Sécurisation du référentiel employés (Contrainte NOT NULL)
-- =====================================================================
ALTER TABLE employes
ALTER COLUMN employe SET NOT NULL;

-- =====================================================================
-- 2. Restructuration de la table ventes : ajout et reprise de prix_unitaire
-- =====================================================================
ALTER TABLE ventes
ADD COLUMN IF NOT EXISTS prix_unitaire NUMERIC(10,2);

-- Reprise de l'historique existant uniquement pour les lignes non encore figées
UPDATE ventes v
SET prix_unitaire = p.prix
FROM produits p
WHERE v.ean = p.ean
  AND v.prix_unitaire IS NULL;

ALTER TABLE ventes
ALTER COLUMN prix_unitaire SET NOT NULL;

-- =====================================================================
-- 3. Automatisation : fonction PL/pgSQL et Trigger trg_figer_prix
-- Fige le prix unitaire à l'insertion et protège les mises à jour
-- =====================================================================
DROP FUNCTION IF EXISTS set_prix_unitaire();

CREATE OR REPLACE FUNCTION set_prix_vente()
RETURNS TRIGGER AS $$
BEGIN
    -- À l'insertion ou lors d'un changement de produit (EAN), fige le prix catalogue courant
    IF TG_OP = 'INSERT' OR NEW.ean IS DISTINCT FROM OLD.ean THEN
        SELECT prix INTO NEW.prix_unitaire
        FROM produits
        WHERE ean = NEW.ean;
    ELSIF NEW.prix_unitaire IS NULL THEN
        -- Empêche d'effacer accidentellement un prix déjà figé lors d'un UPDATE
        NEW.prix_unitaire := OLD.prix_unitaire;
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_figer_prix ON ventes;

CREATE TRIGGER trg_figer_prix
BEFORE INSERT OR UPDATE OF ean, prix_unitaire ON ventes
FOR EACH ROW
EXECUTE FUNCTION set_prix_vente();
