"""Turns a user message into an Extraction. Owner: Akash."""
import logging

from pydantic import ValidationError

from app.models import AttemptedFix, Category, Extraction, Intent, SessionState, Turn
from app.playbook import load_playbook
from nlu import fallback
from nlu.llm_client import LLMClient, LLMUnavailable
from nlu.prompts import output_schema, system_prompt

log = logging.getLogger(__name__)
COMMANDS = {Intent.OUT_OF_SCOPE, Intent.FORGET_ME, Intent.RECALL_PREVIOUS}


class Extractor:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    def extract(self, text: str, state: SessionState, recent: list[Turn]) -> Extraction:
        """Rules for clear-cut messages, else the LLM, else the rule fallback."""
        shortcut = self._shortcut(text, state)
        if shortcut is not None:
            return shortcut
        try:
            raw = self.llm.generate_json(
                system_prompt(state.category and state.category.value,
                              state.pending_slot, state.suggested_fix),
                self._messages(text, recent), output_schema())
            extraction = Extraction.model_validate(raw | {"source": "llm"})
        except (LLMUnavailable, ValidationError) as error:
            log.warning("using rule fallback: %s", error)
            extraction = fallback.extract_rules(text, state)
        return self._verify(extraction, text, state)

    @staticmethod
    def _messages(text: str, recent: list[Turn]) -> list[dict]:
        history = [{"role": "user" if t.role == "user" else "assistant", "content": t.text}
                   for t in recent]
        return [*history, {"role": "user", "content": text}]

    @staticmethod
    def _shortcut(text: str, state: SessionState) -> Extraction | None:
        """Messages that need no model: commands, yes/no answers and bare IDs."""
        command = fallback.command_intent(text)
        if command is not None:
            category = fallback.find_category(text) if command == Intent.RECALL_PREVIOUS else None
            return Extraction(intent=command, category=category,
                              target_id=fallback.find_target_id(text), source="rules")
        outcome = fallback.fix_result(text, state)
        if outcome is not None:
            return Extraction(intent=Intent.FIX_RESULT, source="rules", attempted_fixes=[
                AttemptedFix(fix_id=state.suggested_fix, outcome=outcome)])
        if state.pending_slot == "retry" and (fallback.is_yes(text) or fallback.is_no(text)):
            return Extraction(intent=Intent.PROVIDE_INFO, source="rules")
        target_id = fallback.find_target_id(text)
        if target_id and len(text.split()) <= 2:
            return Extraction(intent=Intent.PROVIDE_INFO, target_id=target_id, source="rules")
        return None

    @staticmethod
    def _verify(extraction: Extraction, text: str, state: SessionState) -> Extraction:
        """Do not trust the model where the text can be checked directly."""
        intent = extraction.intent
        category = extraction.category or (fallback.find_category(text) if state.category is None else None)
        # A clear keyword beats the model: "LAP-101 cannot get online" is a Wi-Fi problem
        # even if the model says slow computer.
        rule_category = fallback.find_category(text)
        if (extraction.category and rule_category and rule_category != extraction.category
                and fallback.allows_switch(text, extraction.category, rule_category)):
            category = rule_category

        # Commands need an explicit phrase; those were handled by the shortcut.
        if intent in (Intent.FORGET_ME, Intent.RECALL_PREVIOUS):
            intent = Intent.OTHER
        # A follow-up detail must not be refused just because the model is unsure.
        if intent == Intent.OUT_OF_SCOPE and (state.pending_slot or fallback.find_category(text)):
            intent = Intent.PROVIDE_INFO

        if state.category and category and category != state.category:
            if not fallback.allows_switch(text, state.category, category):
                category = None

        # Only an ID that is really in the message counts.
        target_id = fallback.find_target_id(text)

        active: Category | None = category or state.category
        # Small models sometimes list fixes nobody mentioned, even for "hello".
        claimed = extraction.attempted_fixes
        if len(claimed) > 3 or not fallback.mentions_past_action(text):
            claimed = []
        fixes = {f.fix_id: f for f in claimed}
        for found in fallback.find_attempted_fixes(text, active):
            fixes.setdefault(found.fix_id, found)
        if active:
            allowed = {fix.id for fix in load_playbook()[active].fixes}
            fixes = {i: f for i, f in fixes.items() if i in allowed}

        symptoms = [s for s in extraction.symptoms if s.strip()]
        if state.pending_slot == "symptoms" and not symptoms and intent != Intent.OUT_OF_SCOPE:
            symptoms = [text.strip()]
        # With no known problem and no question asked, a "symptom" such as
        # "my keyboard has a broken key" is about something this agent does not handle.
        if active is None and state.pending_slot is None:
            symptoms = []
        if intent == Intent.OUT_OF_SCOPE:
            category, symptoms, fixes = None, [], {}

        return Extraction(intent=intent, category=category, symptoms=symptoms, target_id=target_id,
                          attempted_fixes=list(fixes.values()), source=extraction.source)
