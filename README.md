# QuantConnect IV Walls Capture Probe

This repository preserves the exact QuantConnect Cloud method we used to test
SPX/SPXW/QQQ options availability and estimate storage for one session.

`free_tier_probe.py` is the only cloud algorithm in this repository. It ran
successfully for **2026-05-29** and logged:

```text
FREE_TIER_OPTION_PROBE STORAGE_DRY_RUN
universe_snapshot: 41,473 contracts; 1,538,939 gzip JSON bytes
minute_quotes_sample: 20 contracts; 8,025 rows; 79,138 gzip JSON bytes
naive_full_chain_projection: 1,641,045,140 gzip JSON bytes
```

## What it does

1. Adds `SPX`, standard SPX (`SPX`), SPX weekly (`SPXW`), and `QQQ` option canonical subscriptions at minute resolution.
2. Gets daily `OptionUniverse` history to discover contracts and daily fields such as IV, supplied Greeks, and open interest.
3. Requests minute `QuoteBar` history for an evenly spaced, 20-contract sample. Multi-symbol `QuoteBar` history is nested: first loop per timestamp, then loop through `quote_bars.items()` for individual contract bars.
4. Serializes the in-memory result only to measure raw and gzip sizes; it does **not** export rows or write Parquet files.

## Run it in QuantConnect Cloud

Create a Python project, replace `main.py` in the Cloud editor with the contents of [`free_tier_probe.py`](free_tier_probe.py), build, run, and find the final `FREE_TIER_OPTION_PROBE STORAGE_DRY_RUN` entry in the backtest logs.

## Two-year ES/NQ collection

The cloud probe establishes the query shape, not a two-year download mechanism. For a legitimate two-year local Parquet archive, use a paid QuantConnect local/CLI data entitlement (or a separately licensed vendor). The required engineering brief is in [`TONY_HANDOFF.md`](TONY_HANDOFF.md).

Do not treat cloud logs or the daily `OptionUniverse` Greeks as minute-by-minute exchange-provided Greeks. Greeks and IV are model-derived; open interest is generally an end-of-day field.

## Included files

- `free_tier_probe.py` — verified one-day Cloud storage probe.
- `tests/test_free_tier_probe_contract.py` — source-structure checks.
- `TONY_HANDOFF.md` — exact two-year ES/NQ acquisition and Parquet contract.
