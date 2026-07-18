# Power BI build guide

1. Run the sample or full pipeline.
2. Import the CSV files from `data/<profile>/powerbi` or connect Power BI to PostgreSQL.
3. Build the star schema described in `docs/data_model.md` using single-direction filters from dimensions to facts.
4. Mark `dim_date[date_key]` as the date table.
5. Add the measures from `measures.dax`.
6. Reproduce the six pages documented in `PAGE_WIREFRAMES.md`.
7. Validate totals against `reports/executive_report.json` before publishing.

Do not create implicit many-to-many relationships. Campaign attribution is descriptive and should not be communicated as causal.

