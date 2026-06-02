from __future__ import annotations

import argparse
import json

from aspen_skills.config import load_settings
from aspen_skills.process_index import AspenProcessKnowledgeBase


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True, help="Natural-language process query.")
    parser.add_argument("--kind", help="Optional entity kind filter, for example block or stream.")
    parser.add_argument("--case-key", default="energy")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    settings = load_settings()
    knowledge_base = AspenProcessKnowledgeBase(settings)
    response = knowledge_base.query(
        query_text=args.query,
        kind=args.kind,
        case_key=args.case_key,
        limit=args.limit,
    )
    print(json.dumps(response, indent=2))


if __name__ == "__main__":
    main()

