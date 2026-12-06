"""Tests for the tool layer. Owner: Tushar."""
import pytest

from app.models import CheckRequest, CheckStatus
from tools import mock_checks, registry
from tools.registry import ToolRegistry
from tools.schemas import TOOLS, describe_tools


@pytest.fixture(autouse=True)
def short_hang(monkeypatch):
    monkeypatch.setattr(mock_checks, "SIMULATED_HANG_S", 0.5)


def run(tool, target):
    return ToolRegistry(timeout_s=0.2).run(CheckRequest(tool=tool, target_id=target))


@pytest.mark.parametrize("tool, target, status", [
    ("check_network", "LAP-101", CheckStatus.FAULT),
    ("check_vpn", "LAP-101", CheckStatus.OK),
    ("check_printer", "PRN-01", CheckStatus.FAULT),
    ("check_network", "LAP-555", CheckStatus.NOT_FOUND),
    ("check_network", "LAP-999", CheckStatus.TIMEOUT),
    ("check_network", "LAP-101; rm -rf /", CheckStatus.INVALID),
    ("check_network", "PRN-01", CheckStatus.INVALID),
    ("run_shell", "LAP-101", CheckStatus.INVALID),
])
def test_check_status(tool, target, status):
    assert run(tool, target).status == status


def test_invalid_request_calls_no_function(monkeypatch):
    calls = []
    monkeypatch.setitem(registry.FUNCTIONS, "check_network", calls.append)
    run("check_network", "bad id")
    assert calls == []


def test_crashing_check_is_reported_not_raised(monkeypatch):
    def crash(target_id):
        raise OSError("boom")

    monkeypatch.setitem(registry.FUNCTIONS, "check_network", crash)
    assert run("check_network", "LAP-101").status == CheckStatus.INVALID


def test_results_are_deterministic():
    assert run("check_vpn", "LAP-102") == run("check_vpn", "LAP-102")


def test_every_tool_has_a_function_and_a_schema():
    assert set(TOOLS) == set(registry.FUNCTIONS)
    assert all(t["function"]["parameters"]["additionalProperties"] is False for t in describe_tools())
