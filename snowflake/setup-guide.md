# Running the SQL on Snowflake

**Not yet run.** The SQL has been built and tested on DuckDB only. It avoids DuckDB-only syntax, but expect to fix small things on the first run.

Snowflake is a database you rent in the cloud. You pay for a **warehouse**, the computer that runs your queries, only while it is awake.

```mermaid
flowchart LR
    A[CSV files] -->|load once| B[(RAW schema)]
    B -->|dbt build| C[(ANALYTICS schema)]
    D[Warehouse] -. runs the queries .-> C
```

## Steps

1. **Create an account.** Snowflake offers a free trial. Check its current terms and end date first.
2. **Create the tables.** Open a worksheet in Snowflake's website and run [load_raw.sql](load_raw.sql). It makes the smallest warehouse, which sleeps after 60 seconds so it stops costing money.
3. **Make the CSV files.** On your laptop, run `.venv\Scripts\python src\generate_data.py`. The files appear in `data\raw`.
4. **Load them.** In the website, open each table in `TELECOM.RAW` and choose to load data from a file. Tell it the first line is a header. Empty cells must load as NULL.
5. **Use a separate Python environment**, so the local one keeps working:

```powershell
python -m venv .venv-snowflake
```

```powershell
.venv-snowflake\Scripts\python -m pip install dbt-snowflake
```

6. **Copy the profile.** Copy [profiles.example.yml](profiles.example.yml) to `%USERPROFILE%\.dbt\profiles.yml`.
7. **Set your details** for this terminal window only. Type your own values and never commit them:

```powershell
$env:SNOWFLAKE_ACCOUNT = "your-account"
$env:SNOWFLAKE_USER = "your-user"
$env:SNOWFLAKE_ROLE = "your-role"
$env:SNOWFLAKE_WAREHOUSE = "LEARNING_WH"
$env:SNOWFLAKE_PASSWORD = [Net.NetworkCredential]::new("", (Read-Host "Password" -AsSecureString)).Password
```

8. **Build.** The profile folder is named because this repository has its own DuckDB profile:

```powershell
.venv-snowflake\Scripts\dbt build --profiles-dir "$env:USERPROFILE\.dbt"
```

If Snowflake refuses a password on its own, follow the key-pair section of dbt's Snowflake page.

## What differs from the local build

| | DuckDB (local) | Snowflake |
|---|---|---|
| Where raw data lives | CSV files read directly | Tables in the `RAW` schema |
| What chooses the place | `external_location` in `_sources.yml` | The same source names, as tables |
| Date functions | Written once with dbt's `dateadd`, `datediff` and `last_day` helpers | The same |
| Python model, Excel and charts | Read the DuckDB file | Not connected to Snowflake |

## Check it worked

Compare `mart_monthly_revenue` with [the local file](../powerbi/data/mart_monthly_revenue.csv). December closing revenue should be AED 793,325, with every test passing.
