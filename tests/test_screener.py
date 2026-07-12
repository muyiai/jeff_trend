from datetime import datetime, timezone
import json
from http.client import IncompleteRead, RemoteDisconnected

from jeff_trend.models import DailyCandle, Instrument
from jeff_trend.okx import OkxPublicClient
from jeff_trend.screener import OkxDailyScreener, build_result, default_consolidation_condition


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


def test_okx_client_sends_api_compatible_headers(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return json.dumps({"code": "0", "data": []}).encode()

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("jeff_trend.okx.urlopen", fake_urlopen)

    client = OkxPublicClient(timeout=12.5)
    assert client._get("/api/v5/public/instruments", {"instType": "SWAP"}) == []

    assert captured["request"].get_header("User-agent") == "jeff-trend/0.1"
    assert captured["request"].get_header("Accept") == "application/json"
    assert captured["timeout"] == 12.5


def test_okx_client_retries_transient_disconnect(monkeypatch):
    attempts = 0

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            return b'{"code":"0","data":[{"instId":"BTC-USDT-SWAP"}]}'

    def flaky_urlopen(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RemoteDisconnected("temporary disconnect")
        return FakeResponse()

    monkeypatch.setattr("jeff_trend.okx.urlopen", flaky_urlopen)
    monkeypatch.setattr("jeff_trend.okx.time.sleep", lambda _seconds: None)

    rows = OkxPublicClient(max_retries=2)._get("/test", {})

    assert rows == [{"instId": "BTC-USDT-SWAP"}]
    assert attempts == 2


def test_okx_client_retries_incomplete_response(monkeypatch):
    reads = 0

    class FlakyResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def read(self):
            nonlocal reads
            reads += 1
            if reads == 1:
                raise IncompleteRead(b"partial")
            return b'{"code":"0","data":[]}'

    monkeypatch.setattr("jeff_trend.okx.urlopen", lambda *_args, **_kwargs: FlakyResponse())
    monkeypatch.setattr("jeff_trend.okx.time.sleep", lambda _seconds: None)

    assert OkxPublicClient(max_retries=2)._get("/test", {}) == []
    assert reads == 2


def test_screener_continues_after_one_instrument_fails():
    failing = Instrument("AAA-USDT-SWAP", "SWAP", "live")
    working = Instrument("BTC-USDT-SWAP", "SWAP", "live", "BTC", "USDT", "USDT")
    candle = DailyCandle(datetime(2026, 1, 2, tzinfo=timezone.utc), 2, 3, 2, 3, 11, 21, True)

    class FakeClient:
        def list_contract_instruments(self, _inst_types):
            return [failing, working]

        def get_daily_candles(self, inst_id, _limit):
            if inst_id == failing.inst_id:
                raise RuntimeError("temporary failure")
            return [candle]

        def throttle(self, _seconds):
            return None

    results = OkxDailyScreener(client=FakeClient(), request_interval_seconds=0).run()

    assert [result.inst_id for result in results] == [working.inst_id]
