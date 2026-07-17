# Insights Report — Patient Therapy Adherence & Persistency

*Cohort: 2,000 patients across 5 therapy areas, 365-day observation window, 15,278 refill events.*

## 1. Headline numbers

| Metric | Value |
|---|---|
| Total patients analyzed | 2,000 |
| Overall discontinuation rate | 57.0% |
| Overall adherence rate (PDC ≥ 0.80) | 88.3% |
| High-risk, still-active watchlist | 206 patients |

*Note: "discontinuation" here is a stricter, activity-based flag (no fill in the last
60 days relative to the cohort's most recent observed activity), while PDC-based
"adherence" measures day-to-day coverage while a patient IS filling. A patient can be
adherent while on therapy and still eventually discontinue — the two metrics are
answering different questions, which is exactly why a client needs both.*

## 2. Where discontinuation is worst — by therapy area

| Therapy area | Discontinuation rate |
|---|---|
| Oncology | 61.6% |
| Respiratory | 56.9% |
| Immunology | 56.3% |
| Cardiology | 55.0% |
| Diabetes | 54.9% |

**Takeaway:** Oncology shows the highest dropout. Given the clinical severity of
oncology therapies, this is the segment where a patient-support program (nurse
check-ins, financial-assistance navigation) would likely have the highest ROI per
patient retained.

## 3. Insurance type is a major access/affordability signal

| Insurance type | Discontinuation rate | Avg. distance to pharmacy (km) |
|---|---|---|
| Uninsured/Cash | 82.7% | highest |
| Medicaid | 66.3% | — |
| Medicare | 53.2% | — |
| Commercial | 52.0% | — |

**Takeaway:** Uninsured/cash-pay patients discontinue at roughly **1.6x** the rate of
commercially insured patients. This is the strongest single driver in the dataset and
points directly to a **market-access recommendation**: prioritize co-pay assistance /
patient-assistance-program enrollment outreach for uninsured and Medicaid patients
in the first 90 days of therapy, when dropout risk is highest.

## 4. Days-supply strategy: a clear, actionable lever

| Days supply per fill | Persistency rate |
|---|---|
| 30-day | 39.1% |
| 90-day | 55.2% |

**Takeaway:** Moving eligible, stable patients from a 30-day to a 90-day supply is
associated with a **~16-point improvement in persistency**. This is a low-cost,
high-leverage recommendation the client's pharmacy-benefit or specialty-pharmacy team
could act on directly — fewer refill touchpoints means fewer chances for a patient to
lapse.

## 5. Physician digital engagement correlates with better outcomes

Patients managed by physicians in the top digital-engagement bucket (heavy
e-prescribing / patient-portal usage) show visibly better persistency than those
managed by low-engagement physicians (see `visuals/05_physician_engagement_vs_persistency.png`).
This suggests **field-force / medical-affairs teams could prioritize digital-adoption
enablement** as an indirect lever on patient outcomes, not just a "physician
convenience" feature.

## 6. Late refills are a leading indicator, not just a lagging one

Average gap-days between when a refill was due and when it actually happened rises
steadily across the patient's therapy journey (`visuals/06_refill_gap_trend.png`).
By the 3rd–4th fill, gap-days are meaningfully elevated versus the 1st fill —
**this is the window where a reminder/outreach campaign should trigger**, before the
patient fully discontinues.

## 7. Actionable output: the high-risk watchlist

`reports/Patient_Adherence_Dashboard.xlsx` → **"High-Risk Watchlist"** tab contains
206 patients who are technically still active but have already had 2+ late refills —
i.e., exactly the patients a patient-support program should call **this week**, before
they lapse entirely.

## 8. Recommendations summary

1. **Prioritize oncology and uninsured/Medicaid segments** for patient-support program
   investment — highest discontinuation, highest clinical/financial stakes.
2. **Shift eligible stable patients to 90-day supply** wherever clinically appropriate.
3. **Trigger proactive outreach at the 3rd–4th fill**, using gap-days as the early
   warning signal, rather than waiting for a full lapse.
4. **Invest in physician digital-engagement enablement** (e-prescribing, portal
   adoption) as an indirect but measurable lever on patient persistency.
5. **Operationalize the watchlist**: hand the 206-patient list to the patient-support
   team as a weekly, refreshable output (the SQL/Python pipeline here can be re-run on
   a rolling cadence).
