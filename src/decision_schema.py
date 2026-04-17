from __future__ import annotations

from dataclasses import dataclass
from typing import Any


VALID_ACTIONS = {"BUY", "SELL", "HOLD"}


@dataclass(frozen=True)
class Decision:
    action: str
    confidence: float
    lot_size: float
    stop_loss: float | None
    take_profit: float | None
    reason: str


def _to_optional_float(value: Any, field_name: str) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a number or null.") from exc


def validate_decision(payload: dict[str, Any]) -> Decision:
    missing = {"action", "confidence", "lot_size", "stop_loss", "take_profit", "reason"} - set(payload)
    if missing:
        raise ValueError(f"Missing decision fields: {sorted(missing)}")

    action = str(payload["action"]).upper()
    if action not in VALID_ACTIONS:
        raise ValueError(f"action must be one of {sorted(VALID_ACTIONS)}")

    confidence = float(payload["confidence"])
    if not 0.0 <= confidence <= 1.0:
        raise ValueError("confidence must be between 0 and 1.")

    lot_size = float(payload["lot_size"])
    if lot_size <= 0:
        raise ValueError("lot_size must be > 0.")

    stop_loss = _to_optional_float(payload["stop_loss"], "stop_loss")
    take_profit = _to_optional_float(payload["take_profit"], "take_profit")
    reason = str(payload["reason"]).strip()
    if not reason:
        raise ValueError("reason must be non-empty.")

    return Decision(
        action=action,
        confidence=confidence,
        lot_size=lot_size,
        stop_loss=stop_loss,
        take_profit=take_profit,
        reason=reason,
    )
