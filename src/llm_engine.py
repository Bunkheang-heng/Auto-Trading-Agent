from __future__ import annotations

import json
from typing import Any

import requests

from decision_schema import Decision, validate_decision


SYSTEM_PROMPT = """You are an autonomous demo trading decision engine.
You only trade XAUUSD on M5.
Your output must be valid JSON only, with no markdown and no extra text.
Allowed actions: BUY, SELL, HOLD.
Choose HOLD when uncertainty is meaningful or signal quality is weak.
Keep reason concise.
"""


class LLMEngine:
    def __init__(self, api_key: str, model: str, base_url: str) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.strip()

    def _build_user_prompt(self, snapshot: dict[str, Any]) -> str:
        return (
            "Analyze the market snapshot and return one JSON object with fields: "
            "action, confidence, lot_size, stop_loss, take_profit, reason.\n"
            "Rules:\n"
            "- action must be BUY, SELL, or HOLD\n"
            "- confidence is a float in [0,1]\n"
            "- lot_size > 0\n"
            "- stop_loss and take_profit are numbers or null\n"
            "- reason must be short\n\n"
            f"Snapshot:\n{json.dumps(snapshot, separators=(',', ':'))}"
        )

    def _extract_json_object(self, content: str) -> str:
        content = content.strip()
        if content.startswith("{") and content.endswith("}"):
            return content

        start = content.find("{")
        end = content.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise ValueError("Model output does not contain a JSON object.")
        return content[start : end + 1]

    def decide(self, snapshot: dict[str, Any]) -> tuple[Decision, str, str]:
        prompt = self._build_user_prompt(snapshot)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        base_payload = {
            "model": self.model,
            "temperature": 0.1,
            "max_completion_tokens": 400,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
        }

        # SeaLion is OpenAI-compatible, but some models may not support response_format.
        response = requests.post(
            self.base_url,
            headers=headers,
            json={**base_payload, "response_format": {"type": "json_object"}},
            timeout=60,
        )
        if response.status_code >= 400:
            response = requests.post(self.base_url, headers=headers, json=base_payload, timeout=60)
            if response.status_code >= 400:
                raise RuntimeError(f"SeaLion API error [{response.status_code}]: {response.text}")

        completion = response.json()
        raw_response = completion.get("choices", [{}])[0].get("message", {}).get("content", "{}")
        if not isinstance(raw_response, str):
            raw_response = json.dumps(raw_response)

        parsed = json.loads(self._extract_json_object(raw_response))
        decision = validate_decision(parsed)
        return decision, prompt, raw_response
