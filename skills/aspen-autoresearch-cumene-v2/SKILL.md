---
name: "aspen-autoresearch-cumene-v2"
description: "Use when an agent needs to run a guarded experiment-and-review loop on the local cumene Aspen benchmark, push throughput toward a target, and separate validated operating points from failed or nonphysical iterations."
---

# Aspen Autoresearch Cumene v2

## When To Use

Use this skill when an agent must iteratively improve or stress-test the local cumene model through a bounded closed loop:

- define a production target
- choose a short manipulated-variable set
- rerun Aspen on copied cases
- review each run for feasibility and physical sanity
- summarize screening economics without confusing them with validated simulator output

## Benchmark Basis

- Local executable anchor: `2.1 Cumene Plant Base Case Model.bkp`
- Thermodynamic basis: `SRK`
- Fresh-feed baseline:
  - `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 100.0`
  - `\Data\Streams\PROPENE\Input\TOTFLOW\MIXED = 105.26`
- Reactor baseline:
  - `\Data\Blocks\RT1\Input\NTUBE = 2500`
  - `\Data\Blocks\RT1\Input\LENGTH = 6.0`
- Column baseline:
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
   - column stages and reflux ratios only when prior runs fail or throughput is near a boundary
5. Run Aspen, save the mutated case, and capture structured JSON.
6. Review each run with explicit rules:
   - `run_status == 0` means the run is validated under the current guardrail
   - nonzero `run_status` means the point is recorded but not treated as a validated operating point
   - reject any point with an obvious physical inconsistency such as product mass flow exceeding fresh-feed mass by a material margin
   - compare actual `CUMENE RES_MASSFLOW` against the target and prior best validated case
7. Compute screening economics for every recorded run, but separate:
   - validated points
   - failed points
   - nonphysical points
8. Stop after the iteration budget, once a validated target-meeting point is found, or once repeated failures show the search has crossed a process limit rather than a local tuning issue.

## Guardrails

- Do not overwrite the original Aspen installation case.
- Do not call a target met unless the point is both physically sane and `run_status == 0`.
- Do not let failed runs determine the “best feasible” design.
- Do not claim the economics are Aspen ACCE or APEA results unless that tool produced them directly.
- Do not silently change the thermodynamic method, reaction basis, or topology.
- Do not mix literature validation with screening economics.

## Deliverable

Return:

- target and baseline production rates
- iteration-by-iteration design changes
- saved case paths
- best validated iteration
- highest screening-NPV iteration
- list of failed or nonphysical iterations with the reason they were excluded
- economics plots for CAPEX, OPEX, NPV, and ROI
- explicit note on whether the target was met with `run_status = 0`
