import ast
from pathlib import Path


SOURCE_PATH = Path(__file__).parents[1] / "free_tier_probe.py"


def test_free_tier_probe_is_self_contained_and_avoids_paid_storage():
    source = SOURCE_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)

    assert "object_store" not in source
    assert "capture_helpers" not in source
    assert "class QuantConnectFreeTierDataProbe" in source
    assert "OptionUniverse" in source
    assert "Resolution.DAILY" in source
    assert "FREE_TIER_OPTION_PROBE" in source
    assert any(
        isinstance(node, ast.ClassDef) and node.name == "QuantConnectFreeTierDataProbe"
        for node in tree.body
    )


def test_probe_has_a_single_day_storage_dry_run_summary():
    source = SOURCE_PATH.read_text(encoding="utf-8")

    assert "STORAGE_DRY_RUN" in source
    assert "gzip.compress" in source
    assert "raw_json_bytes" in source
    assert "gzip_json_bytes" in source
    assert "row_count" in source


def test_storage_dry_run_starts_before_the_target_option_session():
    source = SOURCE_PATH.read_text(encoding="utf-8")

    assert "self.set_start_date(2026, 5, 27)" in source


def test_universe_history_includes_the_prior_daily_snapshot():
    source = SOURCE_PATH.read_text(encoding="utf-8")

    assert "history_start = start - timedelta(days=1)" in source
    assert "self.history[OptionUniverse](root, history_start, end, Resolution.DAILY)" in source


def test_multi_symbol_quote_history_is_unpacked_before_serializing():
    source = SOURCE_PATH.read_text(encoding="utf-8")

    assert "for quote_bars in self.history[QuoteBar](quote_symbols, start, end, Resolution.MINUTE):" in source
    assert "for symbol, bar in quote_bars.items():" in source
    assert "self._quote_row(symbol, bar)" in source
