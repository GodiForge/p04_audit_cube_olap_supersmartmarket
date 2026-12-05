-- =====================================================================
-- 1. Vue globale de reporting pour Power BI (dénormalisation sécurisée)
-- Utilise le prix unitaire figé dans ventes (avec repli sur produits.prix)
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
    COALESCE(v.prix_unitaire, p.prix) AS montant_vente
FROM ventes v
INNER JOIN calendrier c ON v.date_achat = c."date"
INNER JOIN produits p ON v.ean = p.ean
INNER JOIN clients cl ON v.customer_id = cl.customer_id
INNER JOIN employes e ON v.id_employe = e.id_employe;

-- =====================================================================
-- 2. Vue d'audit de complétude (croisement quotidien Logs vs Ventes)
-- =====================================================================
CREATE OR REPLACE VIEW vue_audit_completude AS
WITH logs_par_jour AS (
    SELECT
        l."date",
        COUNT(*) AS total_insertions_logs
    FROM logs l
    WHERE l.table_insert = 'Ventes'
      AND l.action = 'INSERT'
      AND l.champs = 'EAN'
    GROUP BY l."date"
),
ventes_par_jour AS (
    SELECT
        v.date_achat AS "date",
        COUNT(*) AS total_ventes_en_base
    FROM ventes v
    GROUP BY v.date_achat
)
SELECT
    c.date_fr AS date_analyse,
    COALESCE(lp.total_insertions_logs, 0) AS total_insertions_logs,
    COALESCE(vp.total_ventes_en_base, 0) AS total_ventes_en_base,
    COALESCE(lp.total_insertions_logs, 0) - COALESCE(vp.total_ventes_en_base, 0) AS ecart_lignes
FROM calendrier c
LEFT JOIN logs_par_jour lp ON lp."date" = c."date"
LEFT JOIN ventes_par_jour vp ON vp."date" = c."date"
WHERE (
    CASE
        WHEN EXTRACT(YEAR FROM c.jour) = 1900 THEN MAKE_DATE(c.annee, c.mois, EXTRACT(DAY FROM c.jour)::INTEGER)
        ELSE c.jour
    END
) <= CURRENT_DATE
ORDER BY c."date" DESC;

-- =====================================================================
-- 3. Contrôle de complétude sur les 14 et 15 août 2024
-- Résultat attendu : écart de 1379 / -1379 entre les logs et les ventes
-- =====================================================================
SELECT *
FROM vue_audit_completude
WHERE date_analyse IN ('14/08/2024', '15/08/2024');
