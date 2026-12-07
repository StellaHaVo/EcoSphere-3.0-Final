"""Google Gemini tutor integration for EcoSphere.

The tutor explains the existing simulation output. It never updates or
recalculates population values. API calls run in a worker thread managed by ui.py.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from content_loader import load_ecosystem_story

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

DEFAULT_MODEL = "gemini-3.8-flash"
_NUMBER_PATTERN = re.compile(r"(?<![A-Za-z])(?P<number>\d[\d,]*(?:\.\d+)?)(?P<percent>\s*%)?")


class TutorConfigurationError(RuntimeError):
    """Raised when Gemini is not configured or the SDK is unavailable."""


class TutorRequestError(RuntimeError):
    """Raised when a Gemini request fails or returns no usable text."""


class GeminiTutor:
    """Small wrapper around the Google Gen AI SDK's Interactions API."""

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = (api_key or os.getenv("GEMINI_API_KEY", "")).strip()
        self.model = (model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)).strip()
        self._client = None

    @property
    def is_configured(self) -> bool:
        """Return whether a non-example API key is available."""
        placeholder_values = {
            "", "your_key", "your_api_key", "your_actual_key_here",
            "your_google_ai_studio_api_key",
        }
        return self.api_key.casefold() not in placeholder_values

    def _get_client(self):
        """Create the SDK client lazily, only when the user asks the tutor."""
        if not self.is_configured:
            raise TutorConfigurationError(
                "Gemini is not configured. Copy .env.example to .env and add your "
                "Google AI Studio key to GEMINI_API_KEY. The simulator works without it."
            )
        if self._client is None:
            try:
                from google import genai
            except ImportError as exc:
                raise TutorConfigurationError(
                    "The Google Gen AI SDK is not installed. Run: "
                    "python -m pip install -r requirements.txt"
                ) from exc
            try:
                self._client = genai.Client(api_key=self.api_key)
            except Exception as exc:
                raise TutorConfigurationError(
                    f"Could not initialize the Gemini client: {exc}"
                ) from exc
        return self._client

    @staticmethod
    def _format_history(history: list[dict[str, str]] | None) -> str:
        """Format a bounded amount of recent chat history for continuity."""
        if not history:
            return "No earlier tutor conversation."
        lines = []
        for message in history[-8:]:
            role = message.get("role", "user").upper()
            text = str(message.get("text", "")).strip()
            if text:
                lines.append(f"{role}: {text[:1200]}")
        return "\n".join(lines) if lines else "No earlier tutor conversation."

    @staticmethod
    def _normalized_number(value: str, is_percent: bool = False) -> float:
        """Normalize a numeric token; percentages are converted to fractions."""
        number = float(value.replace(",", ""))
        if is_percent:
            number /= 100.0
        return round(number, 8)

    @classmethod
    def _numeric_values(cls, text: str) -> set[float]:
        """Extract numeric values from a text snapshot for response grounding."""
        values: set[float] = set()
        for match in _NUMBER_PATTERN.finditer(text):
            values.add(cls._normalized_number(
                match.group("number"), bool(match.group("percent"))
            ))
        return values

    @classmethod
    def _reject_unsupported_numbers(cls, response: str, context_json: str) -> None:
        """Reject AI responses containing numeric claims absent from the snapshot.

        Percentage forms are normalized (for example, 25% matches a recorded
        0.25 model modifier). This is a conservative guard against fabricated
        simulation counts; explanatory prose without numbers is unaffected.
        """
        allowed = cls._numeric_values(context_json)
        unsupported = []
        for match in _NUMBER_PATTERN.finditer(response):
            value = cls._normalized_number(
                match.group("number"), bool(match.group("percent"))
            )
            if value not in allowed:
                unsupported.append(match.group(0).strip())
        if unsupported:
            raise TutorRequestError(
                "Gemini returned a numeric claim that could not be verified "
                "against EcoSphere's recorded data. The response was withheld "
                "to avoid showing invented simulation values. Please ask for a "
                "qualitative explanation or try again."
            )

    def answer(
        self,
        question: str,
        simulation_context: dict[str, Any],
        conversation_history: list[dict[str, str]] | None = None,
    ) -> str:
        """Ask Gemini to explain a question using the supplied run snapshot."""
        question = str(question).strip()
        if not question:
            raise ValueError("Enter a question for the AI Tutor.")
        if len(question) > 1500:
            raise ValueError("Please keep your question under 1,500 characters.")
        if not isinstance(simulation_context, dict):
            raise TypeError("Simulation context must be a dictionary.")

        client = self._get_client()
        context_json = json.dumps(
            simulation_context,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        )
        prompt = (
            "AUTHORITATIVE ECOSPHERE SIMULATION SNAPSHOT (JSON):\n"
            f"{context_json}\n\n"
            "RECENT CONVERSATION:\n"
            f"{self._format_history(conversation_history)}\n\n"
            "CURRENT STUDENT QUESTION:\n"
            f"{question}\n\n"
            "Answer as an educational biology tutor. For claims about this run, "
            "use only the supplied snapshot. Do not create missing simulation data."
        )

        try:
            # The current Google Gen AI SDK recommends the Interactions API for
            # new integrations. The model name can be changed in the .env file.
            interaction = client.interactions.create(
                model=self.model,
                input=prompt,
                system_instruction=load_ecosystem_story()["tutor_system_instruction"],
                generation_config={
                    "temperature": 0.25,
                    "max_output_tokens": 1200,
                    "thinking_level": "low",
                },
            )
            response_text = getattr(interaction, "output_text", None)
            if not response_text or not str(response_text).strip():
                raise TutorRequestError(
                    "Gemini returned an empty response. Please try asking in a different way."
                )
            response_text = str(response_text).strip()
            if simulation_context.get("simulation_completed"):
                self._reject_unsupported_numbers(response_text, context_json)
            return response_text
        except TutorRequestError:
            raise
        except Exception as exc:
            message = str(exc).strip() or exc.__class__.__name__
            raise TutorRequestError(
                "Gemini could not complete the request. Check your internet connection, "
                "API key, model access, and Google AI Studio usage limits. "
                f"Details: {message}"
            ) from exc

    def close(self) -> None:
        """Release the SDK client's HTTP resources when the application exits."""
        if self._client is not None:
            close_method = getattr(self._client, "close", None)
            if callable(close_method):
                close_method()
            self._client = None
