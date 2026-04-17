from __future__ import annotations

from typing import Any

from config import AppConfig
from decision_schema import Decision
from mt5_connector import MT5Connector


class TradeExecutor:
    def __init__(self, connector: MT5Connector, config: AppConfig) -> None:
        self.connector = connector
        self.config = config
        self._last_executed_candle_time: int | None = None

    def _resolve_lot_size(self, decision: Decision) -> float:
        if self.config.use_model_lot_size:
            return decision.lot_size
        return self.config.fixed_lot_size

    def _position_direction(self, position: dict[str, Any]) -> str:
        # MT5 position type is commonly 0=BUY, 1=SELL.
        return "BUY" if int(position["type"]) == 0 else "SELL"

    def execute(self, decision: Decision, candle_time: int) -> dict[str, Any]:
        if candle_time == self._last_executed_candle_time:
            return {"status": "skipped", "reason": "duplicate-candle"}
        self._last_executed_candle_time = candle_time

        if decision.confidence < self.config.confidence_threshold:
            return {"status": "skipped", "reason": "below-confidence-threshold"}

        if decision.action == "HOLD":
            return {"status": "skipped", "reason": "hold-signal"}

        tick = self.connector.get_tick()
        spread_points = int(round((float(tick["ask"]) - float(tick["bid"])) / float(tick["point"])))
        if spread_points > self.config.max_spread_points:
            return {"status": "skipped", "reason": f"spread-too-high:{spread_points}"}

        positions = self.connector.get_positions()
        if self.config.one_position_only and positions:
            current = positions[0]
            current_direction = self._position_direction(current)
            if current_direction == decision.action:
                return {"status": "skipped", "reason": "existing-same-direction-position"}
            if not self.config.allow_reversal:
                return {"status": "skipped", "reason": "reversal-disabled"}
            close_result = self.connector.close_position(current, self.config.max_slippage_points)
        else:
            close_result = None

        lot_size = self._resolve_lot_size(decision)
        order_result = self.connector.send_market_order(
            side=decision.action,
            lot_size=lot_size,
            sl=decision.stop_loss,
            tp=decision.take_profit,
            deviation=self.config.max_slippage_points,
        )
        return {
            "status": "sent",
            "decision_action": decision.action,
            "lot_size": lot_size,
            "close_result": close_result,
            "order_result": order_result,
        }
