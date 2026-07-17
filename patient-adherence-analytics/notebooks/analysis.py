"""
analysis.py
------------
Python analysis layer for the Patient Therapy Adherence & Persistency
project. This is pure EDA + business reporting (no machine learning) -
it computes the same metrics as the MySQL queries in
sql/03_analysis_queries.sql, turns them into charts, and produces a
polished, multi-tab Excel workbook that a client stakeholder could open
directly - the kind of "custom solutioning" a Decision Analytics
Associate hands off after the SQL/analysis work is done.

Run with:
    python notebooks/analysis.py

Outputs:
    visuals/*.png                                  -> 6 chart images
    reports/Patient_Adherence_Dashboard.xlsx        -> client-ready workbook
    data/patient_adherence_scored.csv               -> patient-level table
"""

import os
import pandas as pd
import matplotlib.pyplot as plt

BASE = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE, "..", "data")
VIS_DIR = os.path.join(BASE, "..", "visuals")
REPORT_DIR = os.path.join(BASE, "..", "reports")
os.makedirs(VIS_DIR, exist_ok=True)
os.makedirs(REPORT_DIR, exist_ok=True)

plt.rcParams["figure.dpi"] = 110
plt.style.use("seaborn-v0_8-whitegrid")


# ---------------------------------------------------------------------
# 1. Load
# ---------------------------------------------------------------------
def load_data():
    patients = pd.read_csv(os.path.join(DATA_DIR, "patients.csv"), parse_dates=["enrollment_date"])
    physicians = pd.read_csv(os.path.join(DATA_DIR, "physicians.csv"))
    pharmacies = pd.read_csv(os.path.join(DATA_DIR, "pharmacies.csv"))
    prescriptions = pd.read_csv(os.path.join(DATA_DIR, "prescriptions.csv"), parse_dates=["start_date"])
    refills = pd.read_csv(os.path.join(DATA_DIR, "refills.csv"), parse_dates=["fill_date"])
    return patients, physicians, pharmacies, prescriptions, refills

    # ------------------------------------------------------------------
    # To read from MySQL instead of CSVs, install pymysql/sqlalchemy and:
    #
    # from sqlalchemy import create_engine
    # engine = create_engine("mysql+pymysql://user:password@localhost/patient_adherence")
    # patients = pd.read_sql("SELECT * FROM patients", engine)
    # refills = pd.read_sql("SELECT * FROM refills", engine)
    # etc.
    # ------------------------------------------------------------------


# ---------------------------------------------------------------------
# 2. Core metrics: PDC (adherence) + discontinuation flag per patient
#    (mirrors sql/03_analysis_queries.sql Q1 & Q3)
# ---------------------------------------------------------------------
def compute_metrics(patients, refills, prescriptions):
    study_end = refills["fill_date"].max()

    grp = refills.groupby("patient_id").agg(
        last_fill_date=("fill_date", "max"),
        first_fill_date=("fill_date", "min"),
        total_fills=("fill_number", "max"),
        total_days_supplied=("days_supply", "sum"),
        avg_gap_days=("gap_days_since_due", "mean"),
        late_refill_count=("gap_days_since_due", lambda s: (s > 10).sum()),
    ).reset_index()

    grp["window_days"] = (grp["last_fill_date"] - grp["first_fill_date"]).dt.days + \
        (grp["total_days_supplied"] / grp["total_fills"])
    grp["pdc"] = (grp["total_days_supplied"] / grp["window_days"]).clip(upper=1.0).round(2)
    grp["adherent"] = grp["pdc"] >= 0.80

    grp["days_since_last_fill"] = (study_end - grp["last_fill_date"]).dt.days
    grp["discontinued"] = grp["days_since_last_fill"] > 60

    df = patients.merge(grp, on="patient_id", how="left")
    df = df.merge(
        prescriptions[["patient_id", "drug_name", "days_supply_per_fill"]],
        on="patient_id", how="left"
    )
    return df


# ---------------------------------------------------------------------
# 3. Charts
# ---------------------------------------------------------------------
def make_visuals(df, physicians):
    charts = {}

    # 1. Discontinuation rate by therapy area
    fig, ax = plt.subplots(figsize=(7, 4.5))
    rate = (df.groupby("therapy_area")["discontinued"].mean() * 100).sort_values(ascending=False)
    rate.plot(kind="bar", ax=ax, color="#D9534F")
    ax.set_ylabel("Discontinuation rate (%)")
    ax.set_title("Discontinuation Rate by Therapy Area")
    ax.set_xlabel("")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    path = os.path.join(VIS_DIR, "01_discontinuation_by_therapy_area.png")
    fig.savefig(path); plt.close(fig)
    charts["by_therapy_area"] = rate

    # 2. Discontinuation by insurance type
    fig, ax = plt.subplots(figsize=(7, 4.5))
    rate2 = (df.groupby("insurance_type")["discontinued"].mean() * 100).sort_values(ascending=False)
    rate2.plot(kind="bar", ax=ax, color="#F0AD4E")
    ax.set_ylabel("Discontinuation rate (%)")
    ax.set_title("Discontinuation Rate by Insurance Type")
    ax.set_xlabel("")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    fig.savefig(os.path.join(VIS_DIR, "02_discontinuation_by_insurance.png")); plt.close(fig)
    charts["by_insurance"] = rate2

    # 3. PDC distribution
    fig, ax = plt.subplots(figsize=(7, 4.5))
    df["pdc"].dropna().plot(kind="hist", bins=25, ax=ax, color="#5BC0DE", edgecolor="white")
    ax.axvline(0.80, color="black", linestyle="--", label="Adherence threshold (0.80)")
    ax.set_xlabel("Proportion of Days Covered (PDC)")
    ax.set_title("Distribution of Patient Adherence (PDC)")
    ax.legend()
    plt.tight_layout()
    fig.savefig(os.path.join(VIS_DIR, "03_pdc_distribution.png")); plt.close(fig)

    # 4. Days-supply strategy vs persistency
    fig, ax = plt.subplots(figsize=(6, 4.5))
    rate3 = (100 - df.groupby("days_supply_per_fill")["discontinued"].mean() * 100)
    rate3.plot(kind="bar", ax=ax, color="#5CB85C")
    ax.set_ylabel("Persistency rate (%)")
    ax.set_xlabel("Days supply per fill")
    ax.set_title("Persistency Rate: 30-day vs 90-day Supply")
    plt.xticks(rotation=0)
    plt.tight_layout()
    fig.savefig(os.path.join(VIS_DIR, "04_dayssupply_vs_persistency.png")); plt.close(fig)
    charts["by_days_supply"] = rate3

    # 5. Physician digital engagement vs persistency (binned)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    merged = df.merge(physicians, on="physician_id", how="left")
    merged["engagement_bucket"] = pd.cut(merged["digital_engagement_score"], bins=5)
    rate4 = 100 - merged.groupby("engagement_bucket", observed=True)["discontinued"].mean() * 100
    rate4.plot(kind="bar", ax=ax, color="#337AB7")
    ax.set_ylabel("Persistency rate (%)")
    ax.set_xlabel("Physician digital engagement score (binned)")
    ax.set_title("Physician Digital Engagement vs. Patient Persistency")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    fig.savefig(os.path.join(VIS_DIR, "05_physician_engagement_vs_persistency.png")); plt.close(fig)

    # 6. Late-refill trend by fill number (leading indicator)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    refills = pd.read_csv(os.path.join(DATA_DIR, "refills.csv"))
    trend = refills[refills["fill_number"].between(1, 8)].groupby("fill_number")["gap_days_since_due"].mean()
    trend.plot(kind="line", marker="o", ax=ax, color="#9467BD")
    ax.set_ylabel("Avg gap-days since due")
    ax.set_xlabel("Fill number")
    ax.set_title("Refill Gap Trend Across the Therapy Journey")
    plt.tight_layout()
    fig.savefig(os.path.join(VIS_DIR, "06_refill_gap_trend.png")); plt.close(fig)
    charts["gap_trend"] = trend

    print(f"Saved 6 visuals to {VIS_DIR}")
    return charts


# ---------------------------------------------------------------------
# 4. Client-ready Excel workbook (multi-tab: patient data + summary
#    pivot-style tables). This is the "hand it to the client" deliverable.
# ---------------------------------------------------------------------
def build_excel_workbook(df, charts):
    out_path = os.path.join(REPORT_DIR, "Patient_Adherence_Dashboard.xlsx")

    summary_therapy = df.groupby("therapy_area").agg(
        patients=("patient_id", "count"),
        discontinuation_rate_pct=("discontinued", lambda s: round(s.mean() * 100, 1)),
        avg_pdc=("pdc", lambda s: round(s.mean(), 2)),
    ).sort_values("discontinuation_rate_pct", ascending=False).reset_index()

    summary_insurance = df.groupby("insurance_type").agg(
        patients=("patient_id", "count"),
        discontinuation_rate_pct=("discontinued", lambda s: round(s.mean() * 100, 1)),
        avg_distance_km=("distance_to_pharmacy_km", lambda s: round(s.mean(), 1)),
    ).sort_values("discontinuation_rate_pct", ascending=False).reset_index()

    summary_dayssupply = df.groupby("days_supply_per_fill").agg(
        patients=("patient_id", "count"),
        persistency_rate_pct=("discontinued", lambda s: round((1 - s.mean()) * 100, 1)),
    ).reset_index()

    watchlist = df[(df["late_refill_count"] >= 2) & (~df["discontinued"])][
        ["patient_id", "therapy_area", "insurance_type", "region",
         "late_refill_count", "days_since_last_fill", "pdc"]
    ].sort_values(["late_refill_count", "days_since_last_fill"], ascending=False)

    patient_export_cols = [
        "patient_id", "age", "gender", "region", "insurance_type", "therapy_area",
        "drug_name", "days_supply_per_fill", "physician_id", "pharmacy_id",
        "comorbidity_count", "distance_to_pharmacy_km", "total_fills", "pdc",
        "adherent", "late_refill_count", "days_since_last_fill", "discontinued",
    ]

    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        overview = pd.DataFrame({
            "Metric": [
                "Total patients", "Overall discontinuation rate",
                "Overall adherence rate (PDC >= 0.80)", "Avg PDC",
                "Patients on 90-day supply", "High-risk watchlist size",
            ],
            "Value": [
                len(df),
                f"{df['discontinued'].mean()*100:.1f}%",
                f"{df['adherent'].mean()*100:.1f}%",
                f"{df['pdc'].mean():.2f}",
                int((df['days_supply_per_fill'] == 90).sum()),
                len(watchlist),
            ],
        })
        overview.to_excel(writer, sheet_name="Overview", index=False)
        summary_therapy.to_excel(writer, sheet_name="By Therapy Area", index=False)
        summary_insurance.to_excel(writer, sheet_name="By Insurance Type", index=False)
        summary_dayssupply.to_excel(writer, sheet_name="By Days Supply", index=False)
        watchlist.to_excel(writer, sheet_name="High-Risk Watchlist", index=False)
        df[patient_export_cols].to_excel(writer, sheet_name="Patient-Level Data", index=False)

    print(f"Saved client-ready workbook to {out_path}")
    return out_path


if __name__ == "__main__":
    patients, physicians, pharmacies, prescriptions, refills = load_data()
    df = compute_metrics(patients, refills, prescriptions)

    print("=== Summary ===")
    print(f"Total patients:                    {len(df):,}")
    print(f"Overall discontinuation rate:       {df['discontinued'].mean()*100:.1f}%")
    print(f"Overall adherence rate (PDC>=0.80): {df['adherent'].mean()*100:.1f}%")

    charts = make_visuals(df, physicians)
    build_excel_workbook(df, charts)

    df.to_csv(os.path.join(DATA_DIR, "patient_adherence_scored.csv"), index=False)
    print(f"\nSaved scored patient table to {DATA_DIR}/patient_adherence_scored.csv")
