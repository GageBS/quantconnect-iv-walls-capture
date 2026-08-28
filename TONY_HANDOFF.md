# ES/NQ Two-Year Options Acquisition Handoff

## Objective

Build a resumable local archive of the last two years of minute options data for ES and NQ research, plus the listed underlying futures and daily metadata. Store raw data and derived Greeks separately in partitioned Parquet.

## What already worked in QuantConnect Cloud

The algorithm in `free_tier_probe.py` used this exact discovery/query pattern:

```python
spx = self.add_index("SPX", Resolution.MINUTE).symbol
qqq = self.add_equity("QQQ", Resolution.MINUTE).symbol

roots = {
    "SPX": (
        self.add_index_option(spx, "SPX", Resolution.MINUTE).symbol,
        self.add_index_option(spx, "SPXW", Resolution.MINUTE).symbol,
    ),
    "QQQ": (self.add_option("QQQ", Resolution.MINUTE).symbol,),
}

history = self.history[OptionUniverse](root, history_start, end, Resolution.DAILY)
for chain in history:
    for contract in chain:
        contract_symbols.append(contract.symbol)

for quote_bars in self.history[QuoteBar](symbols, start, end, Resolution.MINUTE):
    for symbol, bar in quote_bars.items():
        # One bar for one contract and one minute.
        pass
```

Important: multi-symbol `History[QuoteBar]` is a sequence of timestamp buckets. Do not iterate it as if every item were a single `QuoteBar`.

## Required sources and scope

- ES futures options (front and next actual ES contracts), then SPX/SPXW and VIX/VIX1D where licensed/available.
- NQ futures options (front and next actual NQ contracts), then NDX/NQX/NDXP and QQQ.
- Minute option `QuoteBar` and `TradeBar`; daily option universe metadata and open interest; underlying futures minute bars; contract/expiry/strike/right metadata and roll mapping.
- Start with closest three listed expiries and ATM +/- 10 strikes, calls and puts. Expand only after measuring storage and signal value.

## Retrieval and storage contract

1. Obtain the required paid QuantConnect local/CLI data entitlement or an equivalent licensed vendor. The free Cloud backtest probe must not be used as a bulk download/export pipeline.
2. For each trading day and root, discover listed contracts from daily universe metadata. Persist the discovery result before requesting minute bars.
3. Fetch quote/trade histories in bounded contract batches. Preserve bid/ask OHLC and last bid/ask sizes separately from trade OHLCV.
4. Write append-only Parquet with PyArrow and Zstandard compression. Use dictionary encoding for root/right/underlying and scaled-integer prices where practical; do not use binary floating prices as identity keys.
5. Make each day/root/batch idempotent using a manifest containing source, request range, row counts, schema version, checksum, and completion status.

Suggested layout:

```text
raw/universe/market=es|nq/source=<source>/date=YYYY-MM-DD/*.parquet
raw/options/market=es|nq/root=<root>/kind=quote|trade/date=YYYY-MM-DD/*.parquet
raw/underlying/market=es|nq/contract=<actual-contract>/date=YYYY-MM-DD/*.parquet
derived/greeks/market=es|nq/model=black76/date=YYYY-MM-DD/*.parquet
manifests/date=YYYY-MM-DD/*.json
```

## Greeks and validation

- Compute IV and Greeks from raw quote midpoints, exact actual underlying-futures contracts, expiry, and a rate curve. Use Black-76 as the default futures-option model; use the contract-appropriate American model where required.
- Never feed a continuous/back-adjusted futures series into the Greek engine.
- Flag stale, crossed, one-sided, or zero-size quotes; retain raw values and quality flags instead of silently fixing them.
- Treat OI-weighted gamma as a proxy, not dealer inventory/sign.
- Validate each partition: timestamps monotonic per contract, no duplicate `(timestamp, contract, kind)` rows, known contract metadata, regular/extended session policy recorded, row counts/retries in manifest, and spot checks against a second licensed source.

## Acceptance conditions

- Two years are fully resumable from manifests without duplicate rows.
- Raw data, metadata, and derived Greeks are distinct datasets.
- Every derived-Greeks row records model version, underlying contract, input midpoint, rate, time-to-expiry, and data-quality flags.
- The run report states source entitlement, date coverage, missing sessions, contract counts, row counts, compressed bytes, and validation failures.
