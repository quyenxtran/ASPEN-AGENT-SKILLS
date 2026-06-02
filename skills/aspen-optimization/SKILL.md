---
name: "aspen-optimization"
description: "Use when an agent needs to optimize a cumene Aspen model while preserving its thermodynamic basis, identifying tradeoffs clearly, and separating literature objectives from local executable constraints."
---

# Aspen Optimization

## When To Use

Use this skill for objective-driven Aspen work such as reducing utility demand, improving selectivity, improving conversion, or exploring reactor-separation-recycle tradeoffs in the cumene process.

## Benchmark Basis

- Primary literature basis: Luyben 2010, *Design and Control of the Cumene Process*
- Local executable anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Thermodynamic basis: `SRK`
- Engineering tradeoffs from the paper: reactor size versus temperature, selectivity versus recycle flow, reactor size versus recycle flow, and economics dominated by reactant consumption
- Locked local optimization baseline:
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Streams\PROPENE\Input\TOTFLOW\MIXED = 105.26`
  - `\Data\Blocks\RT1\Input\NTUBE = 2500`
  - `\Data\Blocks\RT1\Input\LENGTH = 6.0`
  - baseline `\Data\Streams\CUMENE\Output\RES_MOLEFLOW = 99.000268`

## Workflow

1. Write the objective in one sentence.
2. Write the hard constraints in one sentence each.
3. Confirm the cumene benchmark basis before changing any manipulated variable.
4. Start from the benchmark case and record the baseline objective value.
5. Choose a short manipulated-variable set that matches the declared objective.
6. Evaluate changes incrementally and rerun after each change.
7. Keep a table of manipulated variables, run status, and objective metrics.
8. Stop when the objective improves no longer justify the added complexity or when a constraint becomes active.

## Guardrails

- Do not call a run optimal if constraints are violated.
- Do not mix economics, selectivity, and utilities into one implicit objective.
- Do not change the property method or reaction basis during optimization.
- Do not claim literature-level optimum reproduction unless the local case and published case are demonstrably the same.

## Deliverable

Return:

- objective
- constraints
- variables changed
- best feasible candidate found
- comparison against baseline
- note on local-case versus literature-case equivalence
