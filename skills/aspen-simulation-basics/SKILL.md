---
name: "aspen-simulation-basics"
description: "Use when an agent needs a disciplined, low-risk Aspen Plus workflow to open a real cumene benchmark, verify the property basis, run the case, read core results, and close cleanly."
---

# Aspen Simulation Basics

## When To Use

Use this skill for first contact with a local Aspen case, for smoke tests of an Aspen MCP server, or when a prompt asks for a simple run-review-update loop on an existing simulation.

## Benchmark Basis

- Primary local case: `2.1 Cumene Plant Base Case Model.bkp`
- Thermodynamic basis: `SRK`
- Process basis: vapor-phase benzene alkylation with benzene recycle and three downstream columns
- Local engineering clues come from AspenTech's `2. Cumene Plant Demo Guide.pdf`
- Locked baseline values for this skill:
  - `\Data\Streams\PROPENE\Input\TEMP\MIXED = 25.0`
  - `\Data\Streams\PROPENE\Input\TOTFLOW\MIXED = 105.26`
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Blocks\RT1\Input\NTUBE = 2500`

## Workflow

1. Open the local cumene benchmark in read-mostly mode first.
2. Confirm the global property method is `SRK`.
3. Confirm the expected process objects exist: `RT1`, `C-1`, `C-2`, `C-3`, `H-1`, `WHB`.
4. Run the simulation without changing the basis.
5. Read run status and a small set of benchmark outputs.
6. Close the simulation cleanly.
7. Only after the baseline is captured may you make scoped edits, preferably on a copied case.

## Guardrails

- Do not change the property method unless the user explicitly asks to re-basis the model.
- Do not overwrite the original Aspen example file.
- Do not infer success from "no exception"; read a run-status node or equivalent result.
- Do not invent stream paths. Use only verified node names from the benchmark or discover them first.

## Deliverable

Return a short baseline snapshot with:

- case path
- property method
- run status
- key block names confirmed
- 2 to 4 key stream or product metrics actually read from the case
