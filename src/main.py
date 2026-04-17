from __future__ import annotations

import time

from engine import TraderEngine
from mt5_connector import MT5ConnectorError


def run() -> None:
    engine = TraderEngine()

    try:
        engine.initialize()

        while True:
            try:
                engine.run_single_cycle()
            except Exception as loop_error:
                engine.app_logger.log_exception("cycle-error", loop_error)
                time.sleep(engine.config.poll_interval_seconds)
    except MT5ConnectorError as conn_error:
        engine.app_logger.log_exception("startup-error", conn_error)
        raise
    finally:
        engine.shutdown()


if __name__ == "__main__":
    run()
