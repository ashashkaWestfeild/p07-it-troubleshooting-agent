"""Thin client for the local Ollama server. Owner: Akash."""
import json
import logging
import time

import httpx

from app import config

log = logging.getLogger(__name__)


class LLMUnavailable(RuntimeError):
    """Ollama is down, timed out, or did not return usable JSON."""


class LLMClient:
    def __init__(self, url: str = config.OLLAMA_URL, model: str = config.OLLAMA_MODEL,
                 timeout_s: float = config.LLM_TIMEOUT_S):
        self.url = url
        self.model = model
        self.timeout_s = timeout_s
        self.last_latency_s: float | None = None

    def generate_json(self, system: str, messages: list[dict], schema: dict) -> dict:
        """Call /api/chat with the JSON schema as `format` and return the parsed object."""
        message = self._chat(system, messages, {"format": schema})
        try:
            result = json.loads(message["content"])
        except (KeyError, TypeError, ValueError) as error:
            raise LLMUnavailable(f"{type(error).__name__}: {error}") from error
        if not isinstance(result, dict):
            raise LLMUnavailable("the model did not return a JSON object")
        return result

    def generate_tool_calls(self, system: str, messages: list[dict], tools: list[dict]) -> list:
        """Offer the tools to the model and return the calls it asks for (may be empty).

        The calls are untrusted: the caller must validate them before running anything.
        """
        message = self._chat(system, messages, {"tools": tools})
        calls = message.get("tool_calls") or []
        if not isinstance(calls, list):
            raise LLMUnavailable("tool_calls is not a list")
        return calls

    def _chat(self, system: str, messages: list[dict], extra: dict) -> dict:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,  # these tasks do not need reasoning; this cuts latency
            "options": {"temperature": 0},
            **extra,
        }
        start = time.perf_counter()
        try:
            response = httpx.post(f"{self.url}/api/chat", json=payload, timeout=self.timeout_s)
            response.raise_for_status()
            message = response.json()["message"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise LLMUnavailable(f"{type(error).__name__}: {error}") from error
        finally:
            self.last_latency_s = time.perf_counter() - start
            log.info("llm model=%s latency=%.2fs", self.model, self.last_latency_s)
        if not isinstance(message, dict):
            raise LLMUnavailable("the reply has no message object")
        return message
