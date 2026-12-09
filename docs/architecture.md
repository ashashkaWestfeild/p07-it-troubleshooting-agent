# Architecture

## Overall flow
```mermaid
flowchart TD
    U[User: CLI or API] --> G1[Input check<br/>empty, length, secrets]
    G1 -->|rejected, nothing saved| U
    G1 --> L[(READ session state<br/>and recent turns)]
    L --> N[Extraction<br/>rules, else local LLM, else rule fallback]
    N --> S[Merge into session state]
    S -->|same as last time| R[(READ past incidents)]
    R --> P
    S --> P{Dialogue policy}
    P -->|missing fact| A[Ask one question]
    P -->|check needed| M[Model makes a function call]
    M --> V{Allowed tool and<br/>valid arguments?}
    V -->|yes| T[Mock check]
    V -->|no: use policy request| T
    T -->|observation, at most 3 steps| P
    P -->|untried fix| F[Suggest one fix]
    P -->|none left| E[Escalation summary]
    P -->|unsafe or unrelated| X[Refuse]
    A & F & E & X --> G2[Template reply and output check]
    G2 --> W[(WRITE state, turns, incident)]
    W --> U
```

## Components
```mermaid
flowchart LR
    subgraph interface
        CLI[cli.py]
        API[api.py]
    end
    subgraph dialogue
        O[orchestrator.py]
        PO[policy.py]
        RE[replies.py]
    end
    subgraph nlu
        GU[guard.py]
        EX[extractor.py]
        FB[fallback.py]
        LC[llm_client.py]
    end
    subgraph tools
        TS[selector.py]
        RG[registry.py]
        MC[mock_checks.py]
    end
    subgraph memory
        SE[session.py]
        EP[episodic.py]
        ST[store.py]
    end
    CLI & API -->|user, session, text| O
    O -->|TurnResult| CLI & API
    O --> GU
    O -->|text, state| EX
    EX --> FB
    EX --> LC --> OL[[Ollama]]
    O --> PO -->|Decision| O
    O --> RE
    O --> TS --> LC
    O -->|CheckRequest| RG --> MC --> D[(devices.json)]
    O --> SE
    O --> EP --> ST
    O --> ST --> DB[(SQLite)]
    PO & RE --> PB[(playbook.yaml)]
```

PNG versions for the report: `figure1_flow.png`, `figure2_components.png`.

## Interfaces
All data passed between components is typed in `src/app/models.py`.

| From -> to | Data |
|---|---|
| interface -> orchestrator | user id, session id, text |
| extractor -> orchestrator | `Extraction` |
| orchestrator <-> policy | `SessionState`, `Extraction` -> `Decision` |
| orchestrator <-> registry | `CheckRequest` -> `CheckResult` |
| orchestrator <-> memory | `SessionState`, `Turn`, `Incident` |
| orchestrator -> interface | `TurnResult` with reply, decision, state and trace |

## Technology choices
| Choice | Why | Cost and limits |
|---|---|---|
| `qwen3.5:9b` on Ollama | 30/30 extraction against 27/30 for `qwen3:8b` and 16/30 for rules (`evidence/nlu/model_comparison.md`; optimistic, as the rules were tuned on the same messages) | Free, local; median 0.68 s, worst 0.95 s per message on the Prayogshala lab GPU (RTX PRO 4500); several seconds on a laptop without a GPU; about 6.6 GB |
| Rules before the model | Yes/no, IDs and commands answer in well under 1 s and behave the same each time | Rules must be maintained |
| Template replies | The agent cannot invent a check result or a fix | Less natural wording |
| Plain Python policy | Every decision is testable and appears in the trace | New behaviour needs code |
| SQLite | Built in, survives restarts | Single machine |
| FastAPI and Pydantic | One set of types for validation and API documentation | No graphical interface |

## Reliability
Model failure or invalid output falls back to rules. Checks have a timeout and never raise.
Storage failure returns HTTP 503. The check loop is limited to `MAX_STEPS`.

## Phase II (plan only)
Approved remediation actions with confirmation and audit logs.
