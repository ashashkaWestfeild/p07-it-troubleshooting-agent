"""Runs one conversation turn. Owner: Akanksha."""
from app import config
from app.models import (Action, Decision, Extraction, Intent, SessionState, TraceStep, Turn,
                        TurnResult)
from dialogue import replies
from dialogue.policy import decide
from memory.episodic import recall, to_incident
from memory.session import apply_extraction
from memory.store import MemoryStore
from nlu import fallback, guard
from nlu.extractor import Extractor
from tools.registry import ToolRegistry
from tools.selector import ToolSelector


class Agent:
    def __init__(self, store: MemoryStore, extractor: Extractor, registry: ToolRegistry,
                 selector: ToolSelector | None = None):
        self.store = store
        self.extractor = extractor
        self.registry = registry
        self.selector = selector  # None: run the policy's own request

    def handle(self, user_id: str, session_id: str, text: str) -> TurnResult:
        """Process one user message and return the reply with its trace."""
        state = self.store.load_session(user_id, session_id)                      # READ
        rejection = guard.check_input(text)
        if rejection:
            # Rejected text is never saved: it may contain a password.
            decision = Decision(action=Action.REFUSE, reason="input check failed")
            return TurnResult(reply=rejection, decision=decision, state=state, trace=[
                TraceStep(thought=decision.reason, action="reject input")])

        recent = self.store.recent_turns(user_id, session_id)                     # READ
        extraction = self.extractor.extract(text, state, recent)
        trace = [TraceStep(thought="understand the message",
                           action=f"extract ({extraction.source})",
                           observation=extraction.model_dump_json(exclude_defaults=True,
                                                                  exclude={"source"}))]

        if extraction.intent == Intent.FORGET_ME:
            return self._forget(user_id, session_id, trace)

        if extraction.intent == Intent.OUT_OF_SCOPE:
            # The problem in progress is left exactly as it was.
            decision = decide(state, extraction)
            trace.append(TraceStep(thought=decision.reason, action=decision.action.value))
            reply = replies.compose(decision, state)
            self._save_turns(user_id, session_id, text, reply)
            return TurnResult(reply=reply, decision=decision, state=state, trace=trace)

        state, prefix = self._update_state(state, extraction, trace)

        override = None
        if state.pending_slot == "retry":
            if fallback.is_no(text):
                override = Decision(action=Action.ESCALATE, reason="the user declined another try")
            elif fallback.is_yes(text):
                state.last_check = None

        decision = override or self._act(state, extraction, trace)
        reply = guard.check_output(prefix + replies.compose(decision, state), decision, state)

        state.pending_slot = decision.slot if decision.action == Action.ASK else None
        state.suggested_fix = decision.fix_id if decision.action == Action.SUGGEST else None
        state.resolved = decision.action == Action.RESOLVE

        self.store.save_session(state)                                            # WRITE
        self._save_turns(user_id, session_id, text, reply)
        if state.category is not None:
            self.store.save_incident(to_incident(state))                          # WRITE
        return TurnResult(reply=reply, decision=decision, state=state, trace=trace)

    def _update_state(self, state: SessionState, extraction: Extraction,
                      trace: list[TraceStep]) -> tuple[SessionState, str]:
        """Merge the new facts. Returns the state and any text to put before the reply."""
        changed = (state.category is not None and extraction.category is not None
                   and state.category != extraction.category)
        reopened = state.resolved and extraction.intent == Intent.REPORT_PROBLEM
        if changed or reopened:
            self.store.save_incident(to_incident(state))  # keep the old problem first
        if reopened:
            state = SessionState(user_id=state.user_id, session_id=state.session_id)
        state = apply_extraction(state, extraction)
        if extraction.intent != Intent.RECALL_PREVIOUS:
            return state, ""

        past = recall(self.store, state.user_id, extraction.category,             # READ
                      exclude_session_id=state.session_id,
                      target_id=state.target_id, symptoms=state.symptoms)
        trace.append(TraceStep(thought="the user refers to an earlier problem",
                               action="recall long-term memory",
                               observation=past.model_dump_json() if past else "nothing found"))
        if past is None:
            return state, "I have no earlier problem on record for you. "
        state = SessionState(
            user_id=state.user_id, session_id=state.session_id, category=past.category,
            symptoms=list(past.symptoms), target_id=extraction.target_id or past.target_id,
            # A fix that worked last time may be suggested again; the others are not.
            attempted_fixes=[f for f in past.attempted_fixes if f.outcome.value != "worked"])
        worked = [replies.fix_by_id(f.fix_id).title for f in past.attempted_fixes
                  if f.outcome.value == "worked"]
        note = (f"I found your earlier {replies.NAMES[past.category.value]} problem on "
                f"{state.target_id or 'an unknown device'} ({past.created_at[:10]}). "
                f"Already tried: {replies.describe_fixes(state)}. ")
        if worked:
            note += f"Last time this worked: {', '.join(worked)}. "
        return state, note + "\n"

    def _act(self, state: SessionState, extraction: Extraction,
             trace: list[TraceStep]) -> Decision:
        """Bounded thought -> action -> observation loop."""
        for _ in range(config.MAX_STEPS):
            decision = decide(state, extraction)
            if decision.action != Action.CHECK:
                trace.append(TraceStep(thought=decision.reason, action=decision.action.value
                                       + (f" {decision.slot or decision.fix_id}"
                                          if decision.slot or decision.fix_id else "")))
                return decision
            request, chosen_by = self._choose_tool(state, decision)
            state.last_check = self.registry.run(request)
            trace.append(TraceStep(
                thought=decision.reason,
                action=f"{request.tool}(target_id={request.target_id!r}){chosen_by}",
                observation=f"{state.last_check.status.value}: {state.last_check.detail}"))
        return Decision(action=Action.ESCALATE, reason="step limit reached")

    def _choose_tool(self, state: SessionState, decision: Decision):
        """Return the request to run and a trace note saying who chose it."""
        if self.selector is None:
            return decision.check, ""
        selection = self.selector.select(state, decision.check)
        if selection.source == "model":
            return selection.request, " [function call by model]"
        return selection.request, f" [policy fallback: {selection.note}]"

    def _forget(self, user_id: str, session_id: str, trace: list[TraceStep]) -> TurnResult:
        self.store.forget_user(user_id)
        state = SessionState(user_id=user_id, session_id=session_id)
        decision = Decision(action=Action.FORGET, reason="the user asked for their data to be deleted")
        trace.append(TraceStep(thought=decision.reason, action="forget_user"))
        # Nothing about this turn is saved.
        return TurnResult(reply=replies.compose(decision, state), decision=decision,
                          state=state, trace=trace)

    def _save_turns(self, user_id: str, session_id: str, text: str, reply: str) -> None:
        self.store.add_turn(user_id, session_id, Turn(role="user", text=text))
        self.store.add_turn(user_id, session_id, Turn(role="agent", text=reply))
