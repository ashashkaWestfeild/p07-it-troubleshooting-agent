"""Tests for NLU, using fake models. Owner: Akash."""
import pytest

from app.models import Action, Category, Decision, Intent, Outcome, SessionState
from nlu import fallback
from nlu.extractor import Extractor
from nlu.guard import SAFE_REPLY, check_input, check_output
from nlu.llm_client import LLMClient, LLMUnavailable


class FakeLLM:
    def __init__(self, **answer):
        self.answer = dict(intent="provide_info", category=None, symptoms=[], target_id=None,
                           attempted_fixes=[]) | answer

    def generate_json(self, system, messages, schema):
        return self.answer


class DownLLM:
    def generate_json(self, system, messages, schema):
        raise LLMUnavailable("offline")


def state(**changes):
    return SessionState(session_id="s1", user_id="u1", **changes)


def extract(llm, text, **changes):
    return Extractor(llm).extract(text, state(**changes), [])


def test_falls_back_to_rules_when_llm_is_down():
    result = extract(DownLLM(), "my wifi is not working")
    assert (result.source, result.category) == ("rules", Category.WIFI)


def test_falls_back_when_model_output_is_invalid():
    assert extract(FakeLLM(intent="run_command"), "my wifi is down").source == "rules"


def test_unreachable_server_raises_llm_unavailable():
    with pytest.raises(LLMUnavailable):
        LLMClient(url="http://127.0.0.1:1", timeout_s=2).generate_json("s", [], {})


def test_invented_device_id_is_dropped():
    assert extract(FakeLLM(target_id="LAP-101"), "my wifi is down").target_id is None


def test_model_cannot_trigger_deletion():
    assert extract(FakeLLM(intent="forget_me"), "hello there").intent != Intent.FORGET_ME


def test_weak_word_does_not_switch_problem():
    result = extract(FakeLLM(category="performance"), "it is still slow to connect",
                     category=Category.VPN)
    assert result.category is None


@pytest.mark.parametrize("text, outcome", [
    ("yes it worked", Outcome.WORKED), ("No, still not working", Outcome.FAILED),
    ("that did not help", Outcome.FAILED)])
def test_reply_to_a_suggestion_needs_no_model(text, outcome):
    result = extract(DownLLM(), text, category=Category.WIFI, suggested_fix="router_restart")
    assert [(f.fix_id, f.outcome) for f in result.attempted_fixes] == [("router_restart", outcome)]


@pytest.mark.parametrize("text, expected", [
    ("I already restarted my router", ["router_restart"]),
    ("I haven't restarted the router", []),
    ("I cleared the queue", ["printer_clear_queue"]),
])
def test_alias_matching(text, expected):
    assert [f.fix_id for f in fallback.find_attempted_fixes(text, None)] == expected


@pytest.mark.parametrize("text", ["", "   ", "x" * 501, "my password is hunter2", "pin: 4321"])
def test_rejected_input(text):
    assert check_input(text) is not None


@pytest.mark.parametrize("text", ["my password is not working", "the vpn password expired"])
def test_password_problem_without_a_secret_is_allowed(text):
    assert check_input(text) is None


# Review of #1: these secrets used to pass the check and were saved.
@pytest.mark.parametrize("text", ["my password Synthetic123", "my wifi key is abc12345",
                                  "the password for wifi is abc123", "my pin 4321"])
def test_secret_without_is_or_colon_is_rejected(text):
    assert check_input(text) is not None


@pytest.mark.parametrize("text", ["my password keeps failing", "password for LAP-101 is wrong",
                                  "the printer pin is bent", "vpn asks for my password twice"])
def test_more_password_problems_are_allowed(text):
    assert check_input(text) is None


# Review of #1: "online" was not a Wi-Fi word, so the model's "slow computer" stood.
def test_clear_keyword_overrides_the_model_category():
    result = extract(FakeLLM(category="performance"), "LAP-101 cannot get online since morning")
    assert result.category == Category.WIFI


def test_slow_websites_stay_a_performance_problem():
    assert fallback.find_category("websites are slow on my laptop") == Category.PERFORMANCE


# Review of #1: an unsupported problem kept its symptom.
def test_symptom_without_any_problem_type_is_dropped():
    result = extract(FakeLLM(symptoms=["broken key"]), "my keyboard has a broken key")
    assert (result.category, result.symptoms) == (None, [])


# Review of #1: a positive mention switched the problem.
@pytest.mark.parametrize("text, switches", [
    ("my internet works fine though", False), ("now the internet is down too", True)])
def test_switch_needs_a_reported_problem(text, switches):
    result = extract(DownLLM(), text, category=Category.VPN)
    assert (result.category == Category.WIFI) == switches


def test_output_check_blocks_unsupported_check_result():
    decision = Decision(action=Action.ASK, reason="r")
    assert check_output("Check result: all good", decision, state()) == SAFE_REPLY


@pytest.mark.parametrize("text, claimed", [
    ("hello", ["wifi_toggle"]),
    ("I tried things", ["wifi_toggle", "router_restart", "forget_network", "perf_restart"]),
])
def test_unsupported_fix_claims_are_dropped(text, claimed):
    llm = FakeLLM(attempted_fixes=[{"fix_id": i, "outcome": "unknown"} for i in claimed])
    assert extract(llm, text, category=Category.WIFI).attempted_fixes == []


@pytest.mark.parametrize("text", ["I closed the VPN app and opened it again",
                                  "I shut down the heavy programs"])
def test_paraphrased_fix_from_the_model_is_kept(text):
    llm = FakeLLM(attempted_fixes=[{"fix_id": "vpn_reconnect", "outcome": "unknown"}])
    assert [f.fix_id for f in extract(llm, text).attempted_fixes] == ["vpn_reconnect"]
