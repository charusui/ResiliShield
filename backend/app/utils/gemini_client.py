"""
gemini_client.py — Centralized Gemini API wrapper with retries, timeouts,
and defensive JSON parsing. All agents use this module exclusively.
"""

import json
import os
import re
import time
import logging
from typing import Optional

import google.generativeai as genai
from google.generativeai.types import GenerationConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

_GEMINI_KEY: Optional[str] = None
_PRO_MODEL: Optional[genai.GenerativeModel] = None
_FLASH_MODEL: Optional[genai.GenerativeModel] = None

MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 1.5


def init_gemini() -> None:
    """
    Initialize the Gemini client from environment variables.
    Raises a clear RuntimeError if the API key is missing.
    """
    global _GEMINI_KEY, _PRO_MODEL, _FLASH_MODEL

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "[ERROR] GEMINI_API_KEY environment variable is not set.\n"
            "  1. Copy backend/.env.example to backend/.env\n"
            "  2. Set GEMINI_API_KEY=<your_key> in backend/.env\n"
            "  3. Get a free key at: https://aistudio.google.com/app/apikey"
        )

    _GEMINI_KEY = api_key
    genai.configure(api_key=api_key)

    pro_model_name = os.getenv("GEMINI_PRO_MODEL", "gemini-2.0-flash")
    flash_model_name = os.getenv("GEMINI_FLASH_MODEL", "gemini-2.0-flash")

    _PRO_MODEL = genai.GenerativeModel(pro_model_name)
    _FLASH_MODEL = genai.GenerativeModel(flash_model_name)

    logger.info(
        "Gemini initialized — pro=%s, flash=%s", pro_model_name, flash_model_name
    )


def is_initialized() -> bool:
    return _GEMINI_KEY is not None and bool(_GEMINI_KEY)


# ---------------------------------------------------------------------------
# Core call helpers
# ---------------------------------------------------------------------------


def _call_model(
    model: genai.GenerativeModel,
    prompt: str,
    temperature: float = 0.3,
) -> str:
    """
    Raw call to a Gemini model with retries.
    Returns the text response string.
    Raises RuntimeError after exhausting retries.
    """
    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_RETRIES + 2):  # +2 so we try MAX_RETRIES+1 times
        try:
            response = model.generate_content(
                prompt,
                generation_config=GenerationConfig(temperature=temperature),
                request_options={"timeout": 30},
            )
            # Safety: make sure we got text back
            if not response.candidates:
                raise ValueError("Gemini returned no candidates")
            text = response.candidates[0].content.parts[0].text
            return text
        except Exception as exc:
            last_error = exc
            logger.warning(
                "Gemini call attempt %d/%d failed: %s",
                attempt,
                MAX_RETRIES + 1,
                exc,
            )
            if attempt <= MAX_RETRIES:
                time.sleep(RETRY_DELAY_SECONDS * attempt)

    raise RuntimeError(f"Gemini call failed after {MAX_RETRIES + 1} attempts: {last_error}")


def call_pro(prompt: str, temperature: float = 0.3) -> str:
    """Call the Pro model (for reasoning-heavy tasks)."""
    if _PRO_MODEL is None:
        raise RuntimeError("Gemini not initialized. Call init_gemini() first.")
    return _call_model(_PRO_MODEL, prompt, temperature)


def call_flash(prompt: str, temperature: float = 0.1) -> str:
    """Call the Flash model (for fast extraction/translation tasks)."""
    if _FLASH_MODEL is None:
        raise RuntimeError("Gemini not initialized. Call init_gemini() first.")
    return _call_model(_FLASH_MODEL, prompt, temperature)


# ---------------------------------------------------------------------------
# Defensive JSON parsing
# ---------------------------------------------------------------------------


def parse_json_response(raw: str, fallback: dict) -> dict:
    """
    Robustly extract a JSON object from an LLM response.
    Handles markdown code fences, leading/trailing prose, and partial JSON.
    Returns `fallback` if parsing ultimately fails.
    """
    # Strip markdown fences  ```json ... ``` or ``` ... ```
    text = re.sub(r"```(?:json)?\s*", "", raw).replace("```", "").strip()

    # Try direct parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Try to find a JSON object or array with regex
    match = re.search(r"\{[\s\S]*\}", text)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass

    # Log and return fallback
    logger.warning(
        "Could not parse JSON from LLM response; using fallback.\nRaw: %s",
        raw[:400],
    )
    return fallback


def parse_json_response_safe(raw: str, fallback: dict) -> dict:
    """Same as parse_json_response but never raises."""
    try:
        return parse_json_response(raw, fallback)
    except Exception:
        return fallback
