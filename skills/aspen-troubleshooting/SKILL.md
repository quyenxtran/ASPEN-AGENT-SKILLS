---
name: "aspen-troubleshooting"
description: "Use when an Aspen Plus cumene model will not converge, gives suspicious product results, or appears to violate its intended recycle, separation, or thermodynamic basis."
---

# Aspen Troubleshooting

## When To Use

Use this skill when a cumene model fails to run, converges to a suspicious state, produces impossible product splits, or loses the intended benzene recycle and column behavior.

## Benchmark Basis

- Local anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Thermodynamic basis: `SRK`
- Process basis: vapor-phase alkylation, depropanizer, benzene recycle column, cumene column
- Primary literature basis: Luyben 2010
- Locked diagnosis baseline:
  - `\Data\Streams\PROPENE\Input\TEMP\MIXED = 25.0`
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Streams\C6RYCLE\Output\RES_MOLEFLOW = 566.668201`
  - `\Data\Streams\CUMENE\Output\RES_MOLEFLOW = 99.000268`

## Workflow

1. Capture the untouched baseline on the local benchmark.
2. Check the property method before checking unit operations.
3. Check run status and block status.
4. Check whether feed, recycle, and product streams are in the expected phase and pressure regime.
5. Check the three-column train in order: `C-1`, `C-2`, `C-3`.
6. Check whether the benzene recycle stream still returns to reactor feed.
7. Change one variable at a time, rerun, and record the effect.
8. If the issue is unresolved after three scoped changes, stop and summarize the likely failure class.

## Guardrails

- Never change multiple assumptions at once during diagnosis.
- Do not switch property packages as a first response.
- Do not accept a run with `run_status != 0`.
- Do not call a product acceptable unless the corresponding product stream was actually read.

## Deliverable

Return:

- failure class
- evidence collected
- variables changed
- final run status
- whether the model was restored to benchmark-consistent behavior
