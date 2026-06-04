# ASPEN-AGENT-SKILLS

`ASPEN-AGENT-SKILLS` is a repo for reusable Aspen-oriented agent skills, local validation scripts, retrieval tooling, and a guarded autoresearch workflow for process iteration.

This repo is meant to be used in two ways:

1. as a library of `SKILL.md` instructions for coding or process agents
2. as a local execution harness for Aspen Plus COM-based testing on Windows

## What Is Here

- [SKILLS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/SKILLS.md>): index of the available skills
- `skills/*/SKILL.md`: the actual skill instructions
- [TESTS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/TESTS.md>): validation commands and expected checks
- [PAPER_COMPARISON.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/PAPER_COMPARISON.md>): comparison notes against literature-backed workflows
- [VECTOR_STACK.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/VECTOR_STACK.md>): local retrieval, observability, and evaluation stack
- `scripts/cumene_baseline.py`: open, modify, run, and save Aspen cases through COM
- `scripts/run_skill_scenarios.py`: execute one real scenario per skill
- `scripts/run_autoresearch_cumene.py`: run the v1 closed-loop experiment-and-review workflow
- `scripts/build_process_knowledge_base.py`: build the local structured + vector process index
- `scripts/evaluate_process_knowledge_base.py`: run retrieval evaluation
- `src/aspen_skills/`: retrieval helpers, telemetry, embeddings, and screening economics
- `benchmarks/`: generated JSON captures used by tests and comparisons

## Prerequisites

- Windows
- Aspen Plus installed locally
- Python 3.11+
- `pywin32` available in the environment used to run the scripts

The Aspen scripts assume access to local Aspen example files referenced inside the repo scripts. The repo does not bundle vendor model files.

## Setup

Create the virtual environment and install the repo in editable mode:

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
```

## How To Use The Skills

Open a skill from `skills/` and use it as the operating procedure for an agent that can work with Aspen through MCP tools or direct COM-backed wrappers.

Basic usage pattern:

1. pick the relevant skill from `skills/`
2. copy the Aspen case before making changes
3. run the workflow described in that `SKILL.md`
4. save the modified case and capture outputs as JSON
5. rerun the validation commands in [TESTS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/TESTS.md>) if you changed skill logic or process assumptions

The skills in this repo are written to constrain agent behavior:

- they expect explicit objectives and constraints
- they require saved copies before destructive edits
- they separate feasible runs from failed runs
- they distinguish screening economics from validated Aspen results

## Main Workflows

### Validate Skill Files

```bash
python scripts/validate_skills.py
```

This checks frontmatter and required sections across all `SKILL.md` files.

### Run Aspen Scenario Checks

```bash
.venv\Scripts\python.exe scripts/run_skill_scenarios.py
```

This runs one real process scenario per skill and writes the scenario summary into `benchmarks/`.

### Build And Evaluate The Process Knowledge Base

```bash
.venv\Scripts\python.exe scripts/build_process_knowledge_base.py
.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py
```

This creates:

- `sandbox/process_knowledge.sqlite3`
- `sandbox/qdrant/`
- `sandbox/observability/traces.jsonl`
- `sandbox/evals/latest_eval.json`

Qdrant local mode is single-process. Run the build and evaluation steps sequentially.

### Run The Autoresearch Workflow

```bash
.venv\Scripts\python.exe scripts/run_autoresearch_cumene.py --iterations 10 --target-cumene-massflow 100
```

Default output workspace:

- `C:\Users\qtran47\Aspen Simulation Local\Cumene\autoresearch_v1`

The workflow writes:

- per-iteration saved Aspen cases
- per-iteration JSON captures
- `autoresearch_summary.json`
- `autoresearch_metrics.csv`
- `autoresearch_report.md`
- `autoresearch_economics.png`

## How To Read The Autoresearch Results

The autoresearch runner uses real Aspen executions, but the economics are a screening model implemented in [src/aspen_skills/economics.py](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/src/aspen_skills/economics.py>).

Interpretation rules:

- `run_status == 0` is the current feasibility guardrail
- nonzero `run_status` means the point is recorded but not treated as a validated operating point
- screening `CAPEX`, `OPEX`, `NPV`, and `ROI` are planning metrics, not Aspen Economic Evaluation output
- mass-balance-invalid failed points are flagged so they do not silently distort conclusions

## Recommended Command Order

For a clean local run:

```bash
python scripts/validate_skills.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
.venv\Scripts\python.exe scripts/build_process_knowledge_base.py
.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py
.venv\Scripts\python.exe scripts/run_skill_scenarios.py
.venv\Scripts\python.exe scripts/run_autoresearch_cumene.py --iterations 10 --target-cumene-massflow 100
```

## Current Limits

- The repo is local-first and Windows-first.
- The repo does not automate Aspen Economic Evaluation directly.
- The retrieval layer is useful for process facts and workflow memory, but it is not a substitute for exact Aspen node access.
- Dynamic and safety-oriented skills here are workflow aids, not proof of full Aspen Dynamics equivalence.
