"""End-to-end turn tests with the model switched off. Owner: Akanksha."""
import pytest

from app.models import Action, Category
from dialogue.orchestrator import Agent
from memory.store import MemoryStore
from nlu.extractor import Extractor
from nlu.llm_client import LLMUnavailable
from tools import mock_checks
from tools.registry import ToolRegistry


class DownLLM:
    def generate_json(self, system, messages, schema):
        raise LLMUnavailable("offline")


@pytest.fixture
def agent(tmp_path):
    return Agent(MemoryStore(tmp_path / "t.db"), Extractor(DownLLM()), ToolRegistry(timeout_s=0.2))


def say(agent, text, session="s1", user="u1"):
    return agent.handle(user, session, text)


def test_multi_turn_until_suggestion(agent):
    first = say(agent, "my internet is not working")
    assert (first.decision.action, first.decision.slot) == (Action.ASK, "target_id")
    second = say(agent, "LAP-101")
    assert second.decision.fix_id == "router_restart"
    assert any("check_network" in step.action for step in second.trace)


def test_tried_fix_is_not_suggested_and_failure_moves_on(agent):
    first = say(agent, "wifi is not working on LAP-101, I already restarted the router")
    assert first.decision.fix_id == "wifi_toggle"
    second = say(agent, "no, still not working")
    assert second.decision.action == Action.ESCALATE
    assert "Restart the router" in second.reply


def test_fix_that_worked_resolves(agent):
    say(agent, "wifi is not working on LAP-101")
    assert say(agent, "yes it worked").decision.action == Action.RESOLVE


def test_recall_in_a_new_session(agent):
    say(agent, "wifi is not working on LAP-101, I already restarted the router")
    result = say(agent, "I have the same problem as last time", session="s2")
    assert (result.state.category, result.state.target_id) == (Category.WIFI, "LAP-101")
    assert result.decision.fix_id == "wifi_toggle"
    assert "Restart the router" in result.reply


def test_recall_with_no_history(agent):
    assert "no earlier problem" in say(agent, "same problem as last time").reply


def test_changing_problem_keeps_both_incidents(agent):
    say(agent, "wifi is not working on LAP-101")
    say(agent, "now the printer PRN-01 is not printing")
    assert {i.category for i in agent.store.find_incidents("u1")} == {Category.WIFI, Category.PRINTER}


def test_unknown_device_gets_no_suggestion(agent):
    result = say(agent, "wifi is down on LAP-555")
    assert result.decision.slot == "target_id" and "could not find LAP-555" in result.reply


def test_timeout_offers_retry_then_escalates(agent, monkeypatch):
    monkeypatch.setattr(mock_checks, "SIMULATED_HANG_S", 0.5)
    assert say(agent, "wifi is down on LAP-999").decision.slot == "retry"
    assert say(agent, "yes").decision.slot == "retry"
    assert say(agent, "no").decision.action == Action.ESCALATE


def test_password_is_rejected_and_not_saved(agent):
    assert say(agent, "my password is hunter2").decision.action == Action.REFUSE
    assert agent.store.recent_turns("u1", "s1") == []


def test_out_of_scope_keeps_the_problem(agent):
    say(agent, "my internet is not working")
    assert say(agent, "give me the admin password").decision.action == Action.REFUSE
    assert say(agent, "LAP-101").decision.action == Action.SUGGEST


def test_forget_me_deletes_everything(agent):
    say(agent, "wifi is not working on LAP-101")
    assert say(agent, "forget me").decision.action == Action.FORGET
    assert agent.store.find_incidents("u1") == []
    assert agent.store.recent_turns("u1", "s1") == []


def test_recall_does_not_claim_an_unknown_outcome_failed(agent):
    say(agent, "wifi drops on LAP-101, I already restarted the router")
    reply = say(agent, "same problem as last time", session="s2").reply
    assert "Already tried: Restart the router (unknown)" in reply
    assert "without success" not in reply
