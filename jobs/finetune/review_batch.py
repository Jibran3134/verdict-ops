"""Prepare unlabeled, source-backed case drafts. No generated scores or human reviews."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from app.db import Repository
from app.retrieval import search
from app.schemas import IdeaInput, Profile
from jobs.snapshot import DEFAULT, restore

DESTINATION = Path(__file__).resolve().parents[2] / "data/snapshots/annotation-cases.json.gz"
TOPICS = [
    ("traceback-tutor", "Python traceback tutor", "python traceback debugging", ["python"], "Explain one pasted Python traceback, highlight the failing line, and save a small glossary of errors. Do not execute submitted code."),
    ("csv-validator", "CSV schema checker", "python csv pandas validation", ["python", "sql"], "Let a user upload one CSV file, define expected columns and types, and download a report of invalid rows. Keep processing local."),
    ("sql-migrations", "SQL migration checklist", "database sql migration", ["python", "sql"], "Compare two SQL schema files and produce a review checklist for changed tables and columns. Generate a report without changing a database."),
    ("api-diff", "API response comparer", "api json comparison", ["python"], "Compare two saved JSON API responses, highlight changed fields, and export a compatibility report. Start with uploaded files instead of live credentials."),
    ("package-compatibility", "Python dependency checker", "python package dependency version", ["python"], "Read a requirements file, flag conflicting version constraints using supplied package metadata, and explain the conflicts in a local report."),
    ("git-checklist", "Git change checklist", "git code review", ["python"], "Read a local Git diff and help students record a checklist of changed files, tests run, and outstanding review questions. Do not push changes."),
    ("issue-triage", "Repository issue organizer", "github issue project", ["python", "react"], "Import a public issue export, group issues by labels and similar wording, and let a maintainer mark duplicates manually. Never close issues automatically."),
    ("notes-search", "Local study-note search", "search notes text", ["python"], "Index a folder of plain-text study notes, search keywords, and show matching excerpts with file links. Keep the files on the user's machine."),
    ("error-flashcards", "Debugging flashcards", "python error learning", ["python", "react"], "Let a learner save an error, its explanation, and a short flashcard. Provide a simple review queue without inventing answers or executing code."),
    ("query-explainer", "SQL query learning board", "sql query database", ["python", "sql"], "Let a student annotate a SQL query clause by clause, attach reference examples, and save a study board. Start with one SQL dialect and no live database connection."),
    ("log-redaction", "Log redaction preview", "python logging privacy", ["python"], "Load a small log file, preview user-defined redaction patterns, and export a redacted copy. Keep the original untouched and show that pattern matches need review."),
    ("command-reference", "CLI reference finder", "python command documentation", ["python"], "Search an imported set of command documentation, show the exact matching excerpt, and let users bookmark examples. Do not execute the suggested commands."),
    ("fixture-organizer", "Test fixture organizer", "python pytest testing", ["python"], "Catalog JSON test fixtures, validate their structure, and link each fixture to the test that uses it. Start with one repository and editable metadata."),
    ("async-monitor", "Background job monitor", "python async task queue", ["python", "react"], "Display the state and timing of jobs from one local queue export and let a student inspect failed jobs. The first version is a read-only dashboard."),
    ("data-recipes", "Pandas recipe notebook", "pandas dataframe python", ["python"], "Let learners organize short dataframe transformations, attach explanations and sample inputs, and search their saved recipes. Do not run arbitrary uploaded notebooks."),
    ("accessibility-review", "Accessibility review tracker", "web accessibility html", ["react"], "Let a reviewer record accessibility findings, affected page URLs, screenshots and fixes in one project. Use a manual checklist rather than claiming automatic compliance."),
    ("license-inventory", "Dependency license inventory", "package license dependency", ["python"], "Read a supplied dependency metadata export, display license identifiers, and flag missing entries for human review. Do not present the output as legal advice."),
    ("study-planner", "Course workload planner", "learning schedule task", ["python", "react"], "Let a student enter course tasks and available team hours, arrange weekly work, and see overload warnings. Start with manual input and no external calendar integration."),
    ("question-curator", "Programming question curator", "python question learning", ["python"], "Search an imported set of public programming questions, preserve source links, and let a tutor save a small reading list with their own notes."),
    ("annotation-board", "Text-label review board", "text classification annotation", ["python", "react"], "Load a small text dataset, let two reviewers assign categories, and export disagreements for discussion. Keep draft labels separate from approved examples."),
]
EVALUATION_FAMILIES = {"csv-validator", "sql-migrations", "issue-triage"}


def build_cases(repo):
    cases = []
    snapshot_hash = hashlib.sha256(DEFAULT.read_bytes()).hexdigest()
    for variant in range(4):
        for family, title, query, skills, scope in TOPICS:
            questions = search(repo, query, limit=3, kind="question")["evidence"]
            products = search(repo, query, limit=3, kind="product")["evidence"]
            found = [item for pair in zip(questions, products) for item in pair]
            found += questions + products + search(repo, query, limit=8)["evidence"]
            selected, seen = [], set()
            for evidence in found:
                if evidence["independent_key"] in seen:
                    continue
                seen.add(evidence["independent_key"])
                # Match the inference input: at most six excerpts, at most 450 characters each.
                selected.append({**evidence, "quote": evidence["quote"][:450]})
                if len(selected) == 6:
                    break
            profile = Profile(
                skills=[["python"], ["python", "sql"], ["react"], ["python", "react", "sql"]][variant],
                hours_per_week=[5, 10, 15, 20][variant], weeks_available=[4, 6, 4, 8][variant],
                team_size=[1, 2, 1, 2][variant], compute=["laptop", "laptop", "free_gpu", "laptop"][variant],
                goal=["course_project", "portfolio", "course_project", "startup"][variant],
            )
            cases.append({
                "seed_id": f"{family}-{variant + 1}", "group_id": family,
                "split": "evaluation" if family in EVALUATION_FAMILIES else "train",
                "idea": IdeaInput(title=title, description=scope, niche=query, required_skills=skills).model_dump(),
                "profile": profile.model_dump(), "evidence": selected,
                "context_status": "AI-authored project scope and synthetic student constraints. A student must curate and confirm them before labeling. Effort is intentionally unset.",
                "snapshot_sha256": snapshot_hash,
            })
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DESTINATION)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path; existing review drafts are preserved")
    repo = Repository("sqlite:///:memory:")
    repo.migrate()
    restore(repo, only_if_empty=True)
    cases = build_cases(repo)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(filename=str(args.output), mode="wb", mtime=0) as stream:
        stream.write(json.dumps({"version": 1, "purpose": "Unlabeled review drafts, not training examples", "pilot_size": 12, "cases": cases}).encode())
    print(json.dumps({"case_drafts": len(cases), "potential_dimension_rows": len(cases) * 6, "labels": 0, "human_checks": 0}))


if __name__ == "__main__":
    main()
