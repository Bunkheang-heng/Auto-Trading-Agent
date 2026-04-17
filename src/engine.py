from __future__ import annotations

from dataclasses import asdict
from typing import Any

from config import AppConfig, load_config
from executor import TradeExecutor
from llm_engine import LLMEngine
from logger import AppLogger
from market_snapshot import build_market_snapshot
from mt5_connector import MT5Connector
from scheduler import CandleScheduler


def enforce_demo_only(account_info: dict[str, Any], enabled: bool) -> None:
    if not enabled:
        return
    server = str(account_info.get("server", "")).lower()
    if "demo" not in server:
        raise RuntimeError("DEMO_ONLY=true but account server does not appear to be a demo server.")


class TraderEngine:
    def __init__(self, config: AppConfig | None = None) -> None:
        self.config = config or load_config()
        self.app_logger = AppLogger(self.config.log_dir)
        self.llm_engine = LLMEngine(
            api_key=self.config.sealion_api_key,
            model=self.config.sealion_model,
            base_url=self.config.sealion_url_base,
        )
        self.connector: MT5Connector | None = None
        self.executor: TradeExecutor | None = None
        self.scheduler: CandleScheduler | None = None
        self.is_initialized = False

    def initialize(self) -> dict[str, Any]:
        if self.connector is None:
            self.connector = MT5Connector(symbol=self.config.trade_symbol, timeframe=self.config.timeframe)
        if self.executor is None:
            self.executor = TradeExecutor(connector=self.connector, config=self.config)
        if self.scheduler is None:
            self.scheduler = CandleScheduler(poll_interval_seconds=self.config.poll_interval_seconds)

        self.connector.initialize()
        account_info = self.connector.get_account_info()
        enforce_demo_only(account_info, self.config.demo_only)
        self.is_initialized = True
        return account_info

    def shutdown(self) -> None:
        if self.connector is not None:
            self.connector.shutdown()
        self.is_initialized = False

    def get_status(self) -> dict[str, Any]:
        if not self.is_initialized:
            return {"connected": False}
        if self.connector is None:
            return {"connected": False, "error": "Connector not initialized."}
        tick = self.connector.get_tick()
        positions = self.connector.get_positions()
        account = self.connector.get_account_info()
        return {
            "connected": True,
            "symbol": self.config.trade_symbol,
            "timeframe": self.config.timeframe,
            "tick": tick,
            "positions": positions,
            "account": account,
        }

    def run_single_cycle(
        self,
        execute_trades: bool | None = None,
        wait_for_new_candle: bool = True,
    ) -> dict[str, Any]:
        if not self.is_initialized:
            raise RuntimeError("Engine is not initialized.")
        if self.connector is None or self.executor is None or self.scheduler is None:
            raise RuntimeError("Engine components are not initialized.")

        if wait_for_new_candle:
            candle_time = self.scheduler.wait_for_new_closed_candle(self.connector.get_last_closed_candle_time)
        else:
            candle_time = self.connector.get_last_closed_candle_time()
        candles = self.connector.get_candles(self.config.candle_count)
        tick = self.connector.get_tick()
        positions = self.connector.get_positions()
        account_info = self.connector.get_account_info()

        snapshot = build_market_snapshot(
            symbol=self.config.trade_symbol,
            timeframe=self.config.timeframe,
            candles=candles,
            tick=tick,
            account_info=account_info,
            positions=positions,
        )
        self.app_logger.log_snapshot(snapshot)

        decision, prompt, raw_response = self.llm_engine.decide(snapshot)
        self.app_logger.log_decision(
            {
                "symbol": self.config.trade_symbol,
                "timeframe": self.config.timeframe,
                "prompt": prompt,
                "raw_response": raw_response,
                "parsed_decision": asdict(decision),
            }
        )

        should_execute = self.config.enable_trading if execute_trades is None else execute_trades
        if should_execute:
            execution_result = self.executor.execute(decision, candle_time)
        else:
            execution_result = {"status": "skipped", "reason": "trading-disabled"}

        self.app_logger.log_order(
            {
                "symbol": self.config.trade_symbol,
                "timeframe": self.config.timeframe,
                "decision": asdict(decision),
                "execution_result": execution_result,
            }
        )
        return {
            "candle_time": candle_time,
            "snapshot": snapshot,
            "decision": asdict(decision),
            "raw_response": raw_response,
            "execution_result": execution_result,
        }
