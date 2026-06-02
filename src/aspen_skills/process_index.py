from __future__ import annotations

import json
import re
import sqlite3
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models

from aspen_skills.config import Settings
from aspen_skills.embed import HashEmbeddingModel
from aspen_skills.telemetry import configure_tracing


ENERGY_REFERENCE = "benchmarks/cumene_energy_reference.json"
ENERGY_UPSET = "benchmarks/cumene_energy_propene_temp35.json"
ENERGY_SENSITIVITY = "benchmarks/cumene_energy_benzene110.json"
README_PATH = "README.md"
TESTS_PATH = "TESTS.md"
VECTOR_DOCS_PATH = "VECTOR_STACK.md"

BLOCK_ROLES = {
    "C-1": "depropanizer distillation column",
    "C-2": "benzene recycle distillation column",
    "C-3": "cumene splitter distillation column",
    "E-1": "heat exchanger",
    "E-2": "heat exchanger",
    "E-3": "heat exchanger",
    "H-1": "furnace heater",
    "M-1": "mixer",
    "M-2": "mixer",
    "P-1": "pump",
    "P-2": "pump",
    "P-3": "pump",
    "RT1": "alkylation reactor",
    "V1": "pressure letdown valve",
    "WHB": "waste heat boiler",
}

STREAM_ROLES = {
    "PROPENE": "fresh propylene feed stream",
    "BENZENE": "fresh benzene feed stream",
    "C6RYCLE": "recycle benzene loop stream",
    "CUMENE": "cumene product stream",
    "HEAVYS": "heavy aromatics bottoms stream",
    "FGTOFUEL": "fuel gas stream",
}

KEY_NODES = [
    {
        "entity_id": "node:energy:propene_temp",
        "name": r"\Data\Streams\PROPENE\Input\TEMP\MIXED",
        "description": "fresh propylene feed temperature input node",
        "baseline_value": 25.0,
        "parent_id": "stream:energy:PROPENE",
    },
    {
        "entity_id": "node:energy:propene_pressure",
        "name": r"\Data\Streams\PROPENE\Input\PRES\MIXED",
        "description": "fresh propylene feed pressure input node",
        "baseline_value": 12.2365946,
        "parent_id": "stream:energy:PROPENE",
    },
    {
        "entity_id": "node:energy:propene_flow",
        "name": r"\Data\Streams\PROPENE\Input\TOTFLOW\MIXED",
        "description": "fresh propylene total molar flow input node",
        "baseline_value": 105.26,
        "parent_id": "stream:energy:PROPENE",
    },
    {
        "entity_id": "node:energy:benzene_temp",
        "name": r"\Data\Streams\BENZENE\Input\TEMP\MIXED",
        "description": "fresh benzene feed temperature input node",
        "baseline_value": 25.0,
        "parent_id": "stream:energy:BENZENE",
    },
    {
        "entity_id": "node:energy:benzene_pressure",
        "name": r"\Data\Streams\BENZENE\Input\PRES\MIXED",
        "description": "fresh benzene feed pressure input node",
        "baseline_value": 1.03322745,
        "parent_id": "stream:energy:BENZENE",
    },
    {
        "entity_id": "node:energy:benzene_flow",
        "name": r"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED",
        "description": "fresh benzene total molar flow input node used for sensitivity and optimization",
        "baseline_value": 100.0,
        "parent_id": "stream:energy:BENZENE",
    },
    {
        "entity_id": "node:energy:rt1_ntube",
        "name": r"\Data\Blocks\RT1\Input\NTUBE",
        "description": "reactor tube count input node",
        "baseline_value": 2500,
        "parent_id": "block:energy:RT1",
    },
    {
        "entity_id": "node:energy:rt1_length",
        "name": r"\Data\Blocks\RT1\Input\LENGTH",
        "description": "reactor tube length input node",
        "baseline_value": 6.0,
        "parent_id": "block:energy:RT1",
    },
    {
        "entity_id": "node:energy:rt1_diam",
        "name": r"\Data\Blocks\RT1\Input\DIAM",
        "description": "reactor tube diameter input node",
        "baseline_value": 0.0763,
        "parent_id": "block:energy:RT1",
    },
]

EVAL_QUERIES = [
    {
        "query_id": "q-valve",
        "query": "Which valve is in the cumene benchmark?",
        "expected_entity_id": "block:energy:V1",
        "kind": "block",
    },
    {
        "query_id": "q-cumene-product",
        "query": "What is the cumene product stream?",
        "expected_entity_id": "stream:energy:CUMENE",
        "kind": "stream",
    },
    {
        "query_id": "q-recycle",
        "query": "Which stream is the recycle benzene loop?",
        "expected_entity_id": "stream:energy:C6RYCLE",
        "kind": "stream",
    },
    {
        "query_id": "q-reactor-input",
        "query": "Where is reactor tube diameter configured?",
        "expected_entity_id": "node:energy:rt1_diam",
        "kind": "node",
    },
    {
        "query_id": "q-upset",
        "query": "Which change in the benchmark creates the troubleshooting failure case?",
        "expected_entity_id": "scenario:energy:propene_temp35",
        "kind": "scenario",
    },
]


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS entities (
    entity_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    case_key TEXT,
    name TEXT NOT NULL,
    source_path TEXT,
    text TEXT NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_entities_kind ON entities(kind);
CREATE INDEX IF NOT EXISTS idx_entities_case_kind ON entities(case_key, kind);
CREATE TABLE IF NOT EXISTS relations (
    source_id TEXT NOT NULL,
    relation_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    PRIMARY KEY (source_id, relation_type, target_id)
);
CREATE TABLE IF NOT EXISTS eval_queries (
    query_id TEXT PRIMARY KEY,
    query_text TEXT NOT NULL,
    expected_entity_id TEXT NOT NULL,
    kind TEXT
);
CREATE TABLE IF NOT EXISTS eval_runs (
    run_id TEXT NOT NULL,
    query_id TEXT NOT NULL,
    query_text TEXT NOT NULL,
    expected_entity_id TEXT NOT NULL,
    top_entity_id TEXT,
    top_score REAL,
    passed INTEGER NOT NULL,
    created_at REAL NOT NULL
);
"""


TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_./\\-]*")


@dataclass
class EntityRecord:
    entity_id: str
    kind: str
    case_key: str | None
    name: str
    source_path: str
    text: str
    payload: dict[str, Any]


@dataclass
class RelationRecord:
    source_id: str
    relation_type: str
    target_id: str
    payload: dict[str, Any]


def _load_json(repo_root: Path, relative_path: str) -> dict[str, Any]:
    return json.loads((repo_root / relative_path).read_text(encoding="utf-8"))


def _read_text(repo_root: Path, relative_path: str) -> str:
    return (repo_root / relative_path).read_text(encoding="utf-8")


def _skill_records(repo_root: Path) -> list[EntityRecord]:
    records: list[EntityRecord] = []
    for path in sorted(repo_root.glob("skills/*/SKILL.md")):
        skill_name = path.parent.name
        text = path.read_text(encoding="utf-8")
        condensed = " ".join(line.strip() for line in text.splitlines() if line.strip() and line != "---")
        records.append(
            EntityRecord(
                entity_id=f"skill:{skill_name}",
                kind="skill",
                case_key="energy",
                name=skill_name,
                source_path=str(path.relative_to(repo_root)).replace("\\", "/"),
                text=f"Aspen agent skill {skill_name}. {condensed}",
                payload={"skill_name": skill_name},
            )
        )
    return records


def build_corpus(repo_root: Path) -> tuple[list[EntityRecord], list[RelationRecord]]:
    baseline = _load_json(repo_root, ENERGY_REFERENCE)
    upset = _load_json(repo_root, ENERGY_UPSET)
    sensitivity = _load_json(repo_root, ENERGY_SENSITIVITY)

    records: list[EntityRecord] = []
    relations: list[RelationRecord] = []

    process_id = "process:energy"
    records.append(
        EntityRecord(
            entity_id=process_id,
            kind="process",
            case_key="energy",
            name="cumene-energy-benchmark",
            source_path=ENERGY_REFERENCE,
            text=(
                "Cumene production benchmark process in Aspen Plus. "
                "Uses SRK thermodynamics and STEAMNBS utilities. "
                "Topology includes feed-effluent heat exchange, furnace, alkylation reactor, "
                "depropanizer, benzene recycle column, cumene splitter, recycle benzene loop, "
                "and a valve. Executable local case under Aspen Plus V14 energy analysis examples."
            ),
            payload={
                "case_path": baseline["case_path"],
                "property_method": baseline["property_method"],
                "steam_basis": baseline["steam_basis"],
            },
        )
    )

    for block_name, block_type in baseline["block_types"].items():
        role = BLOCK_ROLES.get(block_name, "process unit operation")
        entity_id = f"block:energy:{block_name}"
        records.append(
            EntityRecord(
                entity_id=entity_id,
                kind="block",
                case_key="energy",
                name=block_name,
                source_path=ENERGY_REFERENCE,
                text=(
                    f"{block_name} is a {role} in the cumene Aspen benchmark. "
                    f"Aspen block type is {block_type}. "
                    f"It belongs to the steady-state cumene process flowsheet."
                ),
                payload={"block_type": block_type, "role": role},
            )
        )
        relations.append(RelationRecord(process_id, "contains", entity_id, {"kind": "block"}))

    for stream_name in baseline["stream_names"]:
        stream_entity_id = f"stream:energy:{stream_name}"
        snapshot = next(
            (item for item in baseline["selected_streams"] if item["stream"] == stream_name),
            None,
        )
        role = STREAM_ROLES.get(stream_name, "process stream")
        detail = ""
        payload: dict[str, Any] = {"role": role}
        if snapshot is not None:
            detail = (
                f" Results: temperature {snapshot['RES_TEMP']}, pressure {snapshot['RES_PRES']}, "
                f"mole flow {snapshot['RES_MOLEFLOW']}, vapor fraction {snapshot['RES_VFRAC']}."
            )
            payload.update(snapshot)
        records.append(
            EntityRecord(
                entity_id=stream_entity_id,
                kind="stream",
                case_key="energy",
                name=stream_name,
                source_path=ENERGY_REFERENCE,
                text=f"{stream_name} is the {role} in the cumene Aspen benchmark.{detail}",
                payload=payload,
            )
        )
        relations.append(RelationRecord(process_id, "contains", stream_entity_id, {"kind": "stream"}))

    for item in KEY_NODES:
        records.append(
            EntityRecord(
                entity_id=item["entity_id"],
                kind="node",
                case_key="energy",
                name=item["name"],
                source_path=README_PATH,
                text=(
                    f"Aspen node path {item['name']} is the {item['description']} "
                    f"for the cumene benchmark. Baseline value is {item['baseline_value']}."
                ),
                payload={
                    "description": item["description"],
                    "baseline_value": item["baseline_value"],
                    "parent_id": item["parent_id"],
                },
            )
        )
        relations.append(RelationRecord(item["parent_id"], "has_input_node", item["entity_id"], {}))

    records.extend(
        [
            EntityRecord(
                entity_id="scenario:energy:benzene_flow110",
                kind="scenario",
                case_key="energy",
                name="benzene-feed-sensitivity",
                source_path=ENERGY_SENSITIVITY,
                text=(
                    "Sensitivity scenario where fresh benzene feed total flow is increased to 110. "
                    "The run converges with run status 0 and cumene product mole flow increases to "
                    f"{next(item for item in sensitivity['selected_streams'] if item['stream'] == 'CUMENE')['RES_MOLEFLOW']}."
                ),
                payload=sensitivity,
            ),
            EntityRecord(
                entity_id="scenario:energy:propene_temp35",
                kind="scenario",
                case_key="energy",
                name="propene-temperature-upset",
                source_path=ENERGY_UPSET,
                text=(
                    "Troubleshooting scenario where propylene feed temperature is raised to 35 C. "
                    f"The run status becomes {upset['run_status']} and the PROPENE stream vapor fraction becomes "
                    f"{next(item for item in upset['selected_streams'] if item['stream'] == 'PROPENE')['RES_VFRAC']}."
                ),
                payload=upset,
            ),
        ]
    )
    relations.extend(
        [
            RelationRecord("node:energy:benzene_flow", "varied_in", "scenario:energy:benzene_flow110", {}),
            RelationRecord("node:energy:propene_temp", "varied_in", "scenario:energy:propene_temp35", {}),
        ]
    )

    for relative_path in [README_PATH, TESTS_PATH, VECTOR_DOCS_PATH]:
        text = _read_text(repo_root, relative_path)
        label = Path(relative_path).stem.lower()
        records.append(
            EntityRecord(
                entity_id=f"document:{label}",
                kind="document",
                case_key="energy",
                name=relative_path,
                source_path=relative_path,
                text=text,
                payload={"path": relative_path},
            )
        )

    records.extend(_skill_records(repo_root))

    for skill_record in [record for record in records if record.kind == "skill"]:
        relations.append(RelationRecord(skill_record.entity_id, "targets", process_id, {"case_key": "energy"}))

    return records, relations


def _row_to_hit(row: sqlite3.Row, score: float) -> dict[str, Any]:
    payload = json.loads(row["payload_json"])
    return {
        "entity_id": row["entity_id"],
        "kind": row["kind"],
        "case_key": row["case_key"],
        "name": row["name"],
        "source_path": row["source_path"],
        "text": row["text"],
        "payload": payload,
        "score": score,
    }


def _tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def _lexical_overlap(query_text: str, candidate_text: str) -> float:
    query_tokens = _tokenize(query_text)
    candidate_tokens = _tokenize(candidate_text)
    if not query_tokens or not candidate_tokens:
        return 0.0
    return len(query_tokens & candidate_tokens) / len(query_tokens)


def _ordered_tokens(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def _bigram_bonus(query_text: str, candidate_text: str) -> float:
    query_tokens = _ordered_tokens(query_text)
    candidate_tokens = _ordered_tokens(candidate_text)
    if len(query_tokens) < 2 or len(candidate_tokens) < 2:
        return 0.0
    query_bigrams = set(zip(query_tokens, query_tokens[1:]))
    candidate_bigrams = set(zip(candidate_tokens, candidate_tokens[1:]))
    return 0.5 * len(query_bigrams & candidate_bigrams)


class AspenProcessKnowledgeBase:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.embedder = HashEmbeddingModel(settings.vector_size)
        self.client = QdrantClient(path=str(settings.qdrant_path))
        self.tracer = configure_tracing(settings)

    @contextmanager
    def _connect(self):
        connection = sqlite3.connect(self.settings.sqlite_path)
        connection.row_factory = sqlite3.Row
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def rebuild(self) -> dict[str, Any]:
        with self.tracer.start_as_current_span("process_index.rebuild") as span:
            started = time.time()
            records, relations = build_corpus(self.settings.repo_root)
            span.set_attribute("entity_count", len(records))
            span.set_attribute("relation_count", len(relations))

            with self._connect() as connection:
                connection.executescript(SCHEMA_SQL)
                connection.execute("DELETE FROM entities")
                connection.execute("DELETE FROM relations")
                connection.execute("DELETE FROM eval_queries")
                connection.executemany(
                    """
                    INSERT INTO entities(entity_id, kind, case_key, name, source_path, text, payload_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            record.entity_id,
                            record.kind,
                            record.case_key,
                            record.name,
                            record.source_path,
                            record.text,
                            json.dumps(record.payload, sort_keys=True),
                        )
                        for record in records
                    ],
                )
                connection.executemany(
                    """
                    INSERT INTO relations(source_id, relation_type, target_id, payload_json)
                    VALUES (?, ?, ?, ?)
                    """,
                    [
                        (
                            relation.source_id,
                            relation.relation_type,
                            relation.target_id,
                            json.dumps(relation.payload, sort_keys=True),
                        )
                        for relation in relations
                    ],
                )
                connection.executemany(
                    """
                    INSERT INTO eval_queries(query_id, query_text, expected_entity_id, kind)
                    VALUES (?, ?, ?, ?)
                    """,
                    [
                        (
                            query["query_id"],
                            query["query"],
                            query["expected_entity_id"],
                            query["kind"],
                        )
                        for query in EVAL_QUERIES
                    ],
                )

            if self.client.collection_exists(self.settings.collection_name):
                self.client.delete_collection(self.settings.collection_name)
            self.client.create_collection(
                collection_name=self.settings.collection_name,
                vectors_config=models.VectorParams(
                    size=self.settings.vector_size,
                    distance=models.Distance.COSINE,
                ),
            )
            points = [
                models.PointStruct(
                    id=index,
                    vector=self.embedder.embed(record.text),
                    payload={
                        "entity_id": record.entity_id,
                        "kind": record.kind,
                        "case_key": record.case_key,
                        "name": record.name,
                        "source_path": record.source_path,
                    },
                )
                for index, record in enumerate(records, start=1)
            ]
            self.client.upsert(self.settings.collection_name, points=points, wait=True)

            duration_seconds = time.time() - started
            span.set_attribute("duration_seconds", duration_seconds)
            return {
                "entities": len(records),
                "relations": len(relations),
                "collection_name": self.settings.collection_name,
                "duration_seconds": round(duration_seconds, 3),
            }

    def query(
        self,
        query_text: str,
        kind: str | None = None,
        case_key: str | None = "energy",
        limit: int = 5,
    ) -> dict[str, Any]:
        with self.tracer.start_as_current_span("process_index.query") as span:
            span.set_attribute("query_text", query_text)
            if kind:
                span.set_attribute("kind", kind)
            if case_key:
                span.set_attribute("case_key", case_key)

            with self._connect() as connection:
                lowered = query_text.lower()
                clauses = []
                params: list[Any] = []
                if kind:
                    clauses.append("kind = ?")
                    params.append(kind)
                if case_key:
                    clauses.append("case_key = ?")
                    params.append(case_key)
                clause_sql = " AND ".join(clauses)
                if clause_sql:
                    clause_sql = " AND " + clause_sql
                exact_rows = connection.execute(
                    f"""
                    SELECT * FROM entities
                    WHERE 1=1{clause_sql}
                    AND (LOWER(name) = ? OR LOWER(entity_id) = ?)
                    """,
                    params + [lowered, lowered],
                ).fetchall()

                exact_hits = {row["entity_id"]: _row_to_hit(row, 2.0) for row in exact_rows}
                lexical_rows = connection.execute(
                    f"SELECT * FROM entities WHERE 1=1{clause_sql}",
                    params,
                ).fetchall()
                lexical_hits = {}
                for row in lexical_rows:
                    overlap = _lexical_overlap(query_text, row["text"])
                    if overlap > 0:
                        lexical_hits[row["entity_id"]] = _row_to_hit(
                            row,
                            2.0 * overlap + _bigram_bonus(query_text, row["text"]),
                        )

                must_filters = []
                if kind:
                    must_filters.append(
                        models.FieldCondition(key="kind", match=models.MatchValue(value=kind))
                    )
                if case_key:
                    must_filters.append(
                        models.FieldCondition(key="case_key", match=models.MatchValue(value=case_key))
                    )
                query_filter = models.Filter(must=must_filters) if must_filters else None
                vector = self.embedder.embed(query_text)
                response = self.client.query_points(
                    collection_name=self.settings.collection_name,
                    query=vector,
                    query_filter=query_filter,
                    with_payload=True,
                    limit=max(limit * 5, 10),
                )

                hits_by_id = dict(lexical_hits)
                hits_by_id.update(exact_hits)
                for point in response.points:
                    row = connection.execute(
                        "SELECT * FROM entities WHERE entity_id = ?",
                        (point.payload["entity_id"],),
                    ).fetchone()
                    if row is None:
                        continue
                    score = (
                        float(point.score)
                        + 2.0 * _lexical_overlap(query_text, row["text"])
                        + _bigram_bonus(query_text, row["text"])
                    )
                    if point.payload["entity_id"] not in hits_by_id or score > hits_by_id[point.payload["entity_id"]]["score"]:
                        hits_by_id[point.payload["entity_id"]] = _row_to_hit(row, score)

                ranked_hits = sorted(
                    hits_by_id.values(),
                    key=lambda hit: (-hit["score"], hit["entity_id"]),
                )[:limit]

                for hit in ranked_hits:
                    related_rows = connection.execute(
                        """
                        SELECT relation_type, target_id
                        FROM relations
                        WHERE source_id = ?
                        ORDER BY relation_type, target_id
                        LIMIT 5
                        """,
                        (hit["entity_id"],),
                    ).fetchall()
                    hit["related"] = [
                        {"relation_type": row["relation_type"], "target_id": row["target_id"]}
                        for row in related_rows
                    ]

            span.set_attribute("result_count", len(ranked_hits))
            if ranked_hits:
                span.set_attribute("top_entity_id", ranked_hits[0]["entity_id"])
                span.set_attribute("top_score", ranked_hits[0]["score"])

            return {
                "query": query_text,
                "kind": kind,
                "case_key": case_key,
                "hits": ranked_hits,
            }

    def evaluate(self, limit: int = 3) -> dict[str, Any]:
        with self.tracer.start_as_current_span("process_index.evaluate") as span:
            run_id = uuid.uuid4().hex
            with self._connect() as connection:
                rows = connection.execute(
                    "SELECT query_id, query_text, expected_entity_id, kind FROM eval_queries ORDER BY query_id"
                ).fetchall()

                results = []
                passed = 0
                for row in rows:
                    response = self.query(row["query_text"], kind=row["kind"], limit=limit)
                    top_hit = response["hits"][0] if response["hits"] else None
                    hit_ids = [hit["entity_id"] for hit in response["hits"]]
                    did_pass = row["expected_entity_id"] in hit_ids
                    passed += int(did_pass)
                    results.append(
                        {
                            "query_id": row["query_id"],
                            "query": row["query_text"],
                            "expected_entity_id": row["expected_entity_id"],
                            "top_entity_id": top_hit["entity_id"] if top_hit else None,
                            "top_score": top_hit["score"] if top_hit else None,
                            "candidate_entity_ids": hit_ids,
                            "passed": did_pass,
                        }
                    )
                    connection.execute(
                        """
                        INSERT INTO eval_runs(
                            run_id, query_id, query_text, expected_entity_id, top_entity_id, top_score, passed, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            run_id,
                            row["query_id"],
                            row["query_text"],
                            row["expected_entity_id"],
                            top_hit["entity_id"] if top_hit else None,
                            top_hit["score"] if top_hit else None,
                            int(did_pass),
                            time.time(),
                        ),
                    )

            summary = {
                "run_id": run_id,
                "total": len(results),
                "passed": passed,
                "accuracy_at_limit": round(passed / len(results), 3) if results else 0.0,
                "results": results,
            }
            eval_path = self.settings.sandbox_root / "evals" / "latest_eval.json"
            eval_path.parent.mkdir(parents=True, exist_ok=True)
            eval_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            span.set_attribute("eval_total", len(results))
            span.set_attribute("eval_passed", passed)
            return summary

    def close(self) -> None:
        close = getattr(self.client, "close", None)
        if callable(close):
            close()
