from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from aspen_skills.config import load_settings
from aspen_skills.process_index import AspenProcessKnowledgeBase


class ProcessStackTest(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        os.environ["ASPEN_SKILLS_SANDBOX_ROOT"] = self.temp_dir.name
        os.environ["ASPEN_SKILLS_QDRANT_PATH"] = str(Path(self.temp_dir.name) / "qdrant")
        os.environ["ASPEN_SKILLS_SQLITE_PATH"] = str(Path(self.temp_dir.name) / "process_knowledge.sqlite3")
        os.environ["ASPEN_SKILLS_TRACE_PATH"] = str(Path(self.temp_dir.name) / "observability" / "traces.jsonl")
        settings = load_settings(REPO_ROOT)
        self.knowledge_base = AspenProcessKnowledgeBase(settings)
        self.knowledge_base.rebuild()

    def tearDown(self):
        self.knowledge_base.close()
        self.temp_dir.cleanup()
        for key in [
            "ASPEN_SKILLS_SANDBOX_ROOT",
            "ASPEN_SKILLS_QDRANT_PATH",
            "ASPEN_SKILLS_SQLITE_PATH",
            "ASPEN_SKILLS_TRACE_PATH",
        ]:
            os.environ.pop(key, None)

    def test_query_returns_valve(self):
        response = self.knowledge_base.query("Which valve is in the cumene benchmark?", kind="block", limit=3)
        self.assertEqual(response["hits"][0]["entity_id"], "block:energy:V1")

    def test_query_returns_cumene_product_stream(self):
        response = self.knowledge_base.query("What is the cumene product stream?", kind="stream", limit=3)
        hit_ids = [hit["entity_id"] for hit in response["hits"]]
        self.assertIn("stream:energy:CUMENE", hit_ids)

    def test_eval_suite_passes(self):
        summary = self.knowledge_base.evaluate(limit=3)
        self.assertEqual(summary["passed"], summary["total"])


if __name__ == "__main__":
    unittest.main()
