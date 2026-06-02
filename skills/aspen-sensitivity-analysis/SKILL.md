---
name: "aspen-sensitivity-analysis"
description: "Use when an agent needs to run a controlled sensitivity study on a cumene process with explicit sweep variables, tracked outputs, and an auditable engineering basis."
---

# Aspen Sensitivity Analysis

## When To Use

Use this skill for one-factor or small multi-factor sweeps on cumene operating conditions, especially reactor temperature, benzene-to-propylene ratio, pressure, or an energy variable that affects selectivity, conversion, or utilities.

## Benchmark Basis

- Literature basis: Hazmi 2022 sensitivity study on cumene production from integrated alkylation and transalkylation
- Local executable anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Local thermodynamic basis: `SRK`
- Key literature variables to respect: benzene/propylene ratio, reactant temperature, reactant pressure, cumene selectivity, propylene conversion
- Local executable sweep nodes for this repo:
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED`
  - `\Data\Streams\PROPENE\Input\TEMP\MIXED`
  - `\Data\Streams\PROPENE\Input\PRES\MIXED`
- Locked local baseline for comparison:
  - benzene total flow `100.0`
  - propene feed temperature `25.0`
  - propene feed pressure `12.2365946`

## Workflow

1. State the sweep variable, range, step size, and response variables before touching the model.
2. Verify the model basis matches the intended cumene benchmark and note any mismatch with the literature case.
3. Capture a baseline run.
4. Sweep one variable at a time unless the request explicitly calls for a designed experiment.
5. For each step:
   - set the variable
   - rerun the simulation
   - read run status first
   - read only the declared response variables
6. Mark failed runs instead of interpolating through them.
7. Summarize monotonicity, turning points, and infeasible regions.

## Guardrails

- Do not widen the variable list mid-study.
- Do not compare numeric results to the paper as if they are identical when the local case is only basis-aligned.
- Do not omit failed points.
- Do not report an optimum without the objective and constraints written down.

## Deliverable

Return:

- sweep definition
- baseline value
- per-run result table
- best feasible point by the chosen criterion
- note on whether the local benchmark is exact-match or basis-match relative to the paper
