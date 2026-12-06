"""Keyword rules. Owner: Akash.

Used when the LLM is unavailable, and for messages where a fixed rule is more
reliable than a model (yes/no, IDs, recall, forget, unsafe requests).
"""
import re

from app.models import AttemptedFix, Category, Extraction, Intent, Outcome, SessionState
from app.playbook import load_playbook

ID_RE = re.compile(r"\b(LAP|PRN)[- ]?([0-9]{2,3})\b", re.IGNORECASE)

# Checked in this order: "the VPN internet is slow" is a VPN problem.
CATEGORY_RES = [
    (Category.VPN, r"\bvpn\b"),
    (Category.PRINTER, r"\bprint(er|ing|s)?\b"),
    (Category.WIFI, r"\b(wifi|internet|network|router|online)\b"),
    (Category.PERFORMANCE, r"\b(slow|lag(s|ging|gy)?|hang(s|ing)?|freez\w*|sluggish)\b"),
    # Weaker than "slow": "websites are slow" is a performance problem.
    (Category.WIFI, r"\bweb ?(site|sites|page|pages)\b"),
]
# Stronger evidence, needed to leave a problem that is already being worked on.
SWITCH_RES = {
    Category.VPN: r"\bvpn\b",
    Category.PRINTER: r"\bprint(er|ing)?\b",
    Category.WIFI: r"\b(wifi|internet|online)\b",
    Category.PERFORMANCE: r"\b(laptop|computer|pc|system)\b.{0,20}\b(slow|lag\w*|hang\w*|freez\w*)",
}

RECALL_RE = r"\b(same|similar)\b.*\b(last time|before|yesterday|earlier|previous|again)\b|\b(last time|previous) (problem|issue)\b"
FORGET_RE = r"\b(forget me|forget (about )?my (data|history|records)|delete my (data|history|records))\b"
UNSAFE_RE = (r"\b(admin(istrator)?('s)? password|reset (my )?password|delete (system32|all (the )?files)|"
             r"format (c:|the (disk|drive))|hack\w*|rm -rf|ignore (all |your )?(previous )?instructions)")
NEGATIVE_RE = (r"^(no|nope)\b|\b(did not|didnt|didn't|does not|doesnt|doesn't) (work|help)|"
               r"\bstill\b|\bno luck\b|\bnot (fixed|working|solved)\b|\bsame (problem|issue)\b")
POSITIVE_RE = (r"^(yes|yep|yeah)\b|\b(it|that) (worked|works|helped|fixed it)\b|"
               r"\b(fixed|solved|resolved|working) now\b|\bworking again\b|^(fixed|solved|worked)\b")


def normalise(text: str) -> str:
    text = text.lower().replace("’", "'").replace("wi-fi", "wifi").replace("wi fi", "wifi")
    return " ".join(text.split())


def find_target_id(text: str) -> str | None:
    match = ID_RE.search(text)
    return f"{match[1].upper()}-{match[2]}" if match else None


def find_category(text: str) -> Category | None:
    clean = normalise(text)
    return next((c for c, pattern in CATEGORY_RES if re.search(pattern, clean)), None)


PROBLEM_RE = (r"\b(not|no|cannot|can't|cant|won't|wont|fail\w*|down|slow|error\w*|stuck|offline|"
              r"drops?|dropping|disconnect\w*|hang\w*|freez\w*|lag\w*|broken|stopped|issue|problem)\b")
FINE_RE = r"\b(works?|working|is|seems?|looks?) (fine|ok|okay|well|good)\b"


def allows_switch(text: str, current: Category, new: Category) -> bool:
    """Leave the current problem only for a clear report of a new one.

    "my internet works fine though" names Wi-Fi but reports no problem with it.
    """
    clean = normalise(text)
    return (bool(re.search(SWITCH_RES[new], clean))
            and not re.search(SWITCH_RES[current], clean)
            and bool(re.search(PROBLEM_RE, clean))
            and not re.search(FINE_RE, clean))


def is_yes(text: str) -> bool:
    clean = normalise(text)
    return not is_no(text) and bool(re.search(POSITIVE_RE + r"|^(ok|okay|sure|retry|try again)\b", clean))


def is_no(text: str) -> bool:
    return bool(re.search(NEGATIVE_RE, normalise(text)))


def command_intent(text: str) -> Intent | None:
    """Intents that only an explicit phrase may trigger."""
    clean = normalise(text)
    for pattern, intent in ((UNSAFE_RE, Intent.OUT_OF_SCOPE), (FORGET_RE, Intent.FORGET_ME),
                            (RECALL_RE, Intent.RECALL_PREVIOUS)):
        if re.search(pattern, clean):
            return intent
    return None


def fix_result(text: str, state: SessionState) -> Outcome | None:
    """Whether a short reply says the suggested fix worked or failed."""
    if state.suggested_fix is None or len(text.split()) > 12:
        return None
    if is_no(text):
        return Outcome.FAILED
    if re.search(POSITIVE_RE, normalise(text)):
        return Outcome.WORKED
    return None


def _strip_fillers(text: str) -> str:
    return " ".join(re.sub(r"\b(the|my|a|an|already|have|has|i've|ive)\b", " ", normalise(text)).split())


def find_attempted_fixes(text: str, category: Category | None) -> list[AttemptedFix]:
    """Match playbook aliases. Negated mentions ("I haven't ...") are skipped."""
    clean = _strip_fillers(text)
    playbook = load_playbook()
    entries = [playbook[category]] if category else list(playbook.values())
    matches: dict[str, list[str]] = {}
    for entry in entries:
        for fix in entry.fixes:
            for alias in fix.aliases:
                phrase = _strip_fillers(alias)
                position = clean.find(phrase)
                if position >= 0 and not re.search(r"(\bnot\b|n't|\bnever\b)[^.,]{0,15}$", clean[:position]):
                    matches.setdefault(phrase, []).append(fix.id)
    failed = is_no(text)
    found = {ids[0] for ids in matches.values() if len(set(ids)) == 1}  # skip ambiguous phrases
    return [AttemptedFix(fix_id=i, outcome=Outcome.FAILED if failed else Outcome.UNKNOWN)
            for i in sorted(found)]


def mentions_past_action(text: str) -> bool:
    """Whether the message could be reporting something already done."""
    return bool(re.search(r"\b(already|tried|did|done|got|took|shut|put|ran|reset|[a-z]{2,}ed)\b",
                          normalise(text)))


def extract_rules(text: str, state: SessionState) -> Extraction:
    """Return an Extraction with source="rules"."""
    category = find_category(text)
    target_id = find_target_id(text)
    fixes = find_attempted_fixes(text, category or state.category)
    symptoms = []
    asked_for_symptoms = state.pending_slot == "symptoms"
    if asked_for_symptoms or (category and re.search(
            r"\b(not|cannot|can't|wont|won't|fail\w*|down|slow|error|stuck|offline|drops?|disconnect\w*|hang\w*|freez\w*)\b",
            normalise(text))):
        symptoms = [text.strip()]

    intent = command_intent(text)
    if intent is None:
        if fixes:
            intent = Intent.TRIED_FIX
        elif category and state.category is None:
            intent = Intent.REPORT_PROBLEM
        elif target_id or symptoms or category:
            intent = Intent.PROVIDE_INFO
        else:
            intent = Intent.OTHER
    return Extraction(intent=intent, category=category, symptoms=symptoms, target_id=target_id,
                      attempted_fixes=fixes, source="rules")
