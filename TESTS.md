# Tests

This repo validates two things:

1. the skill files are structurally usable by an agent runtime
2. the documented cumene benchmark matches a real local Aspen Plus example
3. each proposed skill has at least one executable scenario mapped to the real cumene benchmark
4. the local process retrieval stack can recover the intended blocks, streams, nodes, and scenario facts
5. the autoresearch workflow can run a bounded 10-iteration cumene campaign and emit screening economics artifacts

## Commands

Run the skill-doc validation:

```bash
python scripts/validate_skills.py
```

Run the per-skill scenario matrix:

```bash
python scripts/run_skill_scenarios.py
```

Capture the local energy-analysis cumene benchmark:

```bash
python scripts/cumene_baseline.py --case energy --run --output benchmarks/cumene_energy_reference.json
```

Use `--timeout-seconds` when you want an explicit Aspen execution ceiling:

```bash
python scripts/cumene_baseline.py --case simple --run --timeout-seconds 60
```

Capture the local small cumene smoke-test case:

```bash
python scripts/cumene_baseline.py --case simple --run --output benchmarks/cumene_simple_reference.json
```

Sensitivity-style perturbation on the real cumene benchmark:

```bash
python scripts/cumene_baseline.py --case energy --run --set \Data\Streams\BENZENE\Input\TOTFLOW\MIXED=110 --output benchmarks/cumene_energy_benzene110.json
```

Troubleshooting-style perturbation that intentionally destabilizes the benchmark:

```bash
python scripts/cumene_baseline.py --case energy --run --set \Data\Streams\PROPENE\Input\TEMP\MIXED=35 --output benchmarks/cumene_energy_propene_temp35.json
```

Build the local hybrid process knowledge base:

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e .
.venv\Scripts\python.exe scripts/build_process_knowledge_base.py
```

Run a retrieval smoke test:

```bash
.venv\Scripts\python.exe scripts/query_process_knowledge_base.py --query "Which valve is in the cumene benchmark?" --kind block
```

Run the retrieval evaluation set:

```bash
.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"
```

Run the autonomous cumene experiment-and-review workflow:

```bash
.venv\Scripts\python.exe scripts/run_autoresearch_cumene.py --iterations 10 --target-cumene-massflow 100
```

## Pass Criteria

- Every `SKILL.md` has YAML frontmatter with `name` and `description`.
- Every `SKILL.md` has the sections `When To Use`, `Benchmark Basis`, `Workflow`, `Guardrails`, and `Deliverable`.
- `benchmarks/skill_scenarios_summary.json` reports 6 of 6 scenario passes.
- The energy benchmark reports `property_method = SRK`.
- The energy benchmark opens, runs without Aspen execution errors, and returns `run_status = 0`.
- The simple benchmark opens, runs without Aspen execution errors, and returns `run_status = 0`.
- The retrieval stack builds `sandbox/process_knowledge.sqlite3`, `sandbox/qdrant/`, `sandbox/observability/traces.jsonl`, and `sandbox/evals/latest_eval.json`.
- The retrieval evaluation suite reports full pass rate on the curated benchmark set.
- The autoresearch run writes per-iteration `.bkp` and `.json` files plus:
  - `autoresearch_summary.json`
  - `autoresearch_metrics.csv`
  - `autoresearch_economics.png`
  - `autoresearch_report.md`

## Comparison With Real Cumene Process

The comparison target is the local Aspen example:

- `C:\Program Files\AspenTech\Aspen Plus V14.0\GUI\Examples\Energy Analysis\2.1 Cumene Plant Base Case Model.bkp`

Comparison matrix:

| Check | Literature basis | Real local case expectation |
| --- | --- | --- |
| Property method | Cumene papers and local Aspen example commonly use cubic EOS workflows | `SRK` |
| Reactor basis | Vapor-phase benzene alkylation with propylene | Reactor block present in local case as `RT1` |
| Separation train | Three-column light-out-first train | `C-1`, `C-2`, `C-3` present |
| Recycle basis | Benzene recycle to reactor feed | `C6RYCLE` stream present |
| Fuel impurity basis | Fresh propylene feed contains 5% propane in demo guide | Fuel-gas and depropanizer handling present in local case |
| Dynamic risk basis | Reactor plus three columns plus recycle | Same topology is present, but local case is steady-state and not a complete Dynamics model |

## Recorded Results

After running the scripts in this repo, update or confirm these values:

- `benchmarks/cumene_energy_reference.json`
  - property method: `SRK`
  - run status: confirmed `0`
  - key blocks expected: `C-1`, `C-2`, `C-3`, `RT1`, `H-1`, `WHB`
  - selected stream snapshot:
    - `PROPENE`: `RES_TEMP 25.0`, `RES_MOLEFLOW 105.26`
    - `C6RYCLE`: `RES_MOLEFLOW 566.668201`
    - `CUMENE`: `RES_MOLEFLOW 99.000268`
- `benchmarks/cumene_simple_reference.json`
  - property method: `SRK`
  - run status: confirmed `0`
  - key blocks expected: `REACTOR`, `COOL`, `SEP`
  - selected stream snapshot:
    - `FEED`: `RES_TEMP 220.0`, `RES_MOLEFLOW 80.0`
    - `PRODUCT`: `RES_MOLEFLOW 41.9524729`, `RES_VFRAC 0.0`
- `benchmarks/cumene_energy_benzene110.json`
  - run status: confirmed `0`
  - applied override: `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 110`
  - observed effect relative to baseline:
    - `C6RYCLE` mole flow increased from `566.668201` to `623.316741`
    - `CUMENE` mole flow increased from `99.000268` to `108.897101`
    - `HEAVYS` mole flow increased from `666.668472` to `733.313813`
- `benchmarks/cumene_energy_propene_temp35.json`
  - run status: confirmed `1`
  - applied override: `\Data\Streams\PROPENE\Input\TEMP\MIXED = 35`
  - use this case as a troubleshooting trigger, not as a successful sensitivity point
- `benchmarks/skill_scenarios_summary.json`
  - basics: benchmark opens, runs, and retains `SRK`
  - troubleshooting: propene temperature upset triggers nonzero run status
  - sensitivity: benzene feed increase raises `CUMENE` mole flow
  - optimization: best feasible candidate in the tested set is benzene feed `110`
  - distillation: `C-1`, `C-2`, and `C-3` exist and the benchmark product streams remain readable
  - safety/dynamics: topology checks pass, but dynamic equivalence remains explicitly unproven
- `sandbox/process_knowledge.sqlite3`
  - exact entities and relations for the benchmark process are persisted locally
- `sandbox/qdrant/`
  - semantic index is persisted locally in Qdrant local mode
- `sandbox/observability/traces.jsonl`
  - retrieval build, query, and evaluation runs emit JSONL spans
- `sandbox/evals/latest_eval.json`
  - retrieval benchmark captures pass/fail per query and overall accuracy

## Interpretation Rules

- If the local Aspen example differs from a paper on exact numeric targets, keep the skill aligned to the paper's engineering basis and document the mismatch.
- Do not claim exact literature reproduction unless the property method, feed basis, topology, and target outputs all match and the real case values have been checked.
- For the dynamic-simulation skill, treat the local case as a topology and terminology benchmark, not proof of full disturbance-response equivalence.
- The skill tests in this repo currently prove structural validity plus real Aspen execution on the benchmark cases. They do not yet prove a full autonomous agent runtime executed every skill end to end.
- The autoresearch test proves the repo can run a bounded closed loop on the cumene benchmark and score it with screening economics. It does not prove that Aspen ACCE or APEA economics were automated.
- The retrieval tests prove that a local hybrid index can recover named process facts. They do not prove that vector search alone is sufficient to infer full Aspen connectivity.
