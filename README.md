# Patient Therapy Adherence & Persistency Analytics 💊📊

**A healthcare/pharma decision-analytics case study — MySQL + Python + Excel**


## 🩺 Business context

Pharma and life-sciences companies invest heavily in patient-support programs, yet a
large share of patients **stop refilling their prescribed medication** well before
their therapy is complete — a phenomenon called **non-persistency / discontinuation**.
Every discontinued patient represents a worse health outcome *and* lost revenue, so
brand, medical-affairs and market-access teams constantly ask analytics teams:

- *How many of our patients are actually persisting on therapy?*
- *Which segments (therapy area, insurance type, region) are dropping off fastest?*
- *Is a lack of affordability/access driving dropout, or is it forgetfulness?*
- *Which physicians and pharmacy channels get the best outcomes — and why?*
- *Who are our highest-risk-but-still-active patients we should reach out to **today**?*

This project simulates a realistic patient-refill dataset and answers exactly these
questions end-to-end — from a normalized **MySQL** schema, through **SQL** analysis
queries, to **Python** EDA/visualization, and finally a polished **Excel** workbook a
client stakeholder could open directly.

*(Conceptually this is the healthcare mirror of a "user dormancy" analysis — instead of
learners going dormant on a course, patients go dormant on their prescribed therapy —
but rebuilt from scratch with a pharma dataset, a normalized relational schema, PDC
adherence metrics, and a client-facing Excel deliverable.)*

---

## 🗂️ Repository structure

```
patient-adherence-analytics/
├── data/
│   ├── generate_data.py              # generates the synthetic dataset (seeded, reproducible)
│   ├── physicians.csv
│   ├── pharmacies.csv
│   ├── patients.csv
│   ├── prescriptions.csv
│   ├── refills.csv
│   └── patient_adherence_scored.csv  # output of the Python analysis (PDC + risk flags)
├── sql/
│   ├── 01_schema.sql                 # MySQL DDL — 5 normalized tables, FKs, indexes
│   ├── 02_load_data.sql              # generated INSERT statements (load straight into MySQL)
│   ├── 03_analysis_queries.sql       # 9 business-question SQL queries
│   └── generate_insert_sql.py        # converts /data CSVs -> 02_load_data.sql
├── notebooks/
│   └── analysis.py                   # Python EDA, charts, and Excel workbook builder
├── visuals/                          # 6 PNG charts produced by analysis.py
├── reports/
│   ├── Patient_Adherence_Dashboard.xlsx   # multi-tab, client-ready Excel deliverable
│   └── insights_report.md            # written findings & recommendations
├── requirements.txt
└── README.md
```

---

## 🧱 Data model (MySQL)

| Table           | Grain                       | Key columns |
|------------------|------------------------------|-------------|
| `physicians`     | 1 row per prescriber          | specialty, region, digital_engagement_score |
| `pharmacies`     | 1 row per dispensing pharmacy | pharmacy_type (retail / mail-order / specialty / independent) |
| `patients`       | 1 row per patient             | age, insurance_type, therapy_area, comorbidity_count, distance_to_pharmacy |
| `prescriptions`  | 1 row per therapy episode     | drug_name, days_supply_per_fill, start_date |
| `refills`        | 1 row per fill event (fact)   | fill_number, fill_date, gap_days_since_due |

`refills` is the fact table everything else rolls up to — persistency and adherence
metrics are derived from the sequence of fill events per patient.

---

## ▶️ How to run this project

### 1. Load the data into MySQL
```bash
mysql -u root -p < sql/01_schema.sql
mysql -u root -p < sql/02_load_data.sql
```
(`02_load_data.sql` is already generated from the CSVs in `/data`. If you regenerate the
dataset, re-run `python sql/generate_insert_sql.py` to refresh it.)

### 2. Explore the business questions in SQL
```bash
mysql -u root -p patient_adherence < sql/03_analysis_queries.sql
```
Or open `sql/03_analysis_queries.sql` in MySQL Workbench and run each labeled query
(Q1–Q9) individually.

### 3. Run the Python analysis layer
```bash
pip install -r requirements.txt
python notebooks/analysis.py
```
This reads the CSVs directly (so it works standalone even without MySQL running),
computes PDC/discontinuation, saves 6 charts to `/visuals`, and builds the client-ready
`reports/Patient_Adherence_Dashboard.xlsx` workbook.

> To point the Python script at your live MySQL database instead of the CSVs, see the
> commented `sqlalchemy` snippet at the bottom of `notebooks/analysis.py`.

### 4. Regenerate the dataset (optional)
```bash
python data/generate_data.py
python sql/generate_insert_sql.py
```

---

## 📈 Key metrics used

- **Persistency** — is the patient still actively refilling (last fill within 60 days
  of the most recent activity in the dataset)?
- **PDC (Proportion of Days Covered)** — the industry-standard adherence metric:
  `days of therapy supplied ÷ days in the observation window`. PDC ≥ 0.80 is
  generally considered "adherent."
- **Gap days** — how many days late a refill was relative to when it was due; a
  leading indicator of eventual discontinuation.

---

## 💡 Headline findings

See [`reports/insights_report.md`](reports/insights_report.md) for the full writeup.
Quick preview:

- Overall discontinuation rate across the cohort, and which **therapy area** churns
  fastest
- **Uninsured/cash-pay patients discontinue at roughly 1.6x the rate of commercially
  insured patients** — a clear access/affordability story
- **90-day supply patients persist meaningfully better than 30-day supply patients** —
  a directly actionable benefit-design recommendation
- Physicians with higher **digital engagement** (e-prescribing/portal usage) see
  better patient persistency
- A **prioritized outreach watchlist** of active-but-at-risk patients (2+ late
  refills) for the patient-support program

---

## 🛠️ Tech stack

- **MySQL 8.0** — schema design, indexing, and analytical SQL (CTEs, window functions)
- **Python** (pandas, matplotlib) — EDA, PDC calculation, visualization
- **Excel** (openpyxl) — client-ready multi-tab reporting workbook
- No machine learning — every insight here is derived from clear, explainable
  SQL/pandas aggregation, in keeping with the "translate complex data into actionable
  insights" spirit of the analysis.

---

## 🙋 Why this project

Built to demonstrate the core Decision Analytics Associate workflow: take messy,
multi-table operational data (patients, physicians, pharmacies, fills), design a clean
relational schema, write SQL that answers real business questions, and package the
output into visuals and a client-ready deliverable that drives an actual decision
(e.g., "move eligible patients to 90-day supply" or "prioritize outreach to this
watchlist").
