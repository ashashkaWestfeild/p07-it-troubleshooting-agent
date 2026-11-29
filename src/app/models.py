"""Shared data contracts between modules.

Every module talks to the others only through these types. Change them by
agreement of all four members, because a change here affects everyone.
"""
from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Category(str, Enum):
    WIFI = "wifi"
    VPN = "vpn"
    PRINTER = "printer"
    PERFORMANCE = "performance"


class Intent(str, Enum):
    REPORT_PROBLEM = "report_problem"
    PROVIDE_INFO = "provide_info"
    TRIED_FIX = "tried_fix"
    FIX_RESULT = "fix_result"
    RECALL_PREVIOUS = "recall_previous"
    FORGET_ME = "forget_me"
    OUT_OF_SCOPE = "out_of_scope"
    OTHER = "other"


class Outcome(str, Enum):
    WORKED = "worked"
    FAILED = "failed"
    UNKNOWN = "unknown"


class AttemptedFix(BaseModel):
    fix_id: str
    outcome: Outcome = Outcome.UNKNOWN


class Extraction(BaseModel):
    """What the NLU layer understood from one user message."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    category: Category | None = None
    symptoms: list[str] = Field(default_factory=list)
    target_id: str | None = None
    attempted_fixes: list[AttemptedFix] = Field(default_factory=list)
    source: Literal["llm", "rules"] = "llm"


class CheckStatus(str, Enum):
    OK = "ok"
    FAULT = "fault"
    NOT_FOUND = "not_found"
    TIMEOUT = "timeout"
    INVALID = "invalid"


class CheckRequest(BaseModel):
    tool: str
    target_id: str


class CheckResult(BaseModel):
    tool: str
    target_id: str
    status: CheckStatus
    finding: str | None = None
    detail: str = ""


class SessionState(BaseModel):
    """Working memory for one conversation."""

    session_id: str
    user_id: str
    category: Category | None = None
    symptoms: list[str] = Field(default_factory=list)
    target_id: str | None = None
    attempted_fixes: list[AttemptedFix] = Field(default_factory=list)
    last_check: CheckResult | None = None
    suggested_fix: str | None = None
    pending_slot: str | None = None
    resolved: bool = False


class Incident(BaseModel):
    """One past problem, kept for recall in later sessions."""

    user_id: str
    session_id: str
    category: Category
    symptoms: list[str] = Field(default_factory=list)
    target_id: str | None = None
    attempted_fixes: list[AttemptedFix] = Field(default_factory=list)
    resolved: bool = False
    created_at: str = ""


class Turn(BaseModel):
    role: Literal["user", "agent"]
    text: str


class Action(str, Enum):
    ASK = "ask"
    CHECK = "check"
    SUGGEST = "suggest"
    ESCALATE = "escalate"
    RESOLVE = "resolve"
    REFUSE = "refuse"
    FORGET = "forget"


class Decision(BaseModel):
    """What the dialogue policy chose to do next, and why."""

    action: Action
    reason: str
    slot: str | None = None
    fix_id: str | None = None
    check: CheckRequest | None = None


class TraceStep(BaseModel):
    thought: str
    action: str
    observation: str = ""


class TurnResult(BaseModel):
    reply: str
    decision: Decision
    state: SessionState
    trace: list[TraceStep] = Field(default_factory=list)
