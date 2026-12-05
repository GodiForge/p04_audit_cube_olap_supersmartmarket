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

-- Reprise de l'historique existant avec les prix actuels
UPDATE ventes v
SET prix_unitaire = p.prix
FROM produits p
WHERE v.ean = p.ean;

-- =====================================================================
-- 3. Automatisation : fonction PL/pgSQL et Trigger trg_figer_prix
-- Fige le prix unitaire dès l'insertion d'une nouvelle vente
-- =====================================================================
CREATE OR REPLACE FUNCTION set_prix_vente()
RETURNS TRIGGER AS $$
BEGIN
    -- Va chercher le prix actuel dans la table "produits" pour cet EAN
    SELECT prix INTO NEW.prix_unitaire
    FROM produits
    WHERE ean = NEW.ean;

    RETURN NEW; -- Insère la ligne avec le prix trouvé
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_figer_prix ON ventes;

CREATE TRIGGER trg_figer_prix
BEFORE INSERT ON ventes
FOR EACH ROW
EXECUTE FUNCTION set_prix_vente();

