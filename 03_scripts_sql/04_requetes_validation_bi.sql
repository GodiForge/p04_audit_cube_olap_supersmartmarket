-- =====================================================================
-- REQUÊTE 1 : Validation de l'anomalie BI — CA total pour le 14 août 2024
-- Résultat attendu : 284243.88 €
-- =====================================================================
SELECT
    SUM(p.prix) AS chiffre_affaires_14_aout
FROM ventes v
INNER JOIN produits p ON v.ean = p.ean
INNER JOIN calendrier c ON v.date_achat = c."date"
WHERE c.date_fr = '14/08/2024';

-- =====================================================================
-- REQUÊTE 2 : Chiffre d'affaires par client — Top 10 des clients
-- =====================================================================
SELECT
    c.customer_id,
    SUM(p.prix) AS chiffre_affaires_total
FROM ventes v
INNER JOIN produits p ON v.ean = p.ean
INNER JOIN clients c ON v.customer_id = c.customer_id
GROUP BY c.customer_id
ORDER BY chiffre_affaires_total DESC
LIMIT 10;

-- =====================================================================
-- REQUÊTE 3 : Chiffre d'affaires encaissé par employé et part (%)
-- =====================================================================
SELECT
    e.employe AS nom_employe,
    SUM(p.prix) AS chiffre_affaires_encaisse,
    ROUND((SUM(p.prix) / SUM(SUM(p.prix)) OVER ()) * 100, 2) AS part_pourcentage
FROM ventes v
INNER JOIN produits p ON v.ean = p.ean
INNER JOIN employes e ON v.id_employe = e.id_employe
GROUP BY e.id_employe, e.employe
ORDER BY chiffre_affaires_encaisse DESC;

