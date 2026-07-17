-- =====================================================================
-- Pharma Patient Therapy Adherence & Persistency Analytics
-- 01_schema.sql  -- Database & table definitions (MySQL 8.0+)
-- =====================================================================

DROP DATABASE IF EXISTS patient_adherence;
CREATE DATABASE patient_adherence CHARACTER SET utf8mb4;
USE patient_adherence;

-- ---------------------------------------------------------------------
-- Reference: Physicians
-- ---------------------------------------------------------------------
CREATE TABLE physicians (
    physician_id            VARCHAR(15)  PRIMARY KEY,
    specialty                VARCHAR(50)  NOT NULL,
    region                    VARCHAR(20)  NOT NULL,
    years_experience          INT          NOT NULL,
    digital_engagement_score  DECIMAL(4,2) NOT NULL   -- 0-1, use of e-prescribing/portals
);

-- ---------------------------------------------------------------------
-- Reference: Pharmacies
-- ---------------------------------------------------------------------
CREATE TABLE pharmacies (
    pharmacy_id   VARCHAR(15) PRIMARY KEY,
    pharmacy_type VARCHAR(30) NOT NULL,
    region        VARCHAR(20) NOT NULL
);

-- ---------------------------------------------------------------------
-- Patients
-- ---------------------------------------------------------------------
CREATE TABLE patients (
    patient_id              VARCHAR(15)  PRIMARY KEY,
    age                      INT          NOT NULL,
    gender                    CHAR(1)      NOT NULL,
    region                    VARCHAR(20)  NOT NULL,
    insurance_type            VARCHAR(25)  NOT NULL,
    therapy_area              VARCHAR(30)  NOT NULL,
    physician_id              VARCHAR(15),
    pharmacy_id                VARCHAR(15),
    enrollment_date             DATE         NOT NULL,
    comorbidity_count            INT          NOT NULL,
    distance_to_pharmacy_km       DECIMAL(6,1) NOT NULL,
    CONSTRAINT fk_patients_physician FOREIGN KEY (physician_id) REFERENCES physicians(physician_id),
    CONSTRAINT fk_patients_pharmacy  FOREIGN KEY (pharmacy_id)  REFERENCES pharmacies(pharmacy_id)
);

-- ---------------------------------------------------------------------
-- Prescriptions (one active therapy record per patient in this dataset)
-- ---------------------------------------------------------------------
CREATE TABLE prescriptions (
    prescription_id       VARCHAR(15) PRIMARY KEY,
    patient_id             VARCHAR(15) NOT NULL,
    drug_name                VARCHAR(50) NOT NULL,
    therapy_area              VARCHAR(30) NOT NULL,
    days_supply_per_fill        INT         NOT NULL,
    start_date                   DATE        NOT NULL,
    expected_annual_fills         INT         NOT NULL,
    CONSTRAINT fk_presc_patient FOREIGN KEY (patient_id) REFERENCES patients(patient_id)
);

-- ---------------------------------------------------------------------
-- Refills (fact table: one row per fill event)
-- ---------------------------------------------------------------------
CREATE TABLE refills (
    refill_id           VARCHAR(15) PRIMARY KEY,
    prescription_id       VARCHAR(15) NOT NULL,
    patient_id              VARCHAR(15) NOT NULL,
    pharmacy_id               VARCHAR(15) NOT NULL,
    fill_number                 INT         NOT NULL,
    fill_date                     DATE        NOT NULL,
    days_supply                    INT         NOT NULL,
    gap_days_since_due               INT         NOT NULL,
    CONSTRAINT fk_refills_prescription FOREIGN KEY (prescription_id) REFERENCES prescriptions(prescription_id),
    CONSTRAINT fk_refills_patient      FOREIGN KEY (patient_id)      REFERENCES patients(patient_id),
    CONSTRAINT fk_refills_pharmacy     FOREIGN KEY (pharmacy_id)     REFERENCES pharmacies(pharmacy_id)
);

CREATE INDEX idx_refills_patient   ON refills(patient_id);
CREATE INDEX idx_refills_filldate  ON refills(fill_date);
CREATE INDEX idx_patients_therapy  ON patients(therapy_area);
CREATE INDEX idx_patients_insurance ON patients(insurance_type);
