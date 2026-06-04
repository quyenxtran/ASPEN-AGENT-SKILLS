# Skill Index

This repo currently defines seven Aspen process-engineering skills. Each one is tied to a specific cumene-oriented basis, not a generic simulator recipe.

| Skill | Primary purpose | Process basis | Main reference | Local executable anchor |
| --- | --- | --- | --- | --- |
| `aspen-simulation-basics` | Safe open-run-read-close workflow on a real case | Aspen Plus cumene benchmark, `SRK` | AspenTech `2. Cumene Plant Demo Guide.pdf` | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-autoresearch-cumene-v2` | Closed-loop experiment, review, and screening economics workflow with physical-sanity checks | Cumene benchmark with guarded throughput scaling, revamp heuristics, and invalid-run exclusion | Local benchmark plus repo screening economics assumptions | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-troubleshooting` | Diagnose convergence, property, recycle, and product issues | Cumene vapor-phase alkylation with recycle and columns | Luyben 2010 plus Aspen demo guide | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-sensitivity-analysis` | Run disciplined variable sweeps with explicit outputs | Cumene alkylation sensitivity on reactor conditions and benzene/propylene ratio | Hazmi 2022 | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-optimization` | Economic and operating tradeoff workflow | Cumene plantwide design and operation tradeoffs | Luyben 2010 | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-distillation` | Column-focused diagnosis and improvement | Depropanizer, benzene recycle, cumene splitter train | Aspen demo guide plus cumene literature | `2.1 Cumene Plant Base Case Model.bkp` |
| `aspen-safety-dynamics` | Disturbance, control, and risk-oriented evaluation | Reactor + three-column cumene process with recycle | Murillo et al. 2018 | `2.1 Cumene Plant Base Case Model.bkp` |

## Expectations

- Every skill keeps the benchmark on `SRK` unless the named source explicitly requires a different method.
- Every skill names the local Aspen example it is allowed to target.
- Every skill tells the agent what to refuse to assume.
- Every skill expects the agent to copy or save to a new case before making destructive model changes.
