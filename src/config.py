from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def _to_bool(value: str, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class AppConfig:
    sealion_api_key: str
    sealion_model: str
    sealion_url_base: str
    trade_symbol: str
    timeframe: str
    fixed_lot_size: float
    use_model_lot_size: bool
    max_spread_points: int
    enable_trading: bool
    demo_only: bool
    log_dir: Path
    one_position_only: bool
    allow_reversal: bool
    max_slippage_points: int
    confidence_threshold: float
    poll_interval_seconds: int
    candle_count: int


TIMEFRAME_MAP = {
    "M1": 1,
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "H1": 60,
    "H4": 240,
    "D1": 1440,
}


def load_config() -> AppConfig:
    load_dotenv()

    sealion_api_key = os.getenv("SEALION_API_KEY", "").strip()
    if not sealion_api_key:
        raise ValueError("SEALION_API_KEY is required in environment variables.")
    sealion_url_base = os.getenv("SEALION_URL_BASE", "").strip()
    if not sealion_url_base:
        raise ValueError("SEALION_URL_BASE is required in environment variables.")

    trade_symbol = os.getenv("TRADE_SYMBOL", "XAUUSD").strip().upper()
    timeframe = os.getenv("TIMEFRAME", "M5").strip().upper()
    if timeframe not in TIMEFRAME_MAP:
        raise ValueError(f"Unsupported TIMEFRAME '{timeframe}'. Allowed: {list(TIMEFRAME_MAP)}")

    confidence_threshold = float(os.getenv("CONFIDENCE_THRESHOLD", "0.0"))
    if not 0.0 <= confidence_threshold <= 1.0:
        raise ValueError("CONFIDENCE_THRESHOLD must be between 0 and 1.")

    config = AppConfig(
        sealion_api_key=sealion_api_key,
        sealion_model=os.getenv("SEALION_MODEL", "aisingapore/Llama-SEA-LION-v3.5-70B-R").strip(),
        sealion_url_base=sealion_url_base,
        trade_symbol=trade_symbol,
        timeframe=timeframe,
        fixed_lot_size=float(os.getenv("FIXED_LOT_SIZE", "0.01")),
        use_model_lot_size=_to_bool(os.getenv("USE_MODEL_LOT_SIZE"), False),
        max_spread_points=int(os.getenv("MAX_SPREAD_POINTS", "100")),
        enable_trading=_to_bool(os.getenv("ENABLE_TRADING"), True),
        demo_only=_to_bool(os.getenv("DEMO_ONLY"), True),
        log_dir=Path(os.getenv("LOG_DIR", "logs")),
        one_position_only=_to_bool(os.getenv("ONE_POSITION_ONLY"), True),
        allow_reversal=_to_bool(os.getenv("ALLOW_REVERSAL"), False),
        max_slippage_points=int(os.getenv("MAX_SLIPPAGE_POINTS", "20")),
        confidence_threshold=confidence_threshold,
        poll_interval_seconds=int(os.getenv("POLL_INTERVAL_SECONDS", "2")),
        candle_count=int(os.getenv("CANDLE_COUNT", "50")),
    )
    return config
