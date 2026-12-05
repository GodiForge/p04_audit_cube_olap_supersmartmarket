-- =====================================================================
-- 1. Vue globale de reporting pour Power BI (dénormalisation sécurisée)
-- =====================================================================
CREATE OR REPLACE VIEW vue_analyse_ventes AS
SELECT
    v.id_bdd AS identifiant_vente,
    c.date_fr AS date_achat,
    c.mois_nom AS mois,
    p.libelle_produit,
    p.rayon,
    cl.customer_id AS client,
    e.employe AS vendeur,
    p.prix AS montant_vente -- Ou v.prix_unitaire pour utiliser la valeur figée par le Trigger
FROM ventes v
INNER JOIN calendrier c ON v.date_achat = c."date"
INNER JOIN produits p ON v.ean = p.ean
INNER JOIN clients cl ON v.customer_id = cl.customer_id
INNER JOIN employes e ON v.id_employe = e.id_employe;

-- =====================================================================
-- 2. Vue d'audit de complétude (croisement quotidien Logs vs Ventes)
-- =====================================================================
CREATE OR REPLACE VIEW vue_audit_completude AS
SELECT
    c.date_fr AS date_analyse,
    (SELECT COUNT(*) FROM logs l WHERE l."date" = c."date" AND l.table_insert = 'Ventes' AND l.action = 'INSERT' AND l.champs = 'EAN') AS total_insertions_logs,
    (SELECT COUNT(*) FROM ventes v WHERE v.date_achat = c."date") AS total_ventes_en_base,
    (SELECT COUNT(*) FROM logs l WHERE l."date" = c."date" AND l.table_insert = 'Ventes' AND l.action = 'INSERT' AND l.champs = 'EAN') -
    (SELECT COUNT(*) FROM ventes v WHERE v.date_achat = c."date") AS ecart_lignes
FROM calendrier c
WHERE c.jour <= CURRENT_DATE
ORDER BY c."date" DESC;

-- =====================================================================
-- 3. Contrôle de complétude sur les 14 et 15 août 2024
-- Résultat attendu : écart de 1379 / -1379 entre les logs et les ventes
-- =====================================================================
SELECT *
FROM vue_audit_completude
WHERE date_analyse IN ('14/08/2024', '15/08/2024');

