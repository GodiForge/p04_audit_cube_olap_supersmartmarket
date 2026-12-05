-- =====================================================================
-- REQUÊTE 1 : Panorama des modifications dans les logs
-- =====================================================================
SELECT
    l.action,
    l.table_insert AS table_cible,
    c.date_fr AS date_log,
    COUNT(l.id_log) AS nombre_de_modifications
FROM logs l
INNER JOIN calendrier c ON l."date" = c."date"
GROUP BY
    l.action,
    l.table_insert,
    c.date_fr,
    c."date"
ORDER BY
    nombre_de_modifications DESC;

-- =====================================================================
-- REQUÊTE 2 : Croisement logs d'insertion vs date réelle des ventes
-- Met en évidence le décalage de 1 379 ventes (9 057,29 €) insérées le 15/08
-- =====================================================================
SELECT
    l.action,
    l.table_insert AS table_cible,
    c_log.date_fr AS date_insertion_logs,
    c_vente.date_fr AS date_vente,
    COUNT(l.id_log) AS nombre_de_ventes,
    SUM(p.prix) AS montant_total
FROM logs l
INNER JOIN ventes v ON l.id_ligne = v.id_bdd
INNER JOIN calendrier c_log ON l."date" = c_log."date"
INNER JOIN calendrier c_vente ON v.date_achat = c_vente."date"
INNER JOIN produits p ON l.detail = p.ean::VARCHAR
WHERE l.table_insert = 'Ventes'
AND l.action = 'INSERT'
AND l.champs = 'EAN'
GROUP BY
    l.action,
    l.table_insert,
    c_log.date_fr,
    c_log."date",
    c_vente.date_fr,
    c_vente."date"
ORDER BY
    c_log."date" ASC;

-- =====================================================================
-- REQUÊTE 3 : Identification de l'identifiant responsable des insertions
-- Met en évidence le compte technique orphelin (08c8b678f8e6f0caz05880ef4ebba10az)
-- =====================================================================
SELECT
    l.id_user AS identifiant_connexion,
    e.employe AS nom_employe,
    c.date_fr AS date_action,
    COUNT(l.id_log) AS nombre_de_ventes_inserees
FROM logs l
LEFT JOIN employes e ON l.id_user = e.id_employe
INNER JOIN calendrier c ON l."date" = c."date"
WHERE l.table_insert = 'Ventes'
AND l.action = 'INSERT'
AND l.champs = 'EAN'
AND c.date_fr IN ('14/08/2024', '15/08/2024')
GROUP BY
    l.id_user,
    e.employe,
    c.date_fr,
    c."date"
ORDER BY
    c."date" ASC;

