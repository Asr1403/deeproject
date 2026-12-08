#!/usr/bin/env python3
"""Generate a Markdown changelog from Git commit history."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


COMMIT_FORMAT = "%H%x00%s%x00%an%x00%ad%x00%b%x1e"
TYPE_ORDER = [
    "Breaking changes",
    "Features",
    "Fixes",
    "Performance",
    "Documentation",
    "Refactoring",
    "Tests",
    "Build and CI",
    "Chores",
    "Other",
]
TYPE_LABELS = {
    "feat": "Features",
    "fix": "Fixes",
    "perf": "Performance",
    "docs": "Documentation",
    "refactor": "Refactoring",
    "test": "Tests",
    "build": "Build and CI",
    "ci": "Build and CI",
    "chore": "Chores",
    "revert": "Other",
}
CONVENTIONAL = re.compile(r"^(?P<type>[a-zA-Z]+)(?:\([^\n)]*\))?(?P<breaking>!)?:\s*(?P<subject>.+)$")


def git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], check=True, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return result.stdout


def read_commits(revision: str, limit: int | None) -> list[dict[str, str]]:
    args = ["log", f"--format={COMMIT_FORMAT}", "--date=short", "--no-decorate"]
    if limit:
        args.extend([f"--max-count={limit}"])
    args.append(revision)
    output = git(*args)
    commits = []
    for record in output.split("\x1e"):
        fields = record.strip("\n").split("\x00", 4)
        if len(fields) != 5 or not fields[0]:
            continue
        sha, subject, author, date, body = fields
        commits.append({"sha": sha, "subject": subject, "author": author,
                        "date": date, "body": body})
    return commits


def category(commit: dict[str, str]) -> tuple[str, str]:
    match = CONVENTIONAL.match(commit["subject"])
    if match:
        if match.group("breaking") or "BREAKING CHANGE:" in commit["body"]:
            return "Breaking changes", match.group("subject")
        kind = match.group("type").lower()
        return TYPE_LABELS.get(kind, "Other"), match.group("subject")
    if "BREAKING CHANGE:" in commit["body"]:
        return "Breaking changes", commit["subject"]
    return "Other", commit["subject"]


def generate(commits: list[dict[str, str]]) -> str:
    if not commits:
        return "# Changelog\n\nNo commits found for the selected range.\n"

    groups: dict[str, list[str]] = defaultdict(list)
    for commit in commits:
        label, subject = category(commit)
        short_sha = commit["sha"][:7]
        # Avoid malformed Markdown when a commit subject contains markup delimiters.
        subject = subject.replace("[", "\\[").replace("]", "\\]")
        groups[label].append(
            f"- {subject} ([`{short_sha}`](../commit/{commit['sha']})) — "
            f"{commit['author']}, {commit['date']}"
        )

    lines = ["# Changelog", "", "Generated from Git history. Do not edit by hand.", ""]
    for label in TYPE_ORDER:
        if label in groups:
            lines.extend([f"## {label}", "", *groups[label], ""])
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--revision", default="HEAD",
        help="Git revision or range to include (default: HEAD). For example: v1.0.0..HEAD",
    )
    parser.add_argument("--limit", type=int, help="maximum number of commits to include")
    parser.add_argument("--output", type=Path, default=Path("docs/CHANGELOG.md"),
                        help="Markdown output path (default: docs/CHANGELOG.md)")
    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be greater than zero")

    try:
        content = generate(read_commits(args.revision, args.limit))
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip() or "Git command failed"
        print(detail, file=sys.stderr)
        return 1

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(content, encoding="utf-8")
    print(f"Wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
