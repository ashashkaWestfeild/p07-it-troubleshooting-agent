"""Tests for the dialogue policy. Owner: Akanksha."""
import pytest

from app.models import (Action, AttemptedFix, Category, CheckResult, CheckStatus, Extraction,
                        Intent, Outcome, SessionState)
from dialogue.policy import decide

INFO = Extraction(intent=Intent.PROVIDE_INFO)


def wifi_state(**changes):
    values = dict(session_id="s1", user_id="u1", category=Category.WIFI,
                  symptoms=["no internet"], target_id="LAP-101")
    return SessionState(**(values | changes))


def checked(finding="gateway_unreachable", status=CheckStatus.FAULT):
    return CheckResult(tool="check_network", target_id="LAP-101", status=status, finding=finding)


@pytest.mark.parametrize("changes, slot", [
    (dict(category=None), "category"),
    (dict(symptoms=[]), "symptoms"),
    (dict(target_id=None), "target_id"),
])
def test_asks_for_one_missing_fact(changes, slot):
    decision = decide(wifi_state(**changes), INFO)
    assert (decision.action, decision.slot) == (Action.ASK, slot)


def test_checks_before_suggesting():
    decision = decide(wifi_state(), INFO)
    assert (decision.action, decision.check.tool) == (Action.CHECK, "check_network")


def test_suggests_the_fix_for_the_finding_first():
    assert decide(wifi_state(last_check=checked()), INFO).fix_id == "router_restart"


def test_never_suggests_an_attempted_fix():
    state = wifi_state(last_check=checked(), attempted_fixes=[AttemptedFix(fix_id="router_restart")])
    decision = decide(state, INFO)
    assert (decision.action, decision.fix_id) == (Action.SUGGEST, "wifi_toggle")


def test_escalates_when_nothing_fits():
    state = wifi_state(last_check=checked(), attempted_fixes=[
        AttemptedFix(fix_id="router_restart"), AttemptedFix(fix_id="wifi_toggle")])
    assert decide(state, INFO).action == Action.ESCALATE


@pytest.mark.parametrize("status, slot", [
    (CheckStatus.NOT_FOUND, "target_id"),
    (CheckStatus.INVALID, "target_id"),
    (CheckStatus.TIMEOUT, "retry"),
])
def test_failed_check_never_leads_to_a_suggestion(status, slot):
    decision = decide(wifi_state(last_check=checked(None, status)), INFO)
    assert (decision.action, decision.slot) == (Action.ASK, slot)


def test_resolves_when_a_fix_worked():
    worked = AttemptedFix(fix_id="router_restart", outcome=Outcome.WORKED)
    extraction = Extraction(intent=Intent.FIX_RESULT, attempted_fixes=[worked])
    assert decide(wifi_state(attempted_fixes=[worked]), extraction).action == Action.RESOLVE


@pytest.mark.parametrize("intent, action", [
    (Intent.OUT_OF_SCOPE, Action.REFUSE), (Intent.FORGET_ME, Action.FORGET)])
def test_command_intents(intent, action):
    assert decide(wifi_state(), Extraction(intent=intent)).action == action
