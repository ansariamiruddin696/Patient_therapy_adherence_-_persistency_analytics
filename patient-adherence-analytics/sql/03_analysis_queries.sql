-- =====================================================================
-- Pharma Patient Therapy Adherence & Persistency Analytics
-- 03_analysis_queries.sql
--
-- These queries answer the core business questions a pharma brand /
-- market-access team would ask a Decision Analytics team. Each query is
-- self-contained and commented with the business question it answers.
-- =====================================================================

USE patient_adherence;

-- ---------------------------------------------------------------------
-- Q1. Overall persistency: how many patients are still "active" (refilled
--     within the last 60 days of the study window) vs. "discontinued"?
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT patient_id, MAX(fill_date) AS last_fill_date, MAX(fill_number) AS total_fills
    FROM refills
    GROUP BY patient_id
),
study_end AS (
    SELECT MAX(fill_date) AS max_date FROM refills
)
SELECT
    CASE
        WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) <= 60
            THEN 'Active'
        ELSE 'Discontinued'
    END AS persistency_status,
    COUNT(*) AS patient_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_patients
FROM last_refill lr
GROUP BY persistency_status;


-- ---------------------------------------------------------------------
-- Q2. Discontinuation rate by therapy area -- where should the client
--     prioritize adherence-support investment first?
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT patient_id, MAX(fill_date) AS last_fill_date
    FROM refills
    GROUP BY patient_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills),
flagged AS (
    SELECT
        p.patient_id,
        p.therapy_area,
        CASE WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) > 60
             THEN 1 ELSE 0 END AS discontinued
    FROM patients p
    JOIN last_refill lr ON lr.patient_id = p.patient_id
)
SELECT
    therapy_area,
    COUNT(*) AS total_patients,
    SUM(discontinued) AS discontinued_patients,
    ROUND(SUM(discontinued) * 100.0 / COUNT(*), 1) AS discontinuation_rate_pct
FROM flagged
GROUP BY therapy_area
ORDER BY discontinuation_rate_pct DESC;


-- ---------------------------------------------------------------------
-- Q3. Proportion of Days Covered (PDC) per patient -- the industry-
--     standard adherence metric. PDC = days covered by fills / days in
--     observation window. PDC >= 0.80 is generally considered "adherent".
-- ---------------------------------------------------------------------
WITH patient_supply AS (
    SELECT
        r.patient_id,
        SUM(r.days_supply) AS total_days_supplied,
        DATEDIFF(MAX(r.fill_date), MIN(r.fill_date)) + r.days_supply AS window_days
    FROM refills r
    GROUP BY r.patient_id, r.days_supply
)
SELECT
    patient_id,
    total_days_supplied,
    window_days,
    ROUND(LEAST(total_days_supplied / NULLIF(window_days, 0), 1.0), 2) AS pdc,
    CASE WHEN total_days_supplied / NULLIF(window_days, 0) >= 0.80
         THEN 'Adherent' ELSE 'Non-Adherent' END AS adherence_flag
FROM patient_supply
ORDER BY pdc ASC
LIMIT 50;


-- ---------------------------------------------------------------------
-- Q4. Insurance type vs. discontinuation -- is access/affordability
--     driving dropout? (Key market-access storyline.)
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT patient_id, MAX(fill_date) AS last_fill_date FROM refills GROUP BY patient_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills)
SELECT
    p.insurance_type,
    COUNT(*) AS total_patients,
    SUM(CASE WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) > 60
             THEN 1 ELSE 0 END) AS discontinued_patients,
    ROUND(SUM(CASE WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) > 60
             THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS discontinuation_rate_pct,
    ROUND(AVG(p.distance_to_pharmacy_km), 1) AS avg_distance_km
FROM patients p
JOIN last_refill lr ON lr.patient_id = p.patient_id
GROUP BY p.insurance_type
ORDER BY discontinuation_rate_pct DESC;


-- ---------------------------------------------------------------------
-- Q5. Physician-level persistency -- which physicians' patients persist
--     best, and does digital engagement correlate with better outcomes?
--     (Useful for field-force / medical-affairs targeting.)
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT patient_id, MAX(fill_date) AS last_fill_date FROM refills GROUP BY patient_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills)
SELECT
    ph.physician_id,
    ph.specialty,
    ph.digital_engagement_score,
    COUNT(p.patient_id) AS patients_managed,
    ROUND(SUM(CASE WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) <= 60
             THEN 1 ELSE 0 END) * 100.0 / COUNT(p.patient_id), 1) AS persistency_rate_pct
FROM physicians ph
JOIN patients p ON p.physician_id = ph.physician_id
JOIN last_refill lr ON lr.patient_id = p.patient_id
GROUP BY ph.physician_id, ph.specialty, ph.digital_engagement_score
HAVING patients_managed >= 5
ORDER BY persistency_rate_pct DESC
LIMIT 20;


-- ---------------------------------------------------------------------
-- Q6. Late-refill behavior over time -- a leading indicator of
--     discontinuation risk. Average gap-days by fill number.
--     (Helps design WHEN to trigger a reminder/outreach campaign.)
-- ---------------------------------------------------------------------
SELECT
    fill_number,
    COUNT(*) AS refill_events,
    ROUND(AVG(gap_days_since_due), 1) AS avg_gap_days,
    ROUND(SUM(CASE WHEN gap_days_since_due > 10 THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS pct_late_refills
FROM refills
WHERE fill_number BETWEEN 1 AND 8
GROUP BY fill_number
ORDER BY fill_number;


-- ---------------------------------------------------------------------
-- Q7. Days-supply strategy impact -- does moving patients to 90-day
--     supply improve persistency vs. 30-day supply? (Direct, actionable
--     recommendation for the client's pharmacy/benefit design team.)
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT r.patient_id, MAX(r.fill_date) AS last_fill_date, MAX(r.days_supply) AS days_supply
    FROM refills r GROUP BY r.patient_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills)
SELECT
    days_supply AS days_supply_per_fill,
    COUNT(*) AS total_patients,
    ROUND(SUM(CASE WHEN DATEDIFF((SELECT max_date FROM study_end), last_fill_date) <= 60
             THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS persistency_rate_pct
FROM last_refill
GROUP BY days_supply
ORDER BY days_supply;


-- ---------------------------------------------------------------------
-- Q8. Pharmacy-type effect -- mail-order vs. retail vs. specialty vs.
--     independent -- on persistency.
-- ---------------------------------------------------------------------
WITH last_refill AS (
    SELECT patient_id, pharmacy_id, MAX(fill_date) AS last_fill_date FROM refills GROUP BY patient_id, pharmacy_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills)
SELECT
    ph.pharmacy_type,
    COUNT(*) AS total_patients,
    ROUND(SUM(CASE WHEN DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) <= 60
             THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS persistency_rate_pct
FROM last_refill lr
JOIN pharmacies ph ON ph.pharmacy_id = lr.pharmacy_id
GROUP BY ph.pharmacy_type
ORDER BY persistency_rate_pct DESC;


-- ---------------------------------------------------------------------
-- Q9. High-risk patient watchlist -- patients with 2+ late refills who
--     are still technically "active" -- prioritized outreach list for
--     the patient-support program (this is the client-facing deliverable).
-- ---------------------------------------------------------------------
WITH late_counts AS (
    SELECT patient_id, SUM(CASE WHEN gap_days_since_due > 10 THEN 1 ELSE 0 END) AS late_refill_count
    FROM refills
    GROUP BY patient_id
),
last_refill AS (
    SELECT patient_id, MAX(fill_date) AS last_fill_date FROM refills GROUP BY patient_id
),
study_end AS (SELECT MAX(fill_date) AS max_date FROM refills)
SELECT
    p.patient_id, p.therapy_area, p.insurance_type, p.region,
    lc.late_refill_count,
    DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) AS days_since_last_fill
FROM patients p
JOIN late_counts lc ON lc.patient_id = p.patient_id
JOIN last_refill lr ON lr.patient_id = p.patient_id
WHERE lc.late_refill_count >= 2
  AND DATEDIFF((SELECT max_date FROM study_end), lr.last_fill_date) <= 60
ORDER BY lc.late_refill_count DESC, days_since_last_fill DESC
LIMIT 100;
