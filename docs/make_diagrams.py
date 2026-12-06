"""Draw the two report diagrams with matplotlib: python docs/make_diagrams.py"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).parent
PLAIN, STATE, MODEL = "#eef2f7", "#fff1cc", "#e2f0d9"


def canvas(height):
    fig, ax = plt.subplots(figsize=(9, 9 * height / 100))
    ax.set_xlim(-4, 101)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, colour=PLAIN, size=9):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.5",
                                facecolor=colour, edgecolor="#44546a", linewidth=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size)


def arrow(ax, start, end, label="", at=None):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="->", color="#44546a", linewidth=1))
    if label:
        x, y = at or ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        ax.text(x, y, label, fontsize=8, ha="left", va="center", color="#333333")


def flow():
    fig, ax = canvas(118)
    steps = [
        (106, "User message (CLI or API)", PLAIN),
        (95, "1. Input check: empty, too long, secrets", PLAIN),
        (84, "2. READ session state and last 6 turns (SQLite)", STATE),
        (73, "3. Extraction: rules, else local model, else rule fallback", MODEL),
        (62, "4. Merge facts into state; on recall, READ past incidents", STATE),
        (51, "5. Dialogue policy chooses the next action", PLAIN),
        (25, "7. Template reply, then output check", PLAIN),
        (14, "8. WRITE state, both turns and incident (SQLite)", STATE),
        (3, "Reply and trace to the user", PLAIN),
    ]
    for y, text, colour in steps:
        box(ax, 4, y, 62, 7, text, colour)
    for upper, lower in zip(steps, steps[1:]):
        if upper[0] != 51:
            arrow(ax, (35, upper[0]), (35, lower[0] + 7))
    box(ax, 4, 38, 62, 7, "6. Model calls a tool; validator; mock system check", MODEL)
    arrow(ax, (22, 51), (22, 45), "check needed", (23, 48))
    arrow(ax, (48, 45), (48, 51), "observation (max 3 steps)", (49, 48))
    ax.plot([4, 0, 0], [54.5, 54.5, 28.5], color="#44546a", linewidth=1)
    arrow(ax, (0, 28.5), (4, 28.5))
    ax.text(-2, 41.5, "ask / suggest / escalate / resolve / refuse", fontsize=8, rotation=90,
            ha="center", va="center")
    box(ax, 72, 95, 26, 7, "Rejected: reply,\nnothing saved")
    arrow(ax, (66, 98.5), (72, 98.5))
    for y, colour, text in ((22, STATE, "state read or written"), (13, MODEL, "uses the local model"),
                            (4, PLAIN, "plain Python")):
        box(ax, 72, y, 26, 6, text, colour, 8)
    fig.savefig(OUT / "figure1_flow.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def components():
    fig, ax = canvas(92)
    box(ax, 28, 81, 44, 9, "interface/  (Pritesh)\ncli.py, api.py")
    box(ax, 28, 52, 44, 14, "dialogue/  (Akanksha)\norchestrator.py\npolicy.py, replies.py")
    box(ax, 0, 23, 30, 15, "nlu/  (Akash)\nguard, extractor,\nfallback, llm_client", MODEL)
    box(ax, 35, 23, 30, 15, "tools/  (Tushar)\nselector, schemas,\nregistry, mock_checks")
    box(ax, 70, 23, 30, 15, "memory/  (Pritesh)\nsession, episodic,\nstore", STATE)
    box(ax, 0, 2, 30, 9, "Ollama\nqwen3.5:9b (local)", MODEL)
    box(ax, 35, 2, 30, 9, "data/devices.json\n(synthetic)")
    box(ax, 70, 2, 30, 9, "SQLite: sessions,\nturns, incidents", STATE)
    box(ax, 78, 54, 22, 10, "data/\nplaybook.yaml")
    arrow(ax, (42, 81), (42, 66), "user, session, text", (21, 74))
    arrow(ax, (58, 66), (58, 81), "TurnResult", (60, 74))
    arrow(ax, (34, 52), (15, 38), "text -> Extraction", (1, 46))
    arrow(ax, (50, 52), (50, 38), "CheckRequest\n-> CheckResult", (51, 46))
    arrow(ax, (66, 52), (85, 38), "state, turns,\nincidents", (81, 46))
    arrow(ax, (72, 59), (78, 59))
    arrow(ax, (15, 23), (15, 11))
    arrow(ax, (50, 23), (50, 11))
    arrow(ax, (85, 23), (85, 11), "READ / WRITE", (86, 17))
    arrow(ax, (35, 30), (30, 30))
    ax.text(32.5, 33, "model", fontsize=7, ha="center")
    fig.savefig(OUT / "figure2_components.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    flow()
    components()
    print("wrote figure1_flow.png and figure2_components.png")
