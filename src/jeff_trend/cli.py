from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

import time
from datetime import datetime
from zoneinfo import ZoneInfo

from .config import AppConfig
from .screener import OkxDailyScreener

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OKX daily contract consolidation screener")
    parser.add_argument("--config", default="config.example.yml", help="YAML config path")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("run-once", help="Run the screener immediately and write today's CSV")
    subparsers.add_parser("schedule", help="Run the screener every day at config.run_time")
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = build_parser().parse_args(argv)
    config = AppConfig.from_file(args.config)

    if args.command == "run-once":
        path = run_once(config)
        LOGGER.info("wrote %s", path)
        return

    if args.command == "schedule":
        schedule(config)


def run_once(config: AppConfig) -> str:
    screener = OkxDailyScreener(
        candle_limit=config.candle_limit,
        request_interval_seconds=config.request_interval_seconds,
    )
    return str(screener.run_and_save(config.output_dir, config.inst_types))


def schedule(config: AppConfig) -> None:
    hour, minute = parse_run_time(config.run_time)
    timezone = ZoneInfo(config.timezone)
    LOGGER.info("scheduled daily OKX screen at %s %s", config.run_time, config.timezone)
    last_run_date = None
    while True:
        now = datetime.now(timezone)
        if now.hour == hour and now.minute == minute and now.date() != last_run_date:
            run_once(config)
            last_run_date = now.date()
        time.sleep(30)


def parse_run_time(value: str) -> tuple[int, int]:
    hour_text, minute_text = value.split(":", maxsplit=1)
    hour, minute = int(hour_text), int(minute_text)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("run_time must be HH:MM in 24-hour time")
    return hour, minute

if __name__ == "__main__":
    main()
