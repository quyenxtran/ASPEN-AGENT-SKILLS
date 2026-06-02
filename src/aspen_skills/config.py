from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _resolve_path(value: str, repo_root: Path) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return repo_root / path


@dataclass(frozen=True)
class Settings:
    repo_root: Path
    sandbox_root: Path
    qdrant_path: Path
    sqlite_path: Path
    trace_path: Path
    collection_name: str
    vector_size: int

    def ensure_directories(self) -> None:
        self.sandbox_root.mkdir(parents=True, exist_ok=True)
        self.qdrant_path.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.trace_path.parent.mkdir(parents=True, exist_ok=True)


def load_settings(repo_root: Path | None = None) -> Settings:
    root = repo_root or Path(__file__).resolve().parents[2]
    sandbox_root = _resolve_path(os.getenv("ASPEN_SKILLS_SANDBOX_ROOT", "sandbox"), root)
    qdrant_path = _resolve_path(os.getenv("ASPEN_SKILLS_QDRANT_PATH", str(sandbox_root / "qdrant")), root)
    sqlite_path = _resolve_path(
        os.getenv("ASPEN_SKILLS_SQLITE_PATH", str(sandbox_root / "process_knowledge.sqlite3")),
        root,
    )
    trace_path = _resolve_path(
        os.getenv("ASPEN_SKILLS_TRACE_PATH", str(sandbox_root / "observability" / "traces.jsonl")),
        root,
    )
    collection_name = os.getenv("ASPEN_SKILLS_COLLECTION", "aspen_process_entities")
    vector_size = int(os.getenv("ASPEN_SKILLS_VECTOR_SIZE", "256"))
    return Settings(
        repo_root=root,
        sandbox_root=sandbox_root,
        qdrant_path=qdrant_path,
        sqlite_path=sqlite_path,
        trace_path=trace_path,
        collection_name=collection_name,
        vector_size=vector_size,
    )

