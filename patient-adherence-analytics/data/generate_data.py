"""
generate_data.py
-----------------
Generates a synthetic (but realistic) pharma "patient therapy adherence &
persistency" dataset for the Decision Analytics practice-project.

Domain context
--------------
Pharma / life-sciences companies (ZS's core client base) constantly need to
understand WHY patients stop taking prescribed medication (non-adherence /
discontinuation) so brand teams, medical affairs and market-access teams can
design interventions (refill reminders, co-pay support, physician nudges,
etc.). This is analogous in spirit to a "dormancy" problem (like the Udemy
course-dormancy project) but reframed for healthcare - patients "go dormant"
on their therapy instead of on a course.

Output CSVs (data/):
    physicians.csv
    pharmacies.csv
    patients.csv
    prescriptions.csv
    refills.csv

Re-run this script any time to regenerate a fresh (seeded) dataset.
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta

RNG = np.random.default_rng(42)
N_PATIENTS = 2000
N_PHYSICIANS = 120
N_PHARMACIES = 60
THERAPY_AREAS = ["Diabetes", "Oncology", "Cardiology", "Respiratory", "Immunology"]
DRUGS = {
    "Diabetes": ["MetforMax", "GlucoBalance", "InsuLevel"],
    "Oncology": ["OncoShield", "TumorStop", "CellGuard"],
    "Cardiology": ["CardioSafe", "HeartEase", "PressureDown"],
    "Respiratory": ["BreathFree", "AirClear", "LungRelief"],
    "Immunology": ["ImmunoBoost", "AutoBalance", "InflamStop"],
}
INSURANCE_TYPES = ["Commercial", "Medicare", "Medicaid", "Uninsured/Cash"]
REGIONS = ["Northeast", "South", "Midwest", "West"]

START_DATE = datetime(2024, 1, 1)
STUDY_DAYS = 365  # 1 year observation window


def gen_physicians(n):
    specialties = ["Endocrinology", "Oncology", "Cardiology", "Pulmonology", "Rheumatology", "Primary Care"]
    df = pd.DataFrame({
        "physician_id": [f"PHY{100000+i}" for i in range(n)],
        "specialty": RNG.choice(specialties, n),
        "region": RNG.choice(REGIONS, n),
        "years_experience": RNG.integers(1, 35, n),
        "digital_engagement_score": np.round(RNG.uniform(0, 1, n), 2),  # how often they use e-prescribing/portals
    })
    return df


def gen_pharmacies(n):
    types = ["Retail Chain", "Independent", "Mail-Order", "Specialty"]
    df = pd.DataFrame({
        "pharmacy_id": [f"PHM{200000+i}" for i in range(n)],
        "pharmacy_type": RNG.choice(types, n, p=[0.45, 0.25, 0.2, 0.1]),
        "region": RNG.choice(REGIONS, n),
    })
    return df


def gen_patients(n, physicians, pharmacies):
    ages = RNG.integers(18, 85, n)
    therapy_area = RNG.choice(THERAPY_AREAS, n)
    df = pd.DataFrame({
        "patient_id": [f"PT{300000+i}" for i in range(n)],
        "age": ages,
        "gender": RNG.choice(["M", "F"], n),
        "region": RNG.choice(REGIONS, n),
        "insurance_type": RNG.choice(INSURANCE_TYPES, n, p=[0.5, 0.25, 0.15, 0.10]),
        "therapy_area": therapy_area,
        "physician_id": RNG.choice(physicians["physician_id"], n),
        "pharmacy_id": RNG.choice(pharmacies["pharmacy_id"], n),
        "enrollment_date": [START_DATE + timedelta(days=int(d)) for d in RNG.integers(0, 60, n)],
        "comorbidity_count": RNG.poisson(1.2, n).clip(0, 6),
        "distance_to_pharmacy_km": np.round(RNG.exponential(8, n), 1),
    })
    return df


def gen_prescriptions_and_refills(patients):
    """
    For each patient, simulate a first fill + subsequent refill events across
    a 365-day therapy window. We build in realistic 'risk factors' for
    discontinuation so the analytics layer (SQL + Python) has real signal to
    uncover - this is the heart of the "custom solutioning" storyline.
    """
    presc_rows = []
    refill_rows = []
    refill_id_counter = 1

    for _, p in patients.iterrows():
        drug = RNG.choice(DRUGS[p["therapy_area"]])
        days_supply = int(RNG.choice([30, 30, 30, 90]))  # most 30-day, some 90-day supply
        presc_rows.append({
            "prescription_id": f"RX{p['patient_id'][2:]}",
            "patient_id": p["patient_id"],
            "drug_name": drug,
            "therapy_area": p["therapy_area"],
            "days_supply_per_fill": days_supply,
            "start_date": p["enrollment_date"],
            "expected_annual_fills": int(np.ceil(STUDY_DAYS / days_supply)),
        })

        # --- Base discontinuation risk model (latent, used only to SIMULATE data) ---
        risk = 0.15
        if p["insurance_type"] == "Uninsured/Cash":
            risk += 0.25
        elif p["insurance_type"] == "Medicaid":
            risk += 0.08
        if p["distance_to_pharmacy_km"] > 15:
            risk += 0.12
        if p["comorbidity_count"] >= 3:
            risk += 0.10
        if p["therapy_area"] == "Oncology":
            risk += 0.05
        if days_supply == 90:
            risk -= 0.10  # 90-day supply improves persistency
        phys_engagement = physicians_lookup.loc[p["physician_id"], "digital_engagement_score"]
        risk -= phys_engagement * 0.15
        risk = float(np.clip(risk, 0.03, 0.85))

        # Simulate sequential refill events until discontinuation or study end
        current_day = 0
        fill_num = 1
        last_fill_date = p["enrollment_date"]
        while current_day < STUDY_DAYS:
            # gap before this refill (adherence noise): on-time refill vs delayed
            if fill_num == 1:
                gap = 0
            else:
                # chance of a "late" refill grows with risk
                on_time_prob = 1 - risk
                if RNG.random() < on_time_prob:
                    gap = int(RNG.normal(0, 3))  # near on-time, +/- a few days
                else:
                    gap = int(RNG.uniform(10, 45))  # late refill (adherence gap)
                gap = max(gap, -5)

            fill_date = last_fill_date + timedelta(days=days_supply + gap) if fill_num > 1 else last_fill_date
            days_elapsed = (fill_date - p["enrollment_date"]).days
            if days_elapsed >= STUDY_DAYS:
                break

            refill_rows.append({
                "refill_id": f"RF{refill_id_counter:07d}",
                "prescription_id": f"RX{p['patient_id'][2:]}",
                "patient_id": p["patient_id"],
                "pharmacy_id": p["pharmacy_id"],
                "fill_number": fill_num,
                "fill_date": fill_date.date(),
                "days_supply": days_supply,
                "gap_days_since_due": max(gap, 0),
            })
            refill_id_counter += 1

            # Chance the patient discontinues (stops refilling) after this fill
            if fill_num >= 2 and RNG.random() < risk * 0.5:
                break

            last_fill_date = fill_date
            current_day = days_elapsed
            fill_num += 1

    return pd.DataFrame(presc_rows), pd.DataFrame(refill_rows)


if __name__ == "__main__":
    physicians = gen_physicians(N_PHYSICIANS)
    physicians_lookup = physicians.set_index("physician_id")
    pharmacies = gen_pharmacies(N_PHARMACIES)
    patients = gen_patients(N_PATIENTS, physicians, pharmacies)
    prescriptions, refills = gen_prescriptions_and_refills(patients)

    physicians.to_csv("physicians.csv", index=False)
    pharmacies.to_csv("pharmacies.csv", index=False)
    patients.to_csv("patients.csv", index=False)
    prescriptions.to_csv("prescriptions.csv", index=False)
    refills.to_csv("refills.csv", index=False)

    print("Generated:")
    print(f"  physicians:    {len(physicians):,} rows")
    print(f"  pharmacies:    {len(pharmacies):,} rows")
    print(f"  patients:      {len(patients):,} rows")
    print(f"  prescriptions: {len(prescriptions):,} rows")
    print(f"  refills:       {len(refills):,} rows")
