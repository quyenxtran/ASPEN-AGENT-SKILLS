from __future__ import annotations

import argparse
import json

from aspen_skills.config import load_settings
from aspen_skills.process_index import AspenProcessKnowledgeBase


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=3, help="Hit cutoff for pass/fail.")
    args = parser.parse_args()

    settings = load_settings()
    knowledge_base = AspenProcessKnowledgeBase(settings)
    summary = knowledge_base.evaluate(limit=args.limit)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

