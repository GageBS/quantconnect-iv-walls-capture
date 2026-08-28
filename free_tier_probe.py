"""One-day, free-tier storage dry run for SPX and QQQ option data."""

import gzip
import json
from datetime import date, datetime, timedelta

from AlgorithmImports import *


TARGET_DATE = date(2026, 5, 29)
SAMPLE_CONTRACT_LIMIT = 20


class QuantConnectFreeTierDataProbe(QCAlgorithm):
    """Measure one-day data volume without exporting it through paid storage."""

    def initialize(self):
        self.set_time_zone(TimeZones.NEW_YORK)
        self.set_start_date(2026, 5, 27)
        self.set_end_date(2026, 5, 30)
        self.set_cash(100000)

        spx = self.add_index("SPX", Resolution.MINUTE).symbol
        qqq = self.add_equity("QQQ", Resolution.MINUTE).symbol
        self._roots = {
            "SPX": (
                self.add_index_option(spx, "SPX", Resolution.MINUTE).symbol,
                self.add_index_option(spx, "SPXW", Resolution.MINUTE).symbol,
            ),
            "QQQ": (self.add_option("QQQ", Resolution.MINUTE).symbol,),
        }

    def on_end_of_algorithm(self):
        universe_rows = []
        contract_symbols = []
        start = datetime.combine(TARGET_DATE, datetime.min.time())
        history_start = start - timedelta(days=1)
        end = start + timedelta(days=1)

        for underlying, roots in self._roots.items():
            for root in roots:
                history = self.history[OptionUniverse](root, history_start, end, Resolution.DAILY)

                for chain in history:
                    if chain.end_time.date() != TARGET_DATE:
                        continue

                    for contract in chain:
                        row = self._contract_row(contract)
                        row["underlying"] = underlying
                        universe_rows.append(row)
                        contract_symbols.append(contract.symbol)

        quote_symbols = self._evenly_spaced(contract_symbols, SAMPLE_CONTRACT_LIMIT)
        quote_rows = []
        if quote_symbols:
            for quote_bars in self.history[QuoteBar](quote_symbols, start, end, Resolution.MINUTE):
                for symbol, bar in quote_bars.items():
                    quote_rows.append(self._quote_row(symbol, bar))

        universe_size = self._serialized_sizes(universe_rows)
        quote_size = self._serialized_sizes(quote_rows)
        sampled_contracts = len(quote_symbols)
        multiplier = len(contract_symbols) / sampled_contracts if sampled_contracts else 0

        report = {
            "date": TARGET_DATE.isoformat(),
            "storage_format": "compact JSON, gzip compressed",
            "universe_snapshot": {
                "row_count": len(universe_rows),
                **universe_size,
            },
            "minute_quotes_sample": {
                "sampled_contracts": sampled_contracts,
                "row_count": len(quote_rows),
                **quote_size,
            },
            "naive_full_chain_projection": {
                "contract_count": len(contract_symbols),
                "assumption": "every contract emits quote rows at the sampled average",
                "raw_json_bytes": round(quote_size["raw_json_bytes"] * multiplier),
                "gzip_json_bytes": round(quote_size["gzip_json_bytes"] * multiplier),
            },
        }
        self.log("FREE_TIER_OPTION_PROBE STORAGE_DRY_RUN " + json.dumps(report, separators=(",", ":")))

    @staticmethod
    def _evenly_spaced(values, limit):
        if len(values) <= limit:
            return values
        step = len(values) / limit
        return [values[int(index * step)] for index in range(limit)]

    @staticmethod
    def _serialized_sizes(rows):
        payload = json.dumps(rows, separators=(",", ":")).encode("utf-8")
        return {
            "raw_json_bytes": len(payload),
            "gzip_json_bytes": len(gzip.compress(payload)),
        }

    @staticmethod
    def _contract_row(contract):
        greeks = getattr(contract, "greeks", None)
        return {
            "symbol": str(contract.symbol),
            "strike": QuantConnectFreeTierDataProbe._number(contract.id.strike_price),
            "expiry": contract.id.date.isoformat(),
            "right": str(contract.id.option_right),
            "bid": QuantConnectFreeTierDataProbe._number(getattr(contract, "bid_price", None)),
            "ask": QuantConnectFreeTierDataProbe._number(getattr(contract, "ask_price", None)),
            "volume": QuantConnectFreeTierDataProbe._number(getattr(contract, "volume", None)),
            "open_interest": QuantConnectFreeTierDataProbe._number(getattr(contract, "open_interest", None)),
            "implied_volatility": QuantConnectFreeTierDataProbe._number(getattr(contract, "implied_volatility", None)),
            "delta": QuantConnectFreeTierDataProbe._number(getattr(greeks, "delta", None)),
            "gamma": QuantConnectFreeTierDataProbe._number(getattr(greeks, "gamma", None)),
            "vega": QuantConnectFreeTierDataProbe._number(getattr(greeks, "vega", None)),
            "theta": QuantConnectFreeTierDataProbe._number(getattr(greeks, "theta", None)),
        }

    @staticmethod
    def _quote_row(symbol, bar):
        bid = getattr(bar, "bid", None)
        ask = getattr(bar, "ask", None)
        return {
            "time": bar.time.isoformat(),
            "symbol": str(symbol),
            "bid_open": QuantConnectFreeTierDataProbe._number(getattr(bid, "open", None)),
            "bid_close": QuantConnectFreeTierDataProbe._number(getattr(bid, "close", None)),
            "ask_open": QuantConnectFreeTierDataProbe._number(getattr(ask, "open", None)),
            "ask_close": QuantConnectFreeTierDataProbe._number(getattr(ask, "close", None)),
        }

    @staticmethod
    def _number(value):
        try:
            return round(float(value), 6)
        except (TypeError, ValueError, OverflowError):
            return None
