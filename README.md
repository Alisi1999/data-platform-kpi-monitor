# Data Platform KPI & Quality Monitor

This Python project checks pipeline runs with pandas and calculates failure rates in SQLite. The HTML dashboard shows those rates alongside support-ticket counts for each pipeline.

[`monitor/generate.py`](monitor/generate.py) generates all sample records.

## What it does

1. Generates demo pipeline executions, support tickets and a data/AI use-case registry.
2. Checks pipeline run data for missing/invalid values, duplicates, and negative record counts.
3. Keeps invalid data in an **issue log**, and excludes flagged records from KPI calculations.
4. Aggregates operational KPIs with **SQL queries in SQLite**: number of runs, failure counts, success rate, average and maximum duration, processed records.
5. Tracks the **daily failure rate with a 7-calendar-day rolling average** of dates that have recorded runs (SQL window function).
6. **Joins aggregate pipeline failures with support-ticket totals** (SQL `LEFT JOIN`) to help prioritize investigations. Tickets are not tied to particular failed runs; no causal attribution is implied.
7. Summarizes recurring support-ticket categories using pandas.
8. Exports a browser-readable **HTML dashboard**, a chart and machine-readable reports.
9. Can act as a **data contract**: with `--fail-on-issues` the run exits with code 1 when quality issues are found, so it can block a CI or scheduled job.

### Example output

![Dashboard generated from the demo pipeline runs](docs/dashboard.png)

After running the commands below, open `reports/dashboard.html` in your browser. Generated files include `reports/pipeline_reliability.png`, CSVs, and an executive summary. The sample inputs and derived reports are generated locally instead of committing large generated artifacts; GitHub Actions runs the same workflow.

## Quick start

```bash
# From this repository root
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt

# Create the reproducible synthetic sample (required before analyzing)
python -m monitor.generate --output sample_data --end-date 2026-11-25

# Analyze data, validate records and produce a local report
python -m monitor.cli --input sample_data --output reports

# Options
python -m monitor.cli --duplicate-policy flag_all   # flag every copy of a duplicated run_id
python -m monitor.cli --fail-on-issues              # exit code 1 if any quality issue is found

# Run automated tests
python -m pytest -q
```

## Project structure

```text
monitor/
  generate.py      # deterministic synthetic input generation
  analyze.py       # validation, SQL KPI calculation, ticket triage
  cli.py           # export outputs and local HTML dashboard
sample_data/        # generated synthetic CSV files (created by the generator)
reports/            # generated KPIs, issues, chart and HTML dashboard
tests/              # core logic and end-to-end tests
.github/workflows/  # automated CI test checks
```

## Documentation and CI artifacts

- [Architecture and pipeline data flow](docs/ARCHITECTURE.md)
- [Validation rules and data contract](docs/DATA_CONTRACT.md)
- [SQL queries and interpretation](docs/SQL_GUIDE.md)
- [GitHub Actions runs](../../actions/workflows/tests.yml) — each successful run also uploads the generated dashboard and report CSVs as a downloadable `synthetic-platform-report` artifact.

## Design choices and limitations

- **SQLite** keeps the project runnable without any cloud account.
- The example uses a fixed synthetic 30-day time window; it is not connected to live APIs or production jobs.
- Sample CSVs and report files are generated on demand, not tracked in Git, keeping the repository focused on source code and tests.
- Validation rules are **vectorised pandas masks**: each rule is one line, and the check scales to large tables.
- Invalid rows are excluded from aggregated metrics but saved to `data_quality_issues.csv` for investigation. Failed runs with valid data **are** included in reliability metrics.
- Duplicate run IDs: by default the **first otherwise-valid occurrence stays** and extra valid copies are flagged (`keep_first`). Earlier corrupt duplicates remain in the issue log but cannot suppress a later valid row. Use `flag_all` if every copy of a duplicate ID should be flagged.
- Counts of processed records must be whole numbers; fractional and invalid values are logged instead of silently truncated.
- The trend averages available daily rates within the preceding seven calendar days. Dates with no runs are not counted as zero-failure days. For example, if the only two active days in a window have 1 failure in 2 runs and 0 failures in 8 runs, the rolling average is 25% (the mean of 50% and 0%). The pooled failure rate for those same runs is 10% (1 in 10).
- Data is generated with a fixed random seed to make results reproducible.

## License

MIT License. See [LICENSE](LICENSE).

## FHIR Patient import example

Try the public [HL7 R4 example Patient](https://hl7.org/fhir/R4/patient-example.json). This example uses a fictional patient. The local import contract requires an ID and checks the types or allowed values of two optional fields. Full FHIR profiles, terminology validation, identity linkage and clinical deployment are outside its scope.

```sh
curl -fsSL https://hl7.org/fhir/R4/patient-example.json -o patient-example.json
python examples/fhir_patient.py patient-example.json
python -m pytest -q
```

## Monitor a real public-data import

Run `python examples/public_data_run.py public_runs` in a fresh directory, then `python -m monitor.cli --input public_runs --output public_report`. The importer fetches and checks the public AirPassengers table distributed by Rdatasets. Each invocation appends an actual run duration, status and processed-record count. The ticket and registry tables start empty.
