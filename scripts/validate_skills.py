from __future__ import annotations

import sys
from pathlib import Path


REQUIRED_ROOT_FILES = ["README.md", "SKILLS.md", "TESTS.md"]
REQUIRED_SECTIONS = [
    "## When To Use",
    "## Benchmark Basis",
    "## Workflow",
    "## Guardrails",
    "## Deliverable",
]


def has_frontmatter(text: str) -> bool:
    return text.startswith("---\n") and "\n---\n" in text[4:]


def validate_skill(path: Path) -> list[str]:
    errors: list[str] = []
    text = path.read_text(encoding="utf-8")

    if not has_frontmatter(text):
        errors.append(f"{path}: missing YAML frontmatter")
        return errors

    frontmatter_end = text.find("\n---\n", 4)
    frontmatter = text[4:frontmatter_end]

    if "name:" not in frontmatter:
        errors.append(f"{path}: frontmatter missing name")
    if "description:" not in frontmatter:
        errors.append(f"{path}: frontmatter missing description")

    for section in REQUIRED_SECTIONS:
        if section not in text:
            errors.append(f"{path}: missing section {section}")

    return errors


def main():
    repo_root = Path(__file__).resolve().parents[1]
    errors: list[str] = []

    for filename in REQUIRED_ROOT_FILES:
        path = repo_root / filename
        if not path.exists():
            errors.append(f"missing required root file: {filename}")

    skill_paths = sorted(repo_root.glob("skills/*/SKILL.md"))
    if not skill_paths:
        errors.append("no skill files found under skills/*/SKILL.md")

    for path in skill_paths:
        errors.extend(validate_skill(path))

    if errors:
        for error in errors:
            print(error)
        sys.exit(1)

    print(f"validated {len(skill_paths)} skill files")


if __name__ == "__main__":
    main()
