# SQL optimization

There is no worked example in this folder yet. The backlog has six problems that use the same Cedar Lane Lending tables.

When you solve one, keep the usual `PROBLEM.md`, `APPROACH.md`, and `solution.sql`, and add a short `EXPLAIN.md` that quotes the DuckDB `EXPLAIN` (or `EXPLAIN ANALYZE`) output for the slow pattern and the rewrite. The interesting part is why the rewrite is cheaper: row counts at each step, whether a join fans out, and whether work was done per row instead of once.
