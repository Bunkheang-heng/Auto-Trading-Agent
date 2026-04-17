from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from flask import Flask, redirect, render_template, request, url_for

from engine import TraderEngine

app = Flask(__name__, template_folder="../templates")
engine = TraderEngine()


def _safe_json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def _read_lines(file_path: Path, line_count: int = 100) -> list[str]:
    return engine.app_logger.read_recent_lines(file_path, line_count=line_count)


@app.get("/")
def index():
    status: dict[str, Any]
    if engine.is_initialized:
        try:
            status = engine.get_status()
        except Exception as exc:
            status = {"connected": False, "error": str(exc)}
    else:
        status = {"connected": False}

    log_lines = {
        "snapshots": _read_lines(engine.app_logger.snapshots_file, 30),
        "decisions": _read_lines(engine.app_logger.decisions_file, 30),
        "orders": _read_lines(engine.app_logger.orders_file, 30),
        "errors": _read_lines(engine.app_logger.errors_file, 30),
    }
    return render_template(
        "index.html",
        connected=engine.is_initialized,
        status_json=_safe_json(status),
        result_json=None,
        message=None,
        message_type="info",
        execute_trades=engine.config.enable_trading,
        logs=log_lines,
    )


@app.post("/connect")
def connect():
    try:
        account = engine.initialize()
        message = f"Connected. Account server: {account.get('server')}"
        message_type = "success"
    except Exception as exc:
        message = f"Connection failed: {exc}"
        message_type = "error"
    return _render_with_message(message, message_type)


@app.post("/disconnect")
def disconnect():
    engine.shutdown()
    return _render_with_message("Disconnected.", "info")


@app.post("/run-cycle")
def run_cycle():
    execute_trades = request.form.get("execute_trades") == "on"
    wait_for_new_candle = request.form.get("wait_for_new_candle") == "on"
    if not engine.is_initialized:
        return _render_with_message("Connect MT5 first.", "error")

    try:
        result = engine.run_single_cycle(
            execute_trades=execute_trades,
            wait_for_new_candle=wait_for_new_candle,
        )
        return _render_with_message(
            "Cycle completed successfully.",
            "success",
            result_json=_safe_json(result),
            execute_trades=execute_trades,
        )
    except Exception as exc:
        engine.app_logger.log_exception("web-cycle-error", exc)
        return _render_with_message(f"Cycle failed: {exc}", "error", execute_trades=execute_trades)


@app.get("/refresh")
def refresh():
    return redirect(url_for("index"))


def _render_with_message(
    message: str,
    message_type: str,
    result_json: str | None = None,
    execute_trades: bool | None = None,
):
    if engine.is_initialized:
        try:
            status = engine.get_status()
        except Exception as exc:
            status = {"connected": False, "error": str(exc)}
    else:
        status = {"connected": False}

    effective_execute = engine.config.enable_trading if execute_trades is None else execute_trades
    log_lines = {
        "snapshots": _read_lines(engine.app_logger.snapshots_file, 30),
        "decisions": _read_lines(engine.app_logger.decisions_file, 30),
        "orders": _read_lines(engine.app_logger.orders_file, 30),
        "errors": _read_lines(engine.app_logger.errors_file, 30),
    }
    return render_template(
        "index.html",
        connected=engine.is_initialized,
        status_json=_safe_json(status),
        result_json=result_json,
        message=message,
        message_type=message_type,
        execute_trades=effective_execute,
        logs=log_lines,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
