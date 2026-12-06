"""Tests for the HTTP API and CLI commands. Owner: Pritesh."""
import pytest
from fastapi.testclient import TestClient

from app.models import AttemptedFix, Category, Incident, Outcome
from interface import api
from interface.cli import run_command
from memory.store import MemoryStore


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path / "t.db")


@pytest.fixture
def client(store, monkeypatch):
    monkeypatch.setattr(api.agent, "store", store)  # never touch the real database
    return TestClient(api.app)


def incident():
    return Incident(user_id="u1", session_id="s1", category=Category.VPN,
                    attempted_fixes=[AttemptedFix(fix_id="router_restart", outcome=Outcome.FAILED)])


def test_api_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_api_lists_and_forgets_a_user(client, store):
    store.save_incident(incident())
    assert len(client.get("/users/u1/incidents").json()) == 1
    assert client.delete("/users/u1").json() == {"forgotten": "u1"}
    assert client.get("/users/u1/incidents").json() == []


def test_api_rejects_a_bad_user_id(client):
    assert client.delete("/users/bad%20user").status_code == 422


def test_api_reports_storage_failure(client, store, tmp_path):
    store.path = tmp_path  # a folder cannot be opened as a database
    response = client.get("/users/u1/incidents")
    assert response.status_code == 503
    assert response.json() == {"detail": "memory store unavailable"}


def test_cli_history_and_confirmed_forget(store):
    store.save_incident(incident())
    history, session_id = run_command("/history", store, "u1", "s1")
    assert "router_restart (failed)" in history and session_id == "s1"
    _, session_id = run_command("/forget", store, "u1", "s1", ask=lambda question: " YES ")
    assert session_id != "s1"
    assert run_command("/history", store, "u1", session_id)[0] == "nothing remembered"


def interrupted(question):
    raise KeyboardInterrupt


@pytest.mark.parametrize("ask", [lambda question: "", lambda question: "y", interrupted])
def test_cli_forget_needs_an_explicit_yes(store, ask):
    store.save_incident(incident())
    assert run_command("/forget", store, "u1", "s1", ask=ask) == ("nothing deleted", "s1")
    assert len(store.find_incidents("u1")) == 1
