from __future__ import annotations

import json

from aspen_skills.config import load_settings
from aspen_skills.process_index import AspenProcessKnowledgeBase


def main():
    settings = load_settings()
    knowledge_base = AspenProcessKnowledgeBase(settings)
    result = knowledge_base.rebuild()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

