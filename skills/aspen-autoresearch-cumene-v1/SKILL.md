---
name: "aspen-autoresearch-cumene-v1"
description: "Use when an agent needs to run a guarded experiment-and-review loop on the local cumene Aspen benchmark, push throughput toward a target, and summarize screening economics after each iteration."
---

# Aspen Autoresearch Cumene v1

## When To Use

Use this skill when an agent must improve or stress-test the local cumene benchmark through a repeatable closed loop:

- define a production target
- change a short list of manipulated variables
- rerun Aspen on copied cases
- review each run for feasibility
- summarize CAPEX, OPEX, NPV, and ROI on a screening basis

## Benchmark Basis

- Local executable anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Thermodynamic basis: `SRK`
- Locked fresh-feed baseline:
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Streams\PROPENE\Input\TOTFLOW\MIXED = 105.26`
- Locked reactor baseline:
  - `\Data\Blocks\RT1\Input\NTUBE = 2500`
  - `\Data\Blocks\RT1\Input\LENGTH = 6.0`
- Locked column baseline:
  - `C-1 NSTAGE = 16`, `BASIS_RR = 4.12794786`
  - `C-2 NSTAGE = 20`, `BASIS_RR = 0.66`
  - `C-3 NSTAGE = 30`, `BASIS_RR = 0.9`
- Baseline product anchor:
  - `\Data\Streams\CUMENE\Output\RES_MASSFLOW = 11.8610289 t/h`

## Workflow

1. Copy the benchmark case into a dedicated workspace before any mutation.
2. Write the target product rate and the hard feasibility rule.
3. Capture the baseline run with no overrides.
4. For each iteration, change only a bounded design set:
   - benzene feed flow
   - propylene feed flow
   - reactor tube count
   - reactor tube length
   - column stages and reflux ratios only when prior runs fail
5. Run Aspen, save the mutated case, and capture structured JSON.
6. Review the run using explicit rules:
   - `run_status == 0` means the run is feasible under this v1 guardrail
   - nonzero `run_status` means the iteration is recorded but not treated as a validated design point
   - compare actual cumene `RES_MASSFLOW` against the target and prior best feasible case
7. Compute screening economics for every run:
   - CAPEX from throughput-scaled equipment revamp heuristics
   - OPEX from feed cost, water, maintenance, labor, and utility credits
   - NPV and ROI from the stated project-life assumptions
8. Stop after the configured iteration budget or once a feasible target-meeting case is found.

## Guardrails

- Do not overwrite the original Aspen installation case.
- Do not claim the economics are Aspen ACCE or APEA results unless that tool produced them directly.
- Do not call a nonzero-run-status case the best design, even if its economics look better.
- Do not silently change the thermodynamic method, reaction basis, or topology.
- Do not mix screening economics with literature validation. Keep them as separate claims.

## Deliverable

Return:

- target and baseline production rates
- iteration-by-iteration design changes
- saved case paths
- best feasible iteration
- highest screening-NPV iteration
- economics plots for CAPEX, OPEX, NPV, and ROI
- explicit note on whether the target was met with `run_status = 0`
