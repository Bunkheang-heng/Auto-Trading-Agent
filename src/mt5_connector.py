from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

try:
    import MetaTrader5 as mt5
except ImportError:  # pragma: no cover - depends on host platform/wheels
    mt5 = None

from config import TIMEFRAME_MAP


class MT5ConnectorError(RuntimeError):
    pass


@dataclass(frozen=True)
class Candle:
    time: int
    open: float
    high: float
    low: float
    close: float
    tick_volume: int
    spread: int
    real_volume: int

    def as_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["time_iso"] = datetime.fromtimestamp(self.time, tz=timezone.utc).isoformat()
        return data


class MT5Connector:
    def __init__(self, symbol: str, timeframe: str) -> None:
        if mt5 is None:
            raise MT5ConnectorError(
                "MetaTrader5 Python package is unavailable on this platform. "
                "Run this bot where MetaTrader5 wheel is supported (typically Windows), "
                "or use an MT5 bridge service from macOS."
            )
        self.symbol = symbol
        self.timeframe_label = timeframe
        self.timeframe = self._resolve_timeframe(timeframe)

    def _resolve_timeframe(self, timeframe: str) -> int:
        mt5_value = getattr(mt5, f"TIMEFRAME_{timeframe}", None)
        if mt5_value is not None:
            return mt5_value
        if timeframe in TIMEFRAME_MAP:
            attr = f"TIMEFRAME_M{TIMEFRAME_MAP[timeframe]}"
            mt5_value = getattr(mt5, attr, None)
            if mt5_value is not None:
                return mt5_value
        raise MT5ConnectorError(f"Unsupported MT5 timeframe: {timeframe}")

    def initialize(self) -> None:
        if not mt5.initialize():
            code, message = mt5.last_error()
            raise MT5ConnectorError(f"MT5 initialize failed: [{code}] {message}")
        if not self.ensure_symbol():
            raise MT5ConnectorError(f"Symbol '{self.symbol}' is not available in MT5.")

    def shutdown(self) -> None:
        mt5.shutdown()

    def ensure_symbol(self) -> bool:
        info = mt5.symbol_info(self.symbol)
        if info is None:
            return False
        if not info.visible:
            return bool(mt5.symbol_select(self.symbol, True))
        return True

    def get_account_info(self) -> dict[str, Any]:
        account = mt5.account_info()
        if account is None:
            raise MT5ConnectorError("Unable to fetch MT5 account info.")
        return account._asdict()

    def get_symbol_info(self) -> dict[str, Any]:
        info = mt5.symbol_info(self.symbol)
        if info is None:
            raise MT5ConnectorError(f"Unable to fetch symbol info for {self.symbol}.")
        return info._asdict()

    def get_tick(self) -> dict[str, Any]:
        tick = mt5.symbol_info_tick(self.symbol)
        if tick is None:
            raise MT5ConnectorError(f"Unable to fetch tick for {self.symbol}.")
        return tick._asdict()

    def get_candles(self, count: int) -> list[Candle]:
        rates = mt5.copy_rates_from_pos(self.symbol, self.timeframe, 0, count)
        if rates is None or len(rates) == 0:
            raise MT5ConnectorError("Unable to fetch candle data from MT5.")
        return [Candle(**dict(zip(rates.dtype.names, row))) for row in rates]

    def get_positions(self) -> list[dict[str, Any]]:
        positions = mt5.positions_get(symbol=self.symbol)
        if positions is None:
            return []
        return [position._asdict() for position in positions]

    def get_last_closed_candle_time(self) -> int:
        candles = self.get_candles(3)
        if len(candles) < 2:
            raise MT5ConnectorError("Not enough candles to detect a close.")
        return candles[-2].time

    def close_position(self, position: dict[str, Any], deviation: int) -> dict[str, Any]:
        tick = self.get_tick()
        is_buy = position["type"] == mt5.POSITION_TYPE_BUY
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.symbol,
            "position": position["ticket"],
            "volume": float(position["volume"]),
            "type": mt5.ORDER_TYPE_SELL if is_buy else mt5.ORDER_TYPE_BUY,
            "price": tick["bid"] if is_buy else tick["ask"],
            "deviation": deviation,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
            "comment": "xauusd-llm-close",
        }
        result = mt5.order_send(request)
        if result is None:
            raise MT5ConnectorError("MT5 order_send returned None while closing position.")
        return result._asdict()

    def send_market_order(
        self,
        side: str,
        lot_size: float,
        sl: float | None,
        tp: float | None,
        deviation: int,
        comment: str = "xauusd-llm",
    ) -> dict[str, Any]:
        tick = self.get_tick()
        if side == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
            price = tick["ask"]
        elif side == "SELL":
            order_type = mt5.ORDER_TYPE_SELL
            price = tick["bid"]
        else:
            raise MT5ConnectorError(f"Unsupported order side: {side}")

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": self.symbol,
            "volume": lot_size,
            "type": order_type,
            "price": price,
            "deviation": deviation,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
            "comment": comment,
        }
        if sl is not None:
            request["sl"] = sl
        if tp is not None:
            request["tp"] = tp

        result = mt5.order_send(request)
        if result is None:
            raise MT5ConnectorError("MT5 order_send returned None.")
        return {"request": request, "result": result._asdict()}
