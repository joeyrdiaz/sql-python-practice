# SQL and Python interview practice

Worked problems for Data Scientist and senior analytics interviews, run against a small synthetic consumer lending book. Every SQL solution executes in DuckDB. Every Python solution returns a table. Tests re-run the solutions and check the numbers.

The data is fictional. It is generated with seed 42 and is not from any real lender, employer, or person.

## The format

Each worked problem lives in its own folder and has four parts:

1. **Problem.** The question, the tables you may use, the output columns, the sort order, and the rounding rules.
2. **Approach note.** How you broke it down, written after the solution works. This is the part you would say out loud in an interview.
3. **Solution.** `solution.sql` for DuckDB, or `solution.py` exposing `solve(data_dir) -> pandas.DataFrame`.
4. **Complexity or pitfalls.** Included in the approach note: window frames versus calendar math, join fan out, a metric that changes with the observation window, or a slow pattern you rewrote.

Templates are in [`_templates/`](_templates/). Copy them when you start a backlog item.

## Progress

| Status | Count |
|---|---|
| Worked examples | 12 |
| Backlog, statements only | 40 |
| Open | 33 |

| Folder | Topic | Problem | Status |
|---|---|---|---|
| [sql/window_functions/01_rolling_default_rate](sql/window_functions/01_rolling_default_rate/) | SQL window functions | Trailing three month default rate by grade, loan weighted, on a complete calendar spine | Example |
| [sql/window_functions/02_time_between_loans](sql/window_functions/02_time_between_loans/) | SQL window functions | Days between each loan and the prior one for repeat borrowers (LAG) | Walkthrough |
| [sql/window_functions/03_running_on_time_rate](sql/window_functions/03_running_on_time_rate/) | SQL window functions | Running share of on time payments per loan with an explicit ROWS frame | Walkthrough |
| [sql/window_functions/04_first_and_last_payment](sql/window_functions/04_first_and_last_payment/) | SQL window functions | First and last payment on each 2023 loan with FIRST_VALUE and LAST_VALUE, explicit LAST_VALUE frame, loans with no payments kept | Walkthrough |
| [sql/window_functions/05_month_over_month_change_in_originations_by_state](sql/window_functions/05_month_over_month_change_in_originations_by_state/) | SQL window functions | Month over month change in originations by state (LAG) on a complete calendar spine, zero months kept | Walkthrough |
| [sql/joins/01_silent_current_loans](sql/joins/01_silent_current_loans/) | SQL joins | Current loans with no payment in the last 60 days (anti join) | Example |
| [sql/joins/02_applications_that_never_became_a_loan](sql/joins/02_applications_that_never_became_a_loan/) | SQL joins | Applications that never became a loan (anti join), pending excluded, approved take up gap | Walkthrough |
| [sql/optimization/01_latest_payment_per_2024_loan_without_a_correlated_subquery](sql/optimization/01_latest_payment_per_2024_loan_without_a_correlated_subquery/) | SQL optimization | Latest payment per 2024 loan, correlated subquery rewritten with QUALIFY, loans with no payments kept, EXPLAIN comparison | Walkthrough |
| [python/pandas/01_vintage_curves](python/pandas/01_vintage_curves/) | Python and pandas | Cumulative default curves by vintage year and grade, only for fully seasoned months | Example |
| [python/pandas/02_cohort_payment_retention](python/pandas/02_cohort_payment_retention/) | Python and pandas | Cohort payment retention at months 0, 1, 3, 6, and 12 for customers whose first loan was in 2022 or 2023, only fully observed months | Walkthrough |
| [stats/experiment_design/01_srm_and_cuped](stats/experiment_design/01_srm_and_cuped/) | Experiment design | Sample ratio mismatch check, then CUPED lift for a credit line test | Example |
| [metrics/definitions/01_default_rate_definitions](metrics/definitions/01_default_rate_definitions/) | Metric definitions | First payment default, ever 90 DPD, and lifetime charge off on one 2023 cohort | Example |

The remaining prompts are in [BACKLOG.md](BACKLOG.md). They are intentionally unsolved. Solving them, and writing the approach note, is the practice.

SQL optimization problems also get an `EXPLAIN.md` with the DuckDB plan. See [sql/optimization/README.md](sql/optimization/README.md).

## The dataset

Cedar Lane Lending is a made up installment lender observed as of 2024-12-31. Rebuild the CSVs with `make data`.

| Table | Grain |
|---|---|
| `customers` | one row per customer (id, signup date, state, segment, credit band) |
| `applications` | one row per application (channel, requested amount, decision, approved amount) |
| `loans` | one row per originated loan (amount, term, grade, rate, status, default flag, charge off date) |
| `payments` | one row per scheduled payment date (amount paid, days past due) |
| `experiments` | one row per experiment |
| `assignments` | one row per customer in an experiment (variant) |
| `customer_months` | one row per customer and month (spend, logins) |

There are two experiments. `line_increase_2024` is a balanced 50/50 assignment. `fees_reminder_2024` is deliberately imbalanced, so a sample ratio check should fail.

More detail is in [data/README.md](data/README.md).

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
make setup
make test
```

`make data` regenerates the CSVs from seed 42. They should not change. A test fails if they do.

## Repository layout

```
data/generate.py                 synthetic book, seed 42
data/generated/                  committed CSVs, small enough to run offline
src/db.py                        load the CSVs into in-memory DuckDB
src/runner.py                    discover and execute solutions
sql/                             window functions, joins, optimization
python/pandas/
stats/experiment_design/
metrics/definitions/
BACKLOG.md                       40 unsolved problem statements
_templates/                      problem and approach templates
tests/                           dataset checks, plus a run of every solution
```

## License

MIT. The dataset is synthetic and is included under the same license.
