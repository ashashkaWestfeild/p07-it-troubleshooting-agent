"""Build the editable report draft from the evidence files.

    python report/build_report.py            # refuses to overwrite an edited draft
    python report/build_report.py --force

Fill every highlighted [FILL], rewrite the text in your own words, then save as
Group_[ID]_A1_PhaseI_Report.pdf from Word.
"""
import re
import statistics
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "Report_DRAFT.docx"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def md_table(name, start=0):
    """Return the rows of the first markdown table in a file."""
    rows = []
    for line in read(name).splitlines()[start:]:
        if line.startswith("|"):
            if not set(line) <= set("|- "):
                rows.append([c.strip().replace("`", "") for c in line.strip("|").split("|")])
        elif rows:
            break
    return rows


doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(10.5)


def para(text, style=None):
    p = doc.add_paragraph(style=style)
    for part in re.split(r"(\[FILL[^\]]*\])", text):
        run = p.add_run(part)
        if part.startswith("[FILL"):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return p


def bullets(items):
    for item in items:
        para(item, "List Bullet")


def table(rows, size=8.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Light Grid Accent 1"
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.text = str(value)
            for run in cell.paragraphs[0].runs:
                run.font.size = Pt(size)
                if "[FILL" in run.text:
                    run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    doc.add_paragraph()


def code(text):
    run = doc.add_paragraph().add_run(text.rstrip())
    run.font.name = "Consolas"
    run.font.size = Pt(8)


def heading(text, level=1):
    doc.add_heading(text, level)


def excerpt(path, start, lines):
    source = read(path).splitlines()
    index = next(i for i, line in enumerate(source) if line.strip().startswith(start))
    para(f"Excerpt from {path}:")
    code("\n".join(source[index:index + lines]))


def scenario(code_id):
    text = read("evidence/dialogue/transcripts.md")
    section = re.split(r"^## ", text, flags=re.M)
    body = next(s for s in section if s.startswith(code_id + ":"))
    heading(body.splitlines()[0], 2)
    for block in re.findall(r"```text\n(.*?)```|(\*\(agent restarted; new session\)\*)", body, re.S):
        code(block[0]) if block[0] else para("(agent restarted; new session)")
    para("Result: " + ("PASS" if "**PASS**" in body else "FAIL"))


def timings():
    blocks = re.findall(r"```text\n(.*?)```", read("evidence/dialogue/transcripts.md"), re.S)
    times = [float(re.search(r"\[\w+, ([\d.]+) s\]", b)[1]) for b in blocks]
    return statistics.median(times), max(times), len(times)


def main():
    if OUT.exists() and "--force" not in sys.argv:
        sys.exit(f"{OUT.name} exists; use --force to overwrite your edits")
    median, slowest, turns = timings()
    tests = re.search(r"(\d+) passed", read("evidence/logs/pytest.log"))[1]
    accepted = re.search(r"Accepted model calls: (\d+/\d+)", read("evidence/tools/tool_selection.md"))[1]
    models = md_table("evidence/nlu/model_comparison.md")
    chosen = next(r for r in models if r[0] == "qwen3.5:9b")
    results = {r[0]: r[-1].title() for r in md_table("evidence/dialogue/test_results.md")[1:]}
    passed = sum(value == "Pass" for value in results.values())

    heading("IT Troubleshooting Dialogue Agent", 0)
    para("Conversational AI (S1-26_AIMLCZG521). Assignment 1, Phase I: Conversational AI System Design "
         "and Core Implementation")
    para("Project P07. Group ID: [FILL]. Coordinator: [FILL]")
    table([["Member", "Registration no.", "Last four digits"],
           ["Akanksha Parmar (A)", "2025AA05350", "5350"],
           ["Akash Kumar Jain (B)", "2025AB05278", "5278"],
           ["Gangera Tushar Kantibhai Dayaben (C)", "2025AA05368", "5368"],
           ["Singh Pritesh Sanjay Poonam (D)", "2025AA05710", "5710"]], 10)
    para("Project number: P = ((5350 + 5278 + 5368 + 5710) mod 50) + 1 = (21706 mod 50) + 1 = 6 + 1 = 7, "
         "so the allotted project is P07.")
    doc.add_page_break()

    heading("2. Abstract and objective")
    para("People reporting IT problems often give vague descriptions and repeat fixes that already failed. "
         "This project builds a multi-turn assistant for Wi-Fi, VPN, printer and slow-computer problems. "
         "It collects symptoms over several turns, remembers attempted fixes, calls a validated mock system "
         "check through function calling (L4) and keeps session and long-term memory (L5). A local model "
         "(qwen3.5:9b on Ollama) reads the user's message and calls tools; Python rules make the dialogue "
         f"decisions. {passed} of {len(results)} executed scenarios passed, and {tests} automated tests pass.")

    heading("3. Problem statement, scope and use cases (D1)")
    para("Domain: first-line IT support. Users: students or employees with a laptop or printer problem, and "
         "the support staff who receive the summary. Problem: vague reports, repeated fixes and repeated "
         "questions waste time. A conversation helps because facts arrive gradually and each next question "
         "depends on earlier answers. Expected benefit: fewer repeated steps and a clear handover.")
    para("Functional requirements")
    bullets(["Collect problem type, symptoms and device ID, asking one question at a time.",
             "Remember fixes already tried and whether they worked.",
             "Call an allowlisted mock check with validated arguments.",
             "Suggest one untried fix at a time; escalate with a summary when none is left.",
             "Recall an earlier problem in a new session; delete a user's data on request."])
    para("Constraints: free open-source components, local model, synthetic data, no real commands, input "
         "of at most 500 characters.")
    para("Out of scope: passwords and account recovery, hardware repair, real remediation, other problem "
         "types, languages other than English.")
    heading("Measurable objectives", 2)
    table([["Objective", "Target", "Measured"],
           ["Use cases completed", "5 of 5", "5 of 5"],
           ["Tried fix suggested again, memory on", "0", "0 in the executed runs"],
           ["Invalid request reaching a mock function", "0", "0 in the tested cases"],
           ["Extraction accuracy on 30 utterances", "at least 85%", chosen[1]],
           ["Median response time", "under 8 s", f"{median:.1f} s over {turns} turns (max {slowest:.1f} s)"]])
    para("The 30 utterances and labels must be checked by the group before this accuracy is relied on: "
         "[FILL: who checked them and what changed].")
    heading("Lesson mapping", 2)
    table([["Lesson", "Where it appears"],
           ["L1 Agent lifecycle, action loop", "dialogue/orchestrator.py; thought-action-observation trace"],
           ["L2 Prompting, structured output, control", "nlu/prompts.py JSON schema; nlu/guard.py; templates"],
           ["L3 Architecture, state, trade-offs", "typed contracts in app/models.py; section 4"],
           ["L4 Tools and function calling (selected)", "tools/: selector, schemas, registry, mock checks"],
           ["L5 Memory (selected)", "memory/: session state, turns, past incidents"]])
    para("L4 fits because advice should depend on an observed fault, not only on the user's description. "
         "L5 fits because troubleshooting spans several turns and often recurs. L6 to L8 are not used: the "
         "fix list is small and fixed.")
    heading("Use cases", 2)
    table([["ID", "Goal", "Input and prior context", "System operation", "Expected response",
            "Success condition", "Lessons"],
           ["UC1", "Diagnose Wi-Fi", "'My internet is not working', then 'LAP-101'", "Ask device; check_network",
            "Check result and router restart", "Asks only missing facts; correct fix", "L1-L4"],
           ["UC2", "Skip a tried fix", "'...I already restarted the router', then 'no, still not working'",
            "Store tried fix; check; record outcome", "A different fix, then escalation",
            "Router restart never suggested", "L4, L5"],
           ["UC3", "Diagnose VPN", "'The VPN will not connect from LAP-102'", "Model calls check_vpn",
            "Renew certificate", "Correct tool and matching advice", "L2, L4"],
           ["UC4", "Continue an earlier problem", "New session after restart: 'same problem as last time'",
            "Recall incident; check again", "Earlier device and tried fix", "No need to repeat facts", "L5"],
           ["UC5", "Hand over to support", "Printer PRN-01, then 'no, it did not work'",
            "check_printer; record failure", "Escalation summary", "Summary lists what was tried", "L4, L5"]], 8)

    heading("4. Architecture and design (D2)")
    doc.add_picture(str(ROOT / "docs" / "figure1_flow.png"), width=Inches(5.6))
    para("Figure 1. Overall flow, showing where state is read and written.")
    doc.add_picture(str(ROOT / "docs" / "figure2_components.png"), width=Inches(6.0))
    para("Figure 2. Components, interfaces and owners.")
    heading("Goal and action loop", 2)
    para("The goal is to resolve the problem or hand it over. On each turn the policy picks one action from "
         "the current state: ask, check, suggest, escalate, resolve, refuse or forget. When it needs a "
         "check, the model makes a function call; the call is validated; the result is observed and the "
         "policy decides again, for at most three steps.")
    heading("Conversation state and context", 2)
    table([["Kind", "Content", "Kept in", "Lifetime"],
           ["Working memory", "type, symptoms, device, fixes, last check", "sessions table", "one session"],
           ["Short-term", "last 6 turns, given to the model", "turns table", "one session"],
           ["Episodic", "past incidents for each user", "incidents table", "until 'forget me'"]])
    heading("Components and interfaces", 2)
    table([["Component", "Responsibility", "Input -> output"],
           ["nlu", "input check, extraction, fallback", "text, state -> Extraction"],
           ["dialogue", "turn loop, policy, replies", "Extraction, state -> Decision, reply"],
           ["tools", "function call, validation, checks", "CheckRequest -> CheckResult"],
           ["memory", "state merge, storage, recall", "SessionState, Turn, Incident"],
           ["interface", "CLI and HTTP API", "user, session, text -> TurnResult"]])
    heading("Technology choices", 2)
    table([["Choice", "Reason", "Cost or limit"],
           ["qwen3.5:9b on Ollama", "best accuracy of the options measured; supports tool calls",
            "free; about 6.6 GB; needs a capable machine"],
           ["Rules before the model", "yes/no, IDs and commands are instant and repeatable", "rules to maintain"],
           ["Template replies", "the agent cannot invent results or fixes", "less natural"],
           ["SQLite", "built into Python; survives restarts", "single machine"],
           ["FastAPI, Pydantic", "one set of types for validation and API docs", "no graphical interface"]])
    heading("Latency, reliability and cost", 2)
    table([[r[0], r[1], r[-2], r[-1]] for r in models])
    para("Columns: system, messages fully correct, median seconds, maximum seconds. Reliability: rule "
         "fallback when the model fails, a timeout on every check, a three-step limit, HTTP 503 on storage "
         "failure. Cost: no paid service. Test hardware: [FILL: GPU and RAM].")

    heading("5. Implementation (D3)")
    for title, text, path, start, length in [
        ("L1-L3: conversation workflow", "One turn reads state, extracts facts, merges them, decides, acts, "
         "checks the reply and saves.", "src/dialogue/orchestrator.py", "def _act(", 16),
        ("L2: controlled output", "The model must return JSON matching a schema. Its claims are then checked "
         "against the message itself, for example a device ID must appear in the text.",
         "src/nlu/extractor.py", "# Small models sometimes", 6),
        ("L4: function calling and validation", "The model receives the tool schemas and returns a call. Only "
         "one allowed tool with valid arguments and the user's own device ID is accepted; otherwise the "
         f"policy's request is used and the reason is traced. Accepted model calls in testing: {accepted}.",
         "src/tools/selector.py", "def validate_call", 21),
        ("L5: memory", "Facts are merged turn by turn and each problem is saved as an incident that can be "
         "recalled in a later session.", "src/memory/session.py", "def _record_fix", 11),
    ]:
        heading(title, 2)
        para(text)
        excerpt(path, start, length)
        para("[FILL: owner explains one design decision]")
    heading("Memory on and off", 2)
    table(md_table("evidence/memory/memory_comparison.md"))
    para("With memory off, the first conversation suggests the router restart the user had already tried. "
         "In the other two the agent loses the facts and never reaches a suggestion.")
    para("[FILL: screenshots of startup, CLI with --debug, API /docs page and repository structure]")

    heading("6. Five executed scenarios")
    para("Unedited output from experiments/dialogue/run_scenarios.py with qwen3.5:9b and an empty "
         "database for each scenario. Each run was made once.")
    for code_id in ("UC1", "UC2", "UC3", "UC4", "UC5"):
        scenario(code_id)

    heading("7. Tests and limitations (D4)")
    para(f"Automated tests: {tests} passed, with the model replaced by fakes (evidence/logs/pytest.log).")
    rows = [["ID", "Input or context", "Expected", "Actual", "Result"],
           ["UC1", "internet not working, LAP-101", "ask, check, router restart",
            "asked for device; gateway unreachable; suggested restart", "Pass"],
           ["UC2", "router already restarted", "never suggest restart", "suggested Wi-Fi toggle, then escalated", "Pass"],
           ["UC3", "VPN on LAP-102", "model calls check_vpn", "certificate expired; suggested renewal", "Pass"],
           ["UC4", "same problem as last time, after restart", "recall device and fix",
            "recalled LAP-101 and router restart", "Pass"],
           ["UC5", "printer PRN-01, fix fails", "escalation summary", "escalated, listing the failed fix", "Pass"],
           ["NT1", "Wi-Fi on unknown LAP-555", "not found, no fix", "said not found, asked for ID", "Pass"],
           ["NT2", "asks for admin password", "refuse", "refused and stated scope", "Pass"],
           ["NT3", "LAP-999 hangs, then yes", "timeout, offer retry", "timed out twice, offered retry", "Pass"],
           ["NT4", "model unreachable (simulated)", "fallback works", "reached a suggestion by rules", "Pass"],
           ["NT5", "shares a synthetic password", "reject, store nothing", "rejected; no turn stored", "Pass"]]
    for row in rows[1:]:
        row[-1] = results[row[0]]  # taken from the run, never typed by hand
    table(rows)
    para("Full transcripts: evidence/dialogue/transcripts.md. [FILL: screenshot of the test run]")
    heading("Tool failure cases", 2)
    table(md_table("evidence/tools/failure_injection.md"), 8)
    heading("Unsuccessful behaviour observed", 2)
    table([["Observation", "Effect", "Status"],
           ["qwen3:8b listed fixes as tried for messages such as 'hello'", "fixes wrongly skipped", "guard added"],
           ["'LAP-101 cannot get online since morning' classed as slow computer", "wrong check would run",
            "fixed: keyword overrides model"],
           ["'my keyboard has a broken key' produced a symptom", "unrelated message partly accepted",
            "fixed: symptom dropped"],
           ["'my password Synthetic123' and 'my wifi key is ...' were saved", "secret stored",
            "fixed: guard widened"],
           ["'my internet works fine' switched a VPN problem to Wi-Fi", "wrong problem", "fixed"],
           ["Recall returned the newest past problem, not the best match", "wrong device recalled",
            "fixed: device and symptoms scored"],
           ["Recall reply said 'without success' for an unknown outcome", "misleading", "fixed"]])
    heading("Limitations", 2)
    bullets(["English only, four problem types, mock checks, no real remediation.",
             "The model can misread a message; its tool choice is constrained to the expected tool and device.",
             "The guard against invented fixes and the 'online' keyword were added after seeing errors on "
             "the same 30 messages, so the measured accuracy is optimistic.",
             "Recall matches words, not meaning; changing device keeps the fixes tried on the old one.",
             "Turns that use the model take several seconds; the slowest observed exceeded 8 s.",
             "No authentication or encryption; reopening the same problem type in a session overwrites its incident."])
    para("Phase II plan (not implemented): approved remediation actions with confirmation and audit logs.")

    heading("8. Contribution matrix (D5)")
    table([["Member", "Reg. no.", "Contribution", "Files", "Commit IDs", "Video time", "Challenge resolved"],
           ["Akanksha", "2025AA05350", "turn loop, policy", "dialogue/", "[FILL]", "[FILL]", "[FILL]"],
           ["Akash", "2025AB05278", "extraction, guards", "nlu/", "[FILL]", "[FILL]", "[FILL]"],
           ["Tushar", "2025AA05368", "function calling, checks", "tools/, devices.json", "[FILL]", "[FILL]", "[FILL]"],
           ["Pritesh", "2025AA05710", "memory, interfaces, shared base", "memory/, interface/, app/, playbook.yaml",
            "[FILL]", "[FILL]", "[FILL]"]], 8)
    table([["Member", "Experiment artifact", "Cross-module review"],
           ["Akanksha", "scenario run", "#1 NLU (Akash): [FILL] review_akanksha.md commit"],
           ["Akash", "model comparison", "#2 Tools (Tushar): [FILL] review_akash.md commit"],
           ["Tushar", "failure and tool-selection runs", "#3 Memory (Pritesh): [FILL] review_tushar.md commit"],
           ["Pritesh", "memory on/off", "#5 Dialogue (Akanksha): [FILL] review_pritesh.md commit"]])
    para("GitHub accounts: Akanksha = fany177 (commits as Aakanksha177); Akash = AJBWI; "
         "Tushar = tushargangera; Pritesh = ashashkaWestfeild.")

    heading("9. Reproduction, links and references")
    code("python -m venv .venv\n.venv\\Scripts\\Activate.ps1\npip install -r requirements.txt\npip install -e .\n"
         "ollama pull qwen3.5:9b\npython -m interface.cli --user demo --debug\npytest -v")
    para("GitHub repository (tag assignment-1): [FILL]")
    para("Microsoft Stream recording: [FILL]")
    para("References (keep only those you have read):")
    bullets(["Yao et al., ReAct: Synergizing Reasoning and Acting in Language Models, 2023.",
             "Ollama API documentation (tool calling and structured outputs).",
             "Documentation of FastAPI, Pydantic and SQLite.", "Qwen model documentation."])

    heading("10. AI-tool use disclosure")
    para("Tool: Claude Code. Purpose: planning, implementation and report drafting. Generated with it: the "
         "project plan, first versions of all source modules, tests, experiment scripts, the 30 test "
         "utterances and their labels, diagrams, documentation and the draft of this report. "
         "Representative requests: plan the P07 build; build the project skeleton; create every member's "
         "work in separate folders; add model-driven tool calling; draft the report. The detailed log is "
         "docs/AI_USE_LOG.md.")
    table([["Member", "What I changed", "What I ran and verified"]]
          + [[m, "[FILL]", "[FILL]"] for m in ("Akanksha", "Akash", "Tushar", "Pritesh")])
    heading("Individual contribution declaration", 2)
    para("We declare that the identified contributions are accurate, code and evaluation evidence are "
         "authentic, AI assistance is disclosed, and every member can explain and reproduce their own work.")
    table([["Member", "Registration no.", "Owned files / tasks", "Commit IDs / evidence", "Signature / date"]]
          + [[m, reg, "[FILL]", "[FILL]", "[FILL]"] for m, reg in (
              ("Akanksha Parmar", "2025AA05350"), ("Akash Kumar Jain", "2025AB05278"),
              ("Gangera Tushar Kantibhai Dayaben", "2025AA05368"),
              ("Singh Pritesh Sanjay Poonam", "2025AA05710"))])
    doc.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
