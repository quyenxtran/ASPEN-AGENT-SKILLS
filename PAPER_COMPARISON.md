# Paper Comparison

This document compares the current `ASPEN-SKILLS` benchmark results against the technical papers named in the skills. It uses only the local Aspen captures in `benchmarks/` and accessible paper abstracts or journal pages.

Validation basis on June 2, 2026:

- `python scripts/validate_skills.py` passed
- `.venv\Scripts\python.exe scripts/build_process_knowledge_base.py` passed
- `.venv\Scripts\python.exe scripts/evaluate_process_knowledge_base.py` passed with `5/5`
- `.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"` passed
- Aspen COM captures passed for:
  - `benchmarks/cumene_energy_reference.json`
  - `benchmarks/cumene_simple_reference.json`
  - `benchmarks/cumene_energy_benzene110.json`
  - `benchmarks/cumene_energy_propene_temp35.json`
  - `benchmarks/skill_scenarios_summary.json`

## Classification

No skill in this repo currently qualifies as an exact numeric paper reproduction.

| Skill | Classification | Reason |
| --- | --- | --- |
| `aspen-simulation-basics` | `basis-aligned reproduction` | Same local cumene process basis and thermodynamic package, but no paper-specific numeric target is reproduced. |
| `aspen-troubleshooting` | `basis-aligned reproduction` | Same cumene benchmark and recycle/separation basis, but the induced failure case is local to the Aspen example. |
| `aspen-sensitivity-analysis` | `basis-aligned reproduction` | Local benchmark validates directional sensitivity behavior, not Hazmi's exact reactor optimum. |
| `aspen-optimization` | `basis-aligned reproduction` | Local benchmark validates a constrained search on benzene feed, not the full economic optimization from Luyben or Gera. |
| `aspen-distillation` | `basis-aligned reproduction` | Local benchmark confirms the three-column cumene train and product roles, not a paper-specific distillation design study. |
| `aspen-safety-dynamics` | `topology/workflow validation only` | The repo uses a steady-state case and explicitly does not prove dynamic equivalence to Murillo et al. 2018. |

## Skill Mapping

### `aspen-simulation-basics`

- Sources:
  - AspenTech `2. Cumene Plant Demo Guide.pdf`
  - local case `2.1 Cumene Plant Base Case Model.bkp`
- Local evidence:
  - `property_method = SRK`
  - `run_status = 0`
  - required blocks present: `C-1`, `C-2`, `C-3`, `H-1`, `RT1`, `WHB`
- Comparison:
  - This skill is intentionally operational rather than literature-analytic.
  - It reproduces the local Aspen benchmark basis and proves that an agent can open, run, inspect, and close the benchmark without changing its thermodynamic or topology basis.
  - It does not attempt to reproduce any paper's optimum or control structure.

### `aspen-troubleshooting`

- Sources:
  - Luyben, *Design and Control of the Cumene Process*, 2010
  - AspenTech `2. Cumene Plant Demo Guide.pdf`
- Local evidence:
  - Applying `\Data\Streams\PROPENE\Input\TEMP\MIXED = 35` changes `run_status` from `0` to `1`
  - Under the upset, `PROPENE` vapor fraction becomes `1.0`
- Comparison:
  - Luyben frames the cumene process as one with meaningful recycle, selectivity, and design/control tradeoffs.
  - The repo troubleshooting skill uses the same cumene process basis, but the failure trigger is a local Aspen upset chosen to force a diagnosable non-converged state.
  - That makes this a basis-aligned troubleshooting workflow, not a reproduction of a disturbance case from the paper.

### `aspen-sensitivity-analysis`

- Sources:
  - Hazmi, *Process Simulation and Sensitivity Analysis of Cumene Production from an Integrated Alkylation and Transalkylation Reaction*, 2022
- Paper basis from accessible abstract and journal page:
  - simulator: Aspen HYSYS v10
  - process scale: `10 ton/h` cumene
  - reported optimum: benzene/propylene molar ratio `7`, reactant temperature `170 C`, pressure `3 MPa`
  - reported outcomes: cumene selectivity `0.9446`, propylene conversion `99.99%`
- Local evidence:
  - local benchmark basis: Aspen Plus V14.0, `SRK`, commercial cumene demo flowsheet
  - baseline `CUMENE RES_MOLEFLOW = 99.000268`
  - at `\Data\Streams\BENZENE\Input\TOTFLOW\MIXED = 110`, `CUMENE RES_MOLEFLOW = 108.897101`
  - scenario runner confirms the variant remains converged with `run_status = 0`
- Comparison:
  - The paper studies reactor operating-condition sensitivity around B/P ratio, temperature, pressure, selectivity, and conversion.
  - The repo currently proves only that the local benchmark responds in the expected direction to a benzene-feed increase.
  - The local benchmark is therefore aligned to the paper's engineering theme, but it is not the same reactor model, simulator, or objective set.

### `aspen-optimization`

- Sources:
  - Luyben, *Design and Control of the Cumene Process*, 2010
  - Gera et al., *Economic Plantwide Control of the Cumene Process*, 2013
- Paper basis from accessible abstracts:
  - Luyben emphasizes reactor size versus temperature, selectivity versus recycle flow rate, and economics tied to raw material, energy, and capital cost.
  - Gera studies plantwide economic control over a throughput range, with `12` steady-state degrees of freedom and `8` active constraints at maximum throughput.
- Local evidence:
  - objective tested: maximize `CUMENE RES_MOLEFLOW` over benzene feed candidates `[100, 105, 110]`
  - feasible candidates:
    - `100 -> 99.000268`
    - `105 -> 103.946687`
    - `110 -> 108.897101`
  - best local candidate: benzene feed `110`
- Comparison:
  - The repo optimization skill preserves the economic-tradeoff framing from the papers, especially the need to distinguish local executable objectives from literature objectives.
  - The current automated test is intentionally narrower than either paper. It does not optimize hourly profit, active constraints, or plantwide control structure.
  - This is a basis-aligned optimization workflow and a smoke test for search behavior, not a paper-level economic optimum reproduction.

### `aspen-distillation`

- Sources:
  - AspenTech `2. Cumene Plant Demo Guide.pdf`
  - cumene literature cited in the repo
- Local evidence:
  - `C-1`, `C-2`, and `C-3` all exist and are `FRACT1`
  - baseline `CUMENE RES_MOLEFLOW = 99.000268`
  - baseline `HEAVYS RES_MOLEFLOW = 666.668472`
  - `FGTOFUEL RES_VFRAC = 1.0`
- Comparison:
  - The local benchmark clearly matches the expected three-column train: depropanizer, benzene recycle column, and cumene splitter.
  - The skill proves that agents can reason about the separation topology and read the correct product and recycle signals.
  - It does not reproduce a published column-design optimization, tray-by-tray hydraulic study, or dynamic column-control paper.

### `aspen-safety-dynamics`

- Sources:
  - Murillo et al., *Deviation propagation analysis along a cumene process by using dynamic simulations*, 2018
- Paper basis from accessible abstract:
  - modeled in Aspen Plus Dynamics 9.0
  - process comprises a reactor, three distillation columns, and a recycle stream
  - scenarios include feed flowrate variations, coolant flow reduction, and reboiler steam-cooling disturbances
  - focus is overpressure and flooding risk propagation plus safety-barrier implications
- Local evidence:
  - benchmark `run_status = 0`
  - recycle stream `C6RYCLE` is present
  - `C-1`, `C-2`, and `C-3` are present
  - `dynamic_equivalence_proven = false`
- Comparison:
  - The local benchmark reproduces the same high-level topology as the paper.
  - The repo deliberately stops short of claiming dynamic reproduction because the local executable anchor is a steady-state Aspen Plus case, not a tuned Aspen Dynamics model with the paper's disturbance scenarios and safety-barrier calculations.
  - This skill should therefore be read as topology/workflow validation only.

## References

- William L. Luyben, *Design and Control of the Cumene Process*. [ACS DOI](https://pubs.acs.org/doi/10.1021/ie9011535)
- Hilman Ali Hazmi, *Process Simulation and Sensitivity Analysis of Cumene Production from an Integrated Alkylation and Transalkylation Reaction*. [Journal page](https://jurnal.fti.umi.ac.id/index.php/JCPE/article/view/787)
- Carlos Murillo et al., *Deviation propagation analysis along a cumene process by using dynamic simulations*. [ScienceDirect page](https://www.sciencedirect.com/science/article/pii/S0098135418302059)
- Vivek Gera et al., *Economic Plantwide Control of the Cumene Process*. [ACS DOI](https://pubs.acs.org/doi/10.1021/ie301386h)
