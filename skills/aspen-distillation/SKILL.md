---
name: "aspen-distillation"
description: "Use when an agent needs a column-focused workflow for the cumene distillation train, including depropanizer, benzene recycle column, and cumene splitter behavior."
---

# Aspen Distillation

## When To Use

Use this skill when the main problem is inside the cumene separation train: wrong light-ends removal, poor benzene recycle recovery, poor cumene purity, or excessive heavy carryover.

## Benchmark Basis

- Local executable anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Column train from Aspen demo guide: depropanizer, benzene column, cumene column
- Local block names: `C-1`, `C-2`, `C-3`
- Thermodynamic basis: `SRK`
- Locked local separation baseline:
  - recycle stream `C6RYCLE`
  - product stream `CUMENE`
  - heavies stream `HEAVYS`
  - baseline `CUMENE` product `RES_MOLEFLOW = 99.000268`
  - baseline `HEAVYS` product `RES_MOLEFLOW = 666.668472`

## Workflow

1. Confirm all three columns exist and the benchmark case runs cleanly.
2. Check the light-out-first separation intent before changing specs.
3. Diagnose in process order:
   - `C-1`: light-ends removal
   - `C-2`: benzene recovery and recycle
   - `C-3`: cumene product versus heavies split
4. Read column-adjacent stream results after each run.
5. Change only one column variable at a time unless the request explicitly targets interactions.
6. Record the effect on product, recycle, and heavies streams after every change.

## Guardrails

- Do not optimize downstream purity while ignoring upstream disturbance.
- Do not alter multiple columns in one blind step.
- Do not treat column success as proven unless the associated stream outputs were checked.
- Do not detach the distillation train from the recycle logic.

## Deliverable

Return:

- column that limited performance
- evidence from adjacent streams
- changes tested
- final product and recycle impact
