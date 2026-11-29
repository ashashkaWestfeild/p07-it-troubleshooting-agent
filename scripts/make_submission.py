"""Check for unfinished items and build the single submission ZIP.

    python scripts/make_submission.py GROUP_ID            # refuses while items are pending
    python scripts/make_submission.py GROUP_ID --check    # only list what is pending
"""
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ["report", "src", "tests", "experiments", "evidence", "docs", "data", "scripts"]
FILES = ["README.md", "requirements.txt", "requirements-docs.txt", "pyproject.toml", ".env.example", ".gitignore",
         "CONTRIBUTIONS.md", "STREAM_LINK.txt"]
SKIP_PARTS = {"__pycache__", ".pytest_cache", ".venv"}
SKIP_SUFFIXES = {".pyc", ".db"}
SKIP_NAMES = {"Report_DRAFT.docx", "report_outline.md", "build_report.py", ".env"}


def pending(group_id: str) -> list[str]:
    problems = []
    report = ROOT / "report" / f"Group_{group_id}_A1_PhaseI_Report.pdf"
    if not report.exists():
        problems.append(f"report/{report.name} is missing")
    if "https://github.com/" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        problems.append("README.md has no repository link")
    stream = (ROOT / "STREAM_LINK.txt").read_text(encoding="utf-8")
    if not re.search(r"https://\S+", stream):
        problems.append("STREAM_LINK.txt has no link")
    rows = [line for line in (ROOT / "CONTRIBUTIONS.md").read_text(encoding="utf-8").splitlines()
            if re.match(r"\| (Akanksha|Akash|Tushar|Pritesh) ", line)]
    if any(not cell.strip() for line in rows for cell in line.strip("|").split("|")):
        problems.append("CONTRIBUTIONS.md has empty cells")
    if len(list((ROOT / "docs" / "reviews").glob("review_*.md"))) < 4:
        problems.append("fewer than four reviews in docs/reviews/")
    if not (ROOT / ".git").exists():
        problems.append("not a git repository, so there is no commit history")
    if not list((ROOT / "evidence").rglob("*.png")):
        problems.append("no screenshots (.png) under evidence/")
    return problems


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    group_id = sys.argv[1]
    problems = pending(group_id)
    for problem in problems:
        print("PENDING:", problem)
    if "--check" in sys.argv:
        return
    if problems:
        sys.exit("ZIP not built. Finish the items above.")
    target = ROOT.parent / f"Group_{group_id}_A1_PhaseI.zip"
    paths = [ROOT / name for name in FILES]
    paths += [p for folder in FOLDERS for p in (ROOT / folder).rglob("*") if p.is_file()]
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            relative = path.relative_to(ROOT)
            if (path.exists() and not SKIP_PARTS & set(relative.parts)
                    and path.suffix not in SKIP_SUFFIXES and path.name not in SKIP_NAMES
                    and not any(part.endswith(".egg-info") for part in relative.parts)):
                archive.write(path, relative.as_posix())
    print(f"wrote {target}. Open it and check the contents before uploading.")


if __name__ == "__main__":
    main()
