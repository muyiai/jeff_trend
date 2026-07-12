from __future__ import annotations

import csv
import logging
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .models import DailyCandle, Instrument
from .okx import OkxPublicClient

Condition = Callable[[list[DailyCandle]], bool]
LOGGER = logging.getLogger(__name__)


def default_consolidation_condition(_: list[DailyCandle]) -> bool:
    """Placeholder for future consolidation logic.

    It intentionally returns True so the daily pipeline is complete today: once the
    business definition of "震荡" is ready, replace this function or pass a custom
    condition into ``OkxDailyScreener``.
    """
    return True


@dataclass(frozen=True)
class ScreenerResult:
    inst_id: str
    inst_type: str
    base_ccy: str | None
    quote_ccy: str | None
    settle_ccy: str | None
    candle_count: int
    latest_candle_at: str | None
    matched: bool


class OkxDailyScreener:
    def __init__(
        self,
        client: OkxPublicClient | None = None,
        condition: Condition = default_consolidation_condition,
        candle_limit: int = 120,
        request_interval_seconds: float = 0.12,
    ) -> None:
        self.client = client or OkxPublicClient()
        self.condition = condition
        self.candle_limit = candle_limit
        self.request_interval_seconds = request_interval_seconds

    def run(self, inst_types: Iterable[str] = ("SWAP", "FUTURES")) -> list[ScreenerResult]:
        results: list[ScreenerResult] = []
        instruments = self.client.list_contract_instruments(inst_types)
        LOGGER.info("found %d live contracts", len(instruments))
        for index, instrument in enumerate(instruments, start=1):
            try:
                candles = self.client.get_daily_candles(instrument.inst_id, self.candle_limit)
            except Exception:
                LOGGER.exception("failed to fetch candles for %s; continuing", instrument.inst_id)
                continue
            matched = bool(candles and self.condition(candles))
            results.append(build_result(instrument, candles, matched))
            self.client.throttle(self.request_interval_seconds)
            if index % 50 == 0 or index == len(instruments):
                LOGGER.info("processed %d/%d contracts", index, len(instruments))
        return results

    def run_and_save(self, output_dir: str | Path, inst_types: Iterable[str] = ("SWAP", "FUTURES")) -> Path:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
        file_path = output_path / f"okx_daily_contract_screen_{stamp}.csv"
        write_results_csv(file_path, self.run(inst_types))
        return file_path



def build_result(instrument: Instrument, candles: list[DailyCandle], matched: bool) -> ScreenerResult:
    latest = max((candle.timestamp for candle in candles), default=None)
    return ScreenerResult(
        inst_id=instrument.inst_id,
        inst_type=instrument.inst_type,
        base_ccy=instrument.base_ccy,
        quote_ccy=instrument.quote_ccy,
        settle_ccy=instrument.settle_ccy,
        candle_count=len(candles),
        latest_candle_at=latest.isoformat() if latest else None,
        matched=matched,
    )


def write_results_csv(path: Path, results: list[ScreenerResult]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ScreenerResult.__dataclass_fields__.keys()))
        writer.writeheader()
        for result in results:
            writer.writerow(result.__dict__)
