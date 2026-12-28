"""Groq LLM client with structured JSON and text generation support."""

import json
from typing import Any, Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger

logger = get_logger(__name__)


class GroqClient:
    """HTTP client for Groq's OpenAI-compatible chat completions API."""

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_available(self) -> bool:
        return self.settings.groq_configured

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

    def _build_messages(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[list[dict[str, str]]] = None,
    ) -> list[dict[str, str]]:
        messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_prompt})
        return messages

    def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[list[dict[str, str]]] = None,
        temperature: float = 0.1,
    ) -> dict[str, Any]:
        """Request a structured JSON object response from Groq."""
        if not self.is_available:
            raise ExternalServiceError(
                "AI assistant is unavailable: GROQ_API_KEY is not configured in the backend environment."
            )

        url = f"{self.settings.GROQ_BASE_URL.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.GROQ_MODEL,
            "messages": self._build_messages(system_prompt, user_prompt, history),
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }

        try:
            with httpx.Client(timeout=self.settings.GROQ_TIMEOUT_SECONDS) as client:
                response = client.post(url, headers=self._headers(), json=payload)
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            logger.error("Groq API HTTP error: %s", exc.__class__.__name__)
            raise ExternalServiceError("AI assistant could not reach the Groq API. Please try again.") from exc

        try:
            content = data["choices"][0]["message"]["content"]
            return json.loads(content)
        except (KeyError, IndexError, json.JSONDecodeError, TypeError) as exc:
            logger.error("Invalid JSON response from Groq: %s", exc.__class__.__name__)
            raise ExternalServiceError("AI assistant received an invalid structured response.") from exc

    def chat_text(
        self,
        system_prompt: str,
        user_prompt: str,
        history: Optional[list[dict[str, str]]] = None,
        temperature: float = 0.2,
    ) -> str:
        """Request a natural-language response from Groq."""
        if not self.is_available:
            raise ExternalServiceError(
                "AI assistant is unavailable: GROQ_API_KEY is not configured in the backend environment."
            )

        url = f"{self.settings.GROQ_BASE_URL.rstrip('/')}/chat/completions"
        payload = {
            "model": self.settings.GROQ_MODEL,
            "messages": self._build_messages(system_prompt, user_prompt, history),
            "temperature": temperature,
        }

        try:
            with httpx.Client(timeout=self.settings.GROQ_TIMEOUT_SECONDS) as client:
                response = client.post(url, headers=self._headers(), json=payload)
                response.raise_for_status()
                data = response.json()
            return str(data["choices"][0]["message"]["content"]).strip()
        except (httpx.HTTPError, KeyError, IndexError, TypeError) as exc:
            logger.error("Groq API text error: %s", exc.__class__.__name__)
            raise ExternalServiceError("AI assistant is temporarily unavailable. Please try again.") from exc
