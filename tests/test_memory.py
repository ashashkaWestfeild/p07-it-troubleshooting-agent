"""Tests for working, short-term and episodic memory. Owner: Pritesh."""
import pytest

from app.models import (AttemptedFix, Category, Extraction, Incident, Intent, Outcome,
                        SessionState, Turn)
from memory.episodic import recall, to_incident
from memory.session import apply_extraction
from memory.store import MemoryStore


@pytest.fixture
def store(tmp_path):
    return MemoryStore(tmp_path / "t.db")


def state(**changes):
    return SessionState(**({"session_id": "s1", "user_id": "u1"} | changes))


def info(**changes):
    return Extraction(intent=Intent.PROVIDE_INFO, **changes)


def incident(user_id="u1", session_id="s1", category=Category.VPN, **changes):
    return Incident(user_id=user_id, session_id=session_id, category=category, **changes)


def fix(outcome=Outcome.UNKNOWN):
    return AttemptedFix(fix_id="router_restart", outcome=outcome)


# --- working memory ---------------------------------------------------------

def test_facts_accumulate_across_turns():
    first = apply_extraction(state(), info(category=Category.WIFI, symptoms=["no internet"]))
    second = apply_extraction(first, info(target_id="LAP-101", attempted_fixes=[fix()]))
    assert (second.category, second.target_id) == (Category.WIFI, "LAP-101")
    assert second.symptoms == ["no internet"]
    assert second.attempted_fixes == [fix()]


def test_repeated_symptom_is_stored_once():
    before = state(symptoms=["No internet"])
    after = apply_extraction(before, info(symptoms=[" no internet ", "slow", "slow", "  "]))
    assert after.symptoms == ["No internet", "slow"]


def test_later_outcome_replaces_earlier_and_input_is_unchanged():
    before = state(attempted_fixes=[fix()])
    after = apply_extraction(before, info(attempted_fixes=[fix(Outcome.FAILED)]))
    assert after.attempted_fixes == [fix(Outcome.FAILED)]
    assert before.attempted_fixes == [fix()]


def test_unknown_does_not_erase_a_known_outcome():
    before = state(attempted_fixes=[fix(Outcome.FAILED)])
    after = apply_extraction(before, info(attempted_fixes=[fix()]))
    assert after.attempted_fixes == [fix(Outcome.FAILED)]


def test_change_of_category_starts_a_new_problem():
    before = state(category=Category.WIFI, symptoms=["no internet"], target_id="LAP-101",
                   attempted_fixes=[fix()], suggested_fix="wifi_toggle", resolved=True)
    after = apply_extraction(before, info(category=Category.PRINTER))
    assert after == state(category=Category.PRINTER)


# --- persistence ------------------------------------------------------------

def test_session_survives_restart(tmp_path):
    saved = state(category=Category.WIFI, attempted_fixes=[fix(Outcome.FAILED)])
    MemoryStore(tmp_path / "t.db").save_session(saved)
    assert MemoryStore(tmp_path / "t.db").load_session("u1", "s1") == saved


def test_saving_again_replaces_the_session(store):
    store.save_session(state(category=Category.WIFI))
    store.save_session(state(category=Category.WIFI, target_id="LAP-101"))
    assert store.load_session("u1", "s1").target_id == "LAP-101"


def test_one_user_cannot_read_another_users_session(store):
    store.save_session(state(category=Category.WIFI))
    assert store.load_session("u2", "s1") == state(user_id="u2")


def test_recent_turns_are_limited_and_oldest_first(store):
    for number in range(5):
        store.add_turn("u1", "s1", Turn(role="user", text=str(number)))
    store.add_turn("u1", "other", Turn(role="user", text="different session"))
    assert [turn.text for turn in store.recent_turns("u1", "s1", limit=3)] == ["2", "3", "4"]
    assert store.recent_turns("u1", "s1", limit=0) == []


def test_text_that_looks_like_sql_is_stored_as_text(store):
    text = "x'); DROP TABLE turns; --"
    store.add_turn("u1", "s1", Turn(role="user", text=text))
    assert store.recent_turns("u1", "s1")[0].text == text


# --- episodic memory --------------------------------------------------------

def test_incident_survives_restart(tmp_path):
    MemoryStore(tmp_path / "t.db").save_incident(incident())
    assert len(MemoryStore(tmp_path / "t.db").find_incidents("u1")) == 1


def test_incident_is_updated_not_duplicated(store):
    store.save_incident(incident())
    created = store.find_incidents("u1")[0].created_at
    store.save_incident(incident(resolved=True))
    [found] = store.find_incidents("u1")
    assert found.resolved and found.created_at == created


def test_one_session_can_hold_two_problems(store):
    store.save_incident(incident(category=Category.WIFI))
    store.save_incident(incident(category=Category.PRINTER))
    assert len(store.find_incidents("u1")) == 2
    assert len(store.find_incidents("u1", Category.PRINTER)) == 1


def test_recall_returns_newest_and_skips_current_session(store):
    store.save_incident(incident(session_id="old", created_at="2026-11-01T10:00:00+00:00"))
    store.save_incident(incident(session_id="new", created_at="2026-11-02T10:00:00+00:00"))
    assert recall(store, "u1").session_id == "new"
    assert recall(store, "u1", exclude_session_id="new").session_id == "old"
    assert recall(store, "u1", Category.PRINTER) is None
    assert recall(store, "nobody") is None


# Review of #3: recall used to return the newest incident, whatever matched best.
def test_recall_prefers_the_same_device_and_symptoms(store):
    store.save_incident(incident(session_id="a", target_id="LAP-101", symptoms=["vpn drops after login"]))
    store.save_incident(incident(session_id="b", target_id="LAP-102", symptoms=["vpn certificate error"]))
    assert recall(store, "u1", target_id="LAP-101").session_id == "a"
    assert recall(store, "u1", symptoms=["it drops after login"]).session_id == "a"
    assert recall(store, "u1").session_id == "b"  # nothing to match: most recent


def test_same_device_beats_two_shared_words(store):
    store.save_incident(incident(session_id="mine", target_id="LAP-101",
                                 symptoms=["vpn slow"]))
    store.save_incident(incident(session_id="other", target_id="LAP-102",
                                 symptoms=["vpn drops after login"]))
    found = recall(store, "u1", target_id="LAP-101", symptoms=["drops login"])
    assert found.session_id == "mine"

# Review of #3: updating an old incident did not make it recent.
def test_updated_incident_counts_as_recent(store):
    store.save_incident(incident(session_id="a"))
    store.save_incident(incident(session_id="b"))
    store.save_incident(incident(session_id="a", resolved=True))
    assert [i.session_id for i in store.find_incidents("u1")] == ["a", "b"]


# Review of #3: a state saved in an older format failed the turn.
def test_unreadable_stored_state_starts_a_fresh_session(store):
    store.save_session(state(target_id="LAP-101"))
    with store._connect() as db:
        db.execute("UPDATE sessions SET state = ?", ('{"session_id": "s1", "category": 5}',))
    assert store.load_session("u1", "s1") == state()


def test_database_from_before_updated_at_still_works(tmp_path):
    import sqlite3
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE incidents (user_id TEXT NOT NULL, session_id TEXT NOT NULL, "
                   "category TEXT NOT NULL, data TEXT NOT NULL, created_at TEXT NOT NULL, "
                   "PRIMARY KEY (user_id, session_id, category))")
        old = incident(session_id="old", created_at="2026-11-01T10:00:00+00:00")
        db.execute("INSERT INTO incidents VALUES (?, ?, ?, ?, ?)",
                   ("u1", "old", "vpn", old.model_dump_json(), old.created_at))
    db.close()
    store = MemoryStore(path)
    store.save_incident(incident(session_id="new"))
    assert [i.session_id for i in store.find_incidents("u1")] == ["new", "old"]


def test_to_incident_copies_the_problem():
    summary = to_incident(state(category=Category.WIFI, symptoms=["no internet"],
                                attempted_fixes=[fix(Outcome.FAILED)]))
    assert (summary.category, summary.symptoms) == (Category.WIFI, ["no internet"])
    assert summary.attempted_fixes == [fix(Outcome.FAILED)]


def test_to_incident_needs_a_category():
    with pytest.raises(ValueError):
        to_incident(state())


def test_users_are_isolated_and_can_be_forgotten(store):
    for user_id in ("u1", "u2"):
        store.save_session(state(user_id=user_id))
        store.add_turn(user_id, "s1", Turn(role="user", text="hello"))
        store.save_incident(incident(user_id))
    store.forget_user("u1")
    assert store.find_incidents("u1") == []
    assert store.recent_turns("u1", "s1") == []
    assert len(store.find_incidents("u2")) == 1
    assert len(store.recent_turns("u2", "s1")) == 1


def test_forgotten_text_is_removed_from_the_file(store):
    store.add_turn("u1", "s1", Turn(role="user", text="zebra-marker-text"))
    store.forget_user("u1")
    assert b"zebra-marker-text" not in store.path.read_bytes()
