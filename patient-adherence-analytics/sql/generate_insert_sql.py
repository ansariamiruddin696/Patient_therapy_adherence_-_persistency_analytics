"""
generate_insert_sql.py
-----------------------
Converts the CSVs in /data into a single 02_load_data.sql file made of plain
INSERT statements, so anyone can load the dataset into MySQL Workbench /
CLI without needing to enable `local_infile` or fuss with file paths.

Run this AFTER data/generate_data.py, from the project root:
    python sql/generate_insert_sql.py
"""

import csv
import os

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUT_PATH = os.path.join(os.path.dirname(__file__), "02_load_data.sql")

TABLES = [
    ("physicians.csv", "physicians"),
    ("pharmacies.csv", "pharmacies"),
    ("patients.csv", "patients"),
    ("prescriptions.csv", "prescriptions"),
    ("refills.csv", "refills"),
]

BATCH_SIZE = 500


def sql_escape(value, col_name=""):
    if value == "" or value is None:
        return "NULL"
    # numeric-looking columns: pass through as-is (unquoted)
    numeric_cols = {
        "age", "years_experience", "comorbidity_count", "days_supply_per_fill",
        "expected_annual_fills", "fill_number", "days_supply", "gap_days_since_due",
        "digital_engagement_score", "distance_to_pharmacy_km",
    }
    if col_name in numeric_cols:
        return value
    escaped = value.replace("'", "''")
    return f"'{escaped}'"


def main():
    with open(OUT_PATH, "w") as out:
        out.write("-- =====================================================================\n")
        out.write("-- 02_load_data.sql  -- Generated INSERT statements (from CSVs in /data)\n")
        out.write("-- Run this after 01_schema.sql\n")
        out.write("-- =====================================================================\n\n")
        out.write("USE patient_adherence;\n\n")
        out.write("SET FOREIGN_KEY_CHECKS = 0;\n\n")

        for csv_file, table in TABLES:
            path = os.path.join(DATA_DIR, csv_file)
            with open(path, newline="") as f:
                reader = csv.DictReader(f)
                cols = reader.fieldnames
                out.write(f"-- ---- {table} ----\n")
                rows = list(reader)
                for i in range(0, len(rows), BATCH_SIZE):
                    batch = rows[i:i + BATCH_SIZE]
                    col_list = ", ".join(cols)
                    out.write(f"INSERT INTO {table} ({col_list}) VALUES\n")
                    value_lines = []
                    for row in batch:
                        vals = ", ".join(sql_escape(row[c], c) for c in cols)
                        value_lines.append(f"  ({vals})")
                    out.write(",\n".join(value_lines))
                    out.write(";\n\n")

        out.write("SET FOREIGN_KEY_CHECKS = 1;\n")

    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
