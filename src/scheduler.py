from __future__ import annotations

import time
from typing import Callable


class CandleScheduler:
    def __init__(self, poll_interval_seconds: int) -> None:
        self.poll_interval_seconds = poll_interval_seconds
        self._last_processed_candle_time: int | None = None

    def wait_for_new_closed_candle(self, get_last_closed_candle_time: Callable[[], int]) -> int:
        while True:
            closed_time = get_last_closed_candle_time()
            if self._last_processed_candle_time is None:
                self._last_processed_candle_time = closed_time
                return closed_time
            if closed_time > self._last_processed_candle_time:
                self._last_processed_candle_time = closed_time
                return closed_time
            time.sleep(self.poll_interval_seconds)
