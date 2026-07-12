from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class Instrument:
    """OKX derivative contract instrument."""

    inst_id: str
    inst_type: str
    state: str
    base_ccy: str | None = None
    quote_ccy: str | None = None
    settle_ccy: str | None = None

    @classmethod
    def from_okx(cls, payload: dict[str, Any]) -> "Instrument":
        return cls(
            inst_id=payload["instId"],
            inst_type=payload.get("instType", ""),
            state=payload.get("state", ""),
            base_ccy=payload.get("baseCcy") or None,
            quote_ccy=payload.get("quoteCcy") or None,
            settle_ccy=payload.get("settleCcy") or None,
        )


@dataclass(frozen=True)
class DailyCandle:
    """One daily OHLCV candle from OKX."""

    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    volume_ccy: float
    confirm: bool

    @classmethod
    def from_okx(cls, row: list[str]) -> "DailyCandle":
        return cls(
            timestamp=datetime.fromtimestamp(int(row[0]) / 1000, tz=timezone.utc),
            open=float(row[1]),
            high=float(row[2]),
            low=float(row[3]),
            close=float(row[4]),
            volume=float(row[5]),
            volume_ccy=float(row[6]),
            confirm=row[8] == "1" if len(row) > 8 else False,
        )
