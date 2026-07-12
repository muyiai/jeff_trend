from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    output_dir: str = "data/screens"
    timezone: str = "UTC"
    run_time: str = "00:30"
    candle_limit: int = 120
    request_interval_seconds: float = 0.12
    inst_types: tuple[str, ...] = ("SWAP", "FUTURES")

    @classmethod
    def from_file(cls, path: str | Path) -> "AppConfig":
        data = parse_simple_yaml(Path(path).read_text(encoding="utf-8"))
        if "inst_types" in data:
            data["inst_types"] = tuple(data["inst_types"])
        return cls(**data)


def parse_simple_yaml(text: str) -> dict[str, object]:
    """Parse the small key/list config shape used by config.example.yml."""
    result: dict[str, object] = {}
    current_list_key: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.split("#", maxsplit=1)[0].rstrip()
        if not line:
            continue
        stripped = line.strip()
        if stripped.startswith("-") and current_list_key:
            result.setdefault(current_list_key, [])
            assert isinstance(result[current_list_key], list)
            result[current_list_key].append(_coerce(stripped[1:].strip()))
            continue
        key, value = stripped.split(":", maxsplit=1)
        current_list_key = key if not value.strip() else None
        result[key] = [] if current_list_key else _coerce(value.strip())
    return result


def _coerce(value: str) -> object:
    value = value.strip('"\'')
    if value.isdigit():
        return int(value)
    try:
        return float(value)
    except ValueError:
        return value
