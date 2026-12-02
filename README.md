# Actuarial Dashboards
1. Place `Reconcile 2017-2025.parquet` in `data/` (or repository root).
2. Run `pip install -r requirements.txt`.
3. Run `streamlit run app.py`.
4. Open Reconcile – Earned Premium, download the generated template, fill the Data sheet, upload, validate and append.
5. Download the combined Parquet to retain changes. Uploads are session-only and do not update GitHub.

For Streamlit Community Cloud choose app.py as entry point. Do not put confidential insurance records in a public repository or deploy an unauthenticated app. Exact row duplicates are detected, but no business key is assumed. Excel identifiers with leading zeros must be entered as text. Review schema conversions on actual data, especially decimals, nested fields, dates and identifier columns. Entire dataset is loaded into memory; large datasets may need a different architecture. No earned premium calculation or reconciliation rules are implemented yet.

## Login configuration
The local ZIP contains `.streamlit/secrets.toml` with temporary credentials supplied by the owner. Do not commit this file to GitHub (including via browser upload). For Community Cloud, enter the same TOML settings under app settings > Secrets. Change the temporary password before production. Both Home and Reconcile enforce login before displaying or loading data. Logout clears session state, including appended records. Download changes before logging out. This is a basic shared-password session gate, not enterprise authentication: it does not provide individual accounts, MFA, rate limiting, or audit trails. Use private infrastructure and appropriate company access controls for confidential insurance data.
