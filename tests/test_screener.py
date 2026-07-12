from datetime import datetime, timezone

from jeff_trend.models import DailyCandle, Instrument
from jeff_trend.screener import build_result, default_consolidation_condition


def test_placeholder_condition_returns_true_for_pipeline_bootstrap():
    assert default_consolidation_condition([]) is True


def test_build_result_uses_latest_candle_timestamp():
    instrument = Instrument(inst_id="BTC-USDT-SWAP", inst_type="SWAP", state="live", base_ccy="BTC", quote_ccy="USDT")
    candles = [
        DailyCandle(datetime(2026, 1, 1, tzinfo=timezone.utc), 1, 2, 1, 2, 10, 20, True),
        DailyCandle(datetime(2026, 1, 2, tzinfo=timezone.utc), 2, 3, 2, 3, 11, 21, True),
    ]

    result = build_result(instrument, candles, matched=True)

    assert result.inst_id == "BTC-USDT-SWAP"
    assert result.candle_count == 2
    assert result.latest_candle_at == "2026-01-02T00:00:00+00:00"
    assert result.matched is True
