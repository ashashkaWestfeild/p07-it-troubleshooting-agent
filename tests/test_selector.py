"""Tests for model-driven tool selection, using fake models. Owner: Tushar."""
import pytest

from app.models import Category, CheckRequest, SessionState
from dialogue.orchestrator import Agent
from memory.store import MemoryStore
from nlu.extractor import Extractor
from nlu.llm_client import LLMUnavailable
from tools.registry import ToolRegistry
from tools.selector import ToolSelector

EXPECTED = CheckRequest(tool="check_vpn", target_id="LAP-102")


def call(name="check_vpn", **arguments):
    return {"function": {"name": name, "arguments": arguments or {"target_id": "LAP-102"}}}


class FakeLLM:
    def __init__(self, calls):
        self.calls = calls

    def generate_tool_calls(self, system, messages, tools):
        return self.calls

    def generate_json(self, system, messages, schema):
        raise LLMUnavailable("extraction is not under test")


class DownLLM(FakeLLM):
    def generate_tool_calls(self, system, messages, tools):
        raise LLMUnavailable("offline")


def select(llm):
    state = SessionState(session_id="s1", user_id="u1", category=Category.VPN,
                         symptoms=["will not connect"], target_id="LAP-102")
    return ToolSelector(llm).select(state, EXPECTED)


def test_valid_model_call_is_used():
    selection = select(FakeLLM([call()]))
    assert (selection.source, selection.request) == ("model", EXPECTED)


def test_arguments_sent_as_json_text_are_accepted():
    raw = {"function": {"name": "check_vpn", "arguments": '{"target_id": "LAP-102"}'}}
    assert select(FakeLLM([raw])).source == "model"


@pytest.mark.parametrize("calls", [
    [],
    [call(), call()],
    [call("run_shell")],
    [call("check_network")],
    [call(target_id="LAP-101")],
    [call(target_id="LAP-102; rm -rf /")],
    [call(target_id="LAP-102", force=True)],
    [{"function": {"name": "check_vpn"}}],
    [{"function": {"name": "check_vpn", "arguments": "not json"}}],
    ["check_vpn"],
])
def test_bad_model_call_falls_back_to_the_policy_request(calls):
    selection = select(FakeLLM(calls))
    assert (selection.source, selection.request) == ("fallback", EXPECTED)
    assert selection.note


def test_model_unavailable_falls_back():
    assert select(DownLLM([])).note == "model unavailable"


@pytest.mark.parametrize("calls, label", [
    ([call()], "[function call by model]"),
    ([call("run_shell")], "[policy fallback: 'run_shell' is not an allowed tool]"),
])
def test_trace_records_who_chose_the_tool(tmp_path, calls, label):
    llm = FakeLLM(calls)
    agent = Agent(MemoryStore(tmp_path / "t.db"), Extractor(llm), ToolRegistry(), ToolSelector(llm))
    result = agent.handle("u1", "s1", "the vpn will not connect on LAP-102")
    assert any(step.action.endswith(label) for step in result.trace)
    assert result.decision.fix_id == "vpn_renew_certificate"
