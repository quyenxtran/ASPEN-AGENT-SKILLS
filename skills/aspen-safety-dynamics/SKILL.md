---
name: "aspen-safety-dynamics"
description: "Use when an agent needs a safety- and dynamics-oriented workflow for the cumene process, grounded in reactor-plus-three-column disturbance studies and careful limits on what a steady-state local case can prove."
---

# Aspen Safety Dynamics

## When To Use

Use this skill when the goal is to reason about disturbance propagation, upset response, flooding, overpressure risk, controller intent, or the extra modeling work needed before claiming dynamic validity.

## Benchmark Basis

- Primary literature basis: Murillo et al. 2018, *Deviation propagation analysis along a cumene process by using dynamic simulations*
- Local process anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Shared process basis: reactor plus three distillation columns plus recycle stream
- Literature disturbance classes: feed flowrate variation, coolant flow reduction, reboiler steam disturbance
- Local steady-state benchmark values to preserve before any upset:
  - `\Data\Streams\PROPENE\Input\TEMP\MIXED = 25.0`
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Streams\C6RYCLE\Output\RES_MOLEFLOW = 566.668201`
  - `\Data\Streams\FGTOFUEL\Output\RES_MOLEFLOW = 5.91223748`

## Workflow

1. Confirm whether the available local model is steady-state or Aspen Dynamics.
2. If the model is steady-state only, use it to validate topology, names, utilities, and nominal conditions first.
3. List the disturbance scenarios before applying any one of them.
4. For each scenario, define:
   - initiating disturbance
   - expected vulnerable equipment
   - output variables to watch
   - stop condition
5. Separate "topology confirmed" from "dynamic behavior confirmed" in the final answer.
6. If a true dynamics model exists, test one disturbance at a time and capture time-based observations explicitly.

## Guardrails

- Do not claim dynamic equivalence from a steady-state Aspen run.
- Do not claim flooding or overpressure risk without the relevant monitored variables.
- Do not change the disturbance list during a scenario run.
- Do not skip the nominal baseline.

## Deliverable

Return:

- model type available
- disturbance scenarios evaluated
- risks or vulnerabilities observed
- what was confirmed from the local case
- what still requires a true Aspen Dynamics model
