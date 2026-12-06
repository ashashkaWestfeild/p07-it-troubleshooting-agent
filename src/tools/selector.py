"""Model-driven function calling with validation. Owner: Tushar.

The policy decides THAT a check is needed. The model then picks the tool and its
arguments from the tool schemas. The call runs only if it passes validation;
otherwise the policy's own request is used and the reason is recorded.
"""
import json
from dataclasses import dataclass
from typing import Literal

from pydantic import ValidationError

from app.models import CheckRequest, SessionState
from nlu.llm_client import LLMClient, LLMUnavailable
from tools.schemas import TOOLS, describe_tools

SYSTEM = """You run diagnostic checks for an IT helpdesk.
Call exactly one of the provided tools for the problem described.
Use only the device ID given. Do not answer in text."""


@dataclass
class Selection:
    request: CheckRequest
    source: Literal["model", "fallback"]
    note: str = ""


def validate_call(calls: list, expected: CheckRequest) -> tuple[CheckRequest | None, str]:
    """Return (request, "") if the model's call is acceptable, else (None, reason)."""
    if len(calls) != 1:
        return None, f"expected one tool call, got {len(calls)}"
    try:
        function = calls[0]["function"]
        name, arguments = function["name"], function["arguments"]
        if isinstance(arguments, str):
            arguments = json.loads(arguments)
        if name not in TOOLS:
            return None, f"{name!r} is not an allowed tool"
        target_id = TOOLS[name][0].model_validate(arguments).target_id
    except (KeyError, TypeError, ValueError, ValidationError):
        return None, "the call or its arguments are malformed"
    if name != expected.tool:
        return None, f"{name} does not fit this problem"
    if target_id != expected.target_id:
        return None, f"{target_id} is not the device the user gave"
    return CheckRequest(tool=name, target_id=target_id), ""


class ToolSelector:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def select(self, state: SessionState, expected: CheckRequest) -> Selection:
        """Ask the model to call a tool. `expected` is the policy's own request."""
        problem = (f"Problem area: {state.category.value}\n"
                   f"Symptoms: {'; '.join(state.symptoms)}\n"
                   f"Device ID: {expected.target_id}")
        try:
            calls = self.llm.generate_tool_calls(
                SYSTEM, [{"role": "user", "content": problem}], describe_tools())
        except LLMUnavailable:
            return Selection(expected, "fallback", "model unavailable")
        request, reason = validate_call(calls, expected)
        if request is None:
            return Selection(expected, "fallback", reason)
        return Selection(request, "model")
