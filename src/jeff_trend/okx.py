from __future__ import annotations

import time
from collections.abc import Iterable
from typing import Any

from http.client import IncompleteRead, RemoteDisconnected
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json

from .models import DailyCandle, Instrument


class OkxPublicClient:
    """Small public REST client for OKX V5 market data."""

    def __init__(
        self,
        base_url: str = "https://www.okx.com",
        timeout: float = 20.0,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries

    def _get(self, path: str, params: dict[str, Any]) -> list[Any]:
        query = urlencode(params)
        request = Request(
            f"{self.base_url}{path}?{query}",
            headers={
                "Accept": "application/json",
                "User-Agent": "jeff-trend/0.1",
            },
        )
        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                with urlopen(request, timeout=self.timeout) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                if payload.get("code") != "0":
                    raise RuntimeError(f"OKX error {payload.get('code')}: {payload.get('msg')}")
                return payload.get("data", [])
            except (
                HTTPError,
                URLError,
                IncompleteRead,
                RemoteDisconnected,
                TimeoutError,
                json.JSONDecodeError,
                RuntimeError,
            ) as error:
                last_error = error
                if attempt + 1 < self.max_retries:
                    time.sleep(2**attempt)
        raise RuntimeError(f"OKX request failed after {self.max_retries} attempts") from last_error

    def list_contract_instruments(self, inst_types: Iterable[str] = ("SWAP", "FUTURES")) -> list[Instrument]:
        """Return all live OKX contract instruments for the requested derivative types."""
        instruments: list[Instrument] = []
        for inst_type in inst_types:
            rows = self._get("/api/v5/public/instruments", {"instType": inst_type})
            instruments.extend(Instrument.from_okx(row) for row in rows if row.get("state") == "live")
        return sorted(instruments, key=lambda item: item.inst_id)

    def get_daily_candles(self, inst_id: str, limit: int = 120) -> list[DailyCandle]:
        """Fetch confirmed 1D candles for one instrument, newest first in OKX response order."""
        rows = self._get(
            "/api/v5/market/history-candles",
            {"instId": inst_id, "bar": "1D", "limit": str(limit)},
        )
        candles = [DailyCandle.from_okx(row) for row in rows]
        return [candle for candle in candles if candle.confirm]

    def throttle(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)
