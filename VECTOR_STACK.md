# Hybrid Retrieval Stack

This repo now includes a local-first retrieval sandbox for Aspen process knowledge.

## Why Hybrid Instead Of Vector-Only

Vector search helps with fuzzy engineering questions:

- "which stream is the recycle benzene loop?"
- "what valve is in the cumene benchmark?"
- "where is the reactor input geometry stored?"

But process topology and Aspen node paths are exact data. They should not live only inside embeddings. The stack therefore splits responsibilities:

- `SQLite`: exact entities, relations, node paths, evaluation history
- `Qdrant`: semantic retrieval over process descriptions, skill text, and benchmark facts
- `OpenTelemetry`: run traces
- `Phoenix` optional: UI for traces and evaluation review through OTLP HTTP

## Sandbox Layout

The runtime writes only under `sandbox/`:

- `sandbox/process_knowledge.sqlite3`
- `sandbox/qdrant/`
- `sandbox/observability/traces.jsonl`
- `sandbox/evals/latest_eval.json`

These paths are ignored by git.

## Concurrency Note

`QdrantClient(path=...)` local mode is single-process. Use sequential commands against the same sandbox path. If you need concurrent readers or multiple agents at once, run Qdrant server mode instead of the embedded local store.

## Commands

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe scripts/build_process_knowledge_base.py
.venv\Scripts\python.exe scripts/query_process_knowledge_base.py --query "Which valve is in the cumene benchmark?"
.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

## Phoenix

Phoenix is optional. The stack always writes JSONL traces locally. To forward traces into Phoenix, run Phoenix and set:

```bash
set OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=http://127.0.0.1:6006/v1/traces
```

Then rerun any query or evaluation command. The same spans will continue to be written to `sandbox/observability/traces.jsonl`.
