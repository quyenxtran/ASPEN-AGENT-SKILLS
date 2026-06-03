# ASPEN-AGENT-SKILLS

`ASPEN-AGENT-SKILLS` is a repository of agent skills for Aspen Plus and Aspen HYSYS work. The focus is not generic simulator advice. Each skill is grounded in a real process basis, a named literature source, and a runnable local Aspen example so the workflow can be tested against something concrete.

The first benchmark in this repo is a cumene production train from the local Aspen Plus V14.0 installation:

- Primary executable case: `C:\Program Files\AspenTech\Aspen Plus V14.0\GUI\Examples\Energy Analysis\2.1 Cumene Plant Base Case Model.bkp`
- Secondary small case: `C:\Program Files\AspenTech\Aspen Plus V14.0\GUI\Examples\Bulk Chemicals\cumene.bkp`

The current basis combines local Aspen example assets with published cumene references:

- William L. Luyben, *Design and Control of the Cumene Process*, 2010
- Hilman Ali Hazmi, *Process Simulation and Sensitivity Analysis of Cumene Production from an Integrated Alkylation and Transalkylation Reaction*, 2022
- Carlos Murillo et al., *Deviation propagation analysis along a cumene process by using dynamic simulations*, 2018
- AspenTech local file: `2. Cumene Plant Demo Guide.pdf`

## Benchmark Basis

The local Aspen energy-analysis cumene case and its demo guide define the executable benchmark for this repo:

- Thermodynamic package: `SRK`
- Steam utility package present in the model: `STEAMNBS`
- Process basis: benzene alkylation with fresh propylene that contains 95 mol% propylene and 5 mol% propane
- High-level topology: feed-effluent heat exchange, furnace, reactor, depropanizer, benzene recycle column, cumene splitter, recycle benzene loop
- Key local block names from the benchmark case: `C-1`, `C-2`, `C-3`, `E-1`, `E-2`, `E-3`, `H-1`, `M-1`, `M-2`, `P-1`, `P-2`, `P-3`, `RT1`, `V1`, `WHB`
- Locked local baseline values used in this repo:
  - `\Data\Streams\PROPENE\Input\TEMP\MIXED = 25.0`
  - `\Data\Streams\PROPENE\Input\PRES\MIXED = 12.2365946`
  - `\Data\Streams\PROPENE\Input\TOTFLOW\MIXED = 105.26`
  - `\Data\Streams\BENZENE\Input\TEMP\MIXED = 25.0`
  - `\Data\Streams\BENZENE\Input\PRES\MIXED = 1.03322745`
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Blocks\RT1\Input\NTUBE = 2500`
  - `\Data\Blocks\RT1\Input\LENGTH = 6.0`
  - `\Data\Blocks\RT1\Input\DIAM = 0.0763`

The smaller `cumene.bkp` case is also retained because it runs quickly and exposes a minimal reactor-separator-recycle structure for smoke testing.

## Repository Layout

- [SKILLS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/SKILLS.md>) indexes the available skills and their process basis.
- `skills/*/SKILL.md` contains the actual skill instructions.
- [TESTS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/TESTS.md>) captures validation commands, expected checks, and comparison notes against the real cumene benchmark.
- [PAPER_COMPARISON.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/PAPER_COMPARISON.md>) compares each skill's current benchmark evidence against the named technical papers.
- [VECTOR_STACK.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/VECTOR_STACK.md>) documents the local hybrid retrieval, observability, and evaluation stack.
- `scripts/cumene_baseline.py` opens a local Aspen case with COM, captures benchmark metadata, and writes JSON.
- `scripts/cumene_baseline.py` opens a local Aspen case with COM, captures benchmark metadata, writes JSON, and fails cleanly if an Aspen run exceeds the configured timeout.
- `scripts/validate_skills.py` lints the skill files for required frontmatter and structure.
- `scripts/run_skill_scenarios.py` executes one benchmark scenario per skill and summarizes pass/fail outcomes.
- `scripts/run_autoresearch_cumene.py` runs a 10-step experiment-and-review loop against copied cumene cases, writes per-iteration `.bkp` files, computes screening economics, and plots CAPEX, OPEX, NPV, and ROI.
- `scripts/build_process_knowledge_base.py` builds a local hybrid knowledge base using SQLite and Qdrant local mode.
- `scripts/query_process_knowledge_base.py` runs semantic-plus-structured retrieval over the cumene benchmark assets.
- `scripts/evaluate_process_knowledge_base.py` scores a curated retrieval benchmark and records evaluation history.
- `benchmarks/` stores generated benchmark captures used in comparisons.
- `src/aspen_skills/` contains the retrieval stack, deterministic local embeddings, screening economics helpers, and tracing helpers.
- `tests/test_process_stack.py` validates the retrieval stack without requiring Aspen COM.

## How To Use

1. Open the skill you want from `skills/`.
2. Use that skill as the operating procedure for an AI agent that can call Aspen MCP tools.
3. Keep the agent on the same process basis named in the skill. Do not silently swap property methods, feed basis, or benchmark cases.
4. Run the validation commands in [TESTS.md](<C:/Users/qtran47/Aspen Simulation Local/ASPEN-SKILLS/TESTS.md>) after updating any skill.

## Prerequisites

- Windows with Aspen Plus installed
- A Python interpreter with `pywin32` available
- Access to the local Aspen example files referenced in this repo
- An Aspen MCP stack or an equivalent Aspen COM workflow for executing the skill steps

## Local Validation

The repo includes four validations:

- Skill-doc validation: frontmatter, naming, and required sections
- Real Aspen comparison: open the local cumene case, verify the property package and topology, and capture benchmark values
- Per-skill scenario validation: execute one real-process scenario per skill and record the outcome
- Retrieval build validation: rebuild a local process knowledge base from the repo benchmark assets
- Retrieval benchmark validation: query the knowledge base and check that expected entities are retrieved

Run them with:

```bash
python scripts/validate_skills.py
python scripts/cumene_baseline.py --case energy --run --output benchmarks/cumene_energy_reference.json
python scripts/cumene_baseline.py --case simple --run --output benchmarks/cumene_simple_reference.json
python scripts/cumene_baseline.py --case energy --run --set \Data\Streams\BENZENE\Input\TOTFLOW\MIXED=110 --output benchmarks/cumene_energy_benzene110.json
python scripts/run_skill_scenarios.py
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe scripts/build_process_knowledge_base.py
.venv\Scripts\python.exe scripts/query_process_knowledge_base.py --query "Which valve is in the cumene benchmark?" --kind block
.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
.venv\Scripts\python.exe scripts/run_autoresearch_cumene.py --iterations 10 --target-cumene-massflow 100
```

## Autoresearch v1

The repo now includes a guarded autonomous experiment-and-review workflow for the local cumene benchmark:

- skill: `skills/aspen-autoresearch-cumene-v1/SKILL.md`
- runner: `scripts/run_autoresearch_cumene.py`
- default workspace: `C:\Users\qtran47\Aspen Simulation Local\Cumene\autoresearch_v1`

The runner uses real Aspen Plus executions for every iteration, but the economics are a screening surrogate built from explicit feed, utility, and throughput-scaled equipment assumptions. Treat the resulting CAPEX, OPEX, NPV, and ROI numbers as planning metrics, not Aspen Economic Evaluation output.

## Current Limits

- The repo does not bundle Aspen model files. It references local Aspen installation examples.
- The skills are process-grounded, but not all literature sources expose enough public detail for exact numeric reproduction. Where that happens, the skill keeps the paper's engineering basis and tests against the nearest local executable Aspen example.
- Dynamic-simulation skills in this repo document the control and deviation workflow, but they do not claim that the local steady-state example is a full drop-in replacement for the paper's Aspen Dynamics model.
- The retrieval sandbox is intentionally local-first. It uses deterministic hash embeddings for offline repeatability, so semantic quality is bounded by the curated process metadata and not by a domain-specific embedding model.
