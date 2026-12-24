"""Thin Google Gemini client returning parsed JSON for Phase 3 generators."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Optional

_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)
_TRAILING_COMMA_RE = re.compile(r",\s*([}\]])")
_DEFAULT_FALLBACK_MODELS = (
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-latest",
    "gemini-2.5-flash",
)


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from raw LLM output, stripping fences and fixing trailing commas."""
    text = raw_text.strip()
    if match := _JSON_FENCE_RE.search(text):
        text = match.group(1).strip()
    # Slice outermost JSON object if surrounded by stray text
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace > first_brace:
        text = text[first_brace : last_brace + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        cleaned = _TRAILING_COMMA_RE.sub(r"\1", text)
        return json.loads(cleaned)


def _is_retryable_error(exc: Exception) -> bool:
    if isinstance(exc, (json.JSONDecodeError, ValueError)):
        return True
    msg = str(exc).upper()
    return any(
        tok in msg
        for tok in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "OVERLOADED", "404", "NOT_FOUND")
    )


class GeminiJSONClient:
    """Wrapper around google-genai SDK with automatic retry and model fallback."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ) -> None:
        self.api_key = (api_key or os.getenv("GOOGLE_API_KEY", "")).strip()
        primary = (
            model_name or os.getenv("GEMINI_LLM_MODEL", "gemini-3.5-flash")
        ).strip()
        self.model_name = primary
        self.model_candidates: list[str] = [primary]
        for candidate in _DEFAULT_FALLBACK_MODELS:
            if candidate not in self.model_candidates:
                self.model_candidates.append(candidate)

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, Any]:
        """Call Gemini with retry + fallback across models and return parsed JSON dict."""
        if not self.is_configured:
            raise RuntimeError("GOOGLE_API_KEY is not set.")

        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)
        last_error: Optional[Exception] = None

        for model in self.model_candidates:
            for attempt in range(1, 3):
                try:
                    response = client.models.generate_content(
                        model=model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=0.2,
                            max_output_tokens=24576,
                            response_mime_type="application/json",
                        ),
                    )
                    raw = response.text or ""
                    data = extract_json_payload(raw)
                    if not isinstance(data, dict):
                        raise ValueError("Expected JSON object from Gemini response.")
                    self.model_name = model
                    return data
                except Exception as exc:  # noqa: BLE001
                    last_error = exc
                    if not _is_retryable_error(exc):
                        raise
                    if "404" in str(exc) or "NOT_FOUND" in str(exc).upper():
                        break
                    if attempt == 1:
                        time.sleep(2.0)
            # Move to next fallback model on transient 503/429 or malformed JSON

        raise RuntimeError(
            f"Could not get a valid response from Gemini right now ({last_error}). "
            "Please try again."
        ) from last_error
