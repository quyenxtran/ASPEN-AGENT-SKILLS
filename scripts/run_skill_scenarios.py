from __future__ import annotations

import json
from pathlib import Path

from cumene_baseline import collect

RUN_TIMEOUT_SECONDS = 180.0


def stream_value(result: dict[str, object], stream_name: str, field: str):
    for stream in result["selected_streams"]:
        if stream["stream"] == stream_name:
            return stream[field]
    return None


def scenario_basics() -> dict[str, object]:
    result = collect("energy", True, [], RUN_TIMEOUT_SECONDS)
    required_blocks = {"C-1", "C-2", "C-3", "RT1", "H-1", "WHB"}
    actual_blocks = set(result["block_types"])
    passed = (
        result["property_method"] == "SRK"
        and result["run_status"] == 0
        and required_blocks.issubset(actual_blocks)
    )
    return {
        "skill": "aspen-simulation-basics",
        "passed": passed,
        "checks": {
            "property_method": result["property_method"],
            "run_status": result["run_status"],
            "required_blocks_present": sorted(required_blocks.intersection(actual_blocks)),
        },
    }


def scenario_troubleshooting() -> dict[str, object]:
    result = collect("energy", True, [r"\Data\Streams\PROPENE\Input\TEMP\MIXED=35"], RUN_TIMEOUT_SECONDS)
    return {
        "skill": "aspen-troubleshooting",
        "passed": result["run_status"] != 0,
        "checks": {
            "applied_override": result["applied_overrides"],
            "run_status": result["run_status"],
            "expected_failure": True,
        },
    }


def scenario_sensitivity() -> dict[str, object]:
    baseline = collect("energy", True, [], RUN_TIMEOUT_SECONDS)
    variant = collect("energy", True, [r"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED=110"], RUN_TIMEOUT_SECONDS)
    baseline_cumene = stream_value(baseline, "CUMENE", "RES_MOLEFLOW")
    variant_cumene = stream_value(variant, "CUMENE", "RES_MOLEFLOW")
    return {
        "skill": "aspen-sensitivity-analysis",
        "passed": variant["run_status"] == 0 and variant_cumene > baseline_cumene,
        "checks": {
            "baseline_cumene_moleflow": baseline_cumene,
            "variant_cumene_moleflow": variant_cumene,
            "variant_run_status": variant["run_status"],
        },
    }


def scenario_optimization() -> dict[str, object]:
    candidates = []
    for feed in [100, 105, 110]:
        result = collect(
            "energy",
            True,
            [rf"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED={feed}"],
            RUN_TIMEOUT_SECONDS,
        )
        candidates.append(
            {
                "benzene_feed": feed,
                "run_status": result["run_status"],
                "cumene_moleflow": stream_value(result, "CUMENE", "RES_MOLEFLOW"),
                "heavys_moleflow": stream_value(result, "HEAVYS", "RES_MOLEFLOW"),
            }
        )

    feasible = [candidate for candidate in candidates if candidate["run_status"] == 0]
    best = max(feasible, key=lambda candidate: candidate["cumene_moleflow"])
    return {
        "skill": "aspen-optimization",
        "passed": len(feasible) == len(candidates) and best["benzene_feed"] == 110,
        "checks": {
            "objective": "maximize CUMENE RES_MOLEFLOW over benzene feed candidates [100, 105, 110]",
            "candidates": candidates,
            "best_feasible": best,
        },
    }


def scenario_distillation() -> dict[str, object]:
    result = collect("energy", True, [], RUN_TIMEOUT_SECONDS)
    c1 = result["block_types"].get("C-1")
    c2 = result["block_types"].get("C-2")
    c3 = result["block_types"].get("C-3")
    cumene_moleflow = stream_value(result, "CUMENE", "RES_MOLEFLOW")
    heavys_moleflow = stream_value(result, "HEAVYS", "RES_MOLEFLOW")
    fg_vfrac = stream_value(result, "FGTOFUEL", "RES_VFRAC")
    return {
        "skill": "aspen-distillation",
        "passed": (
            result["run_status"] == 0
            and c1 == "FRACT1"
            and c2 == "FRACT1"
            and c3 == "FRACT1"
            and cumene_moleflow is not None
            and heavys_moleflow is not None
            and fg_vfrac == 1.0
        ),
        "checks": {
            "column_types": {"C-1": c1, "C-2": c2, "C-3": c3},
            "cumene_product_moleflow": cumene_moleflow,
            "heavys_product_moleflow": heavys_moleflow,
            "fuel_stream_vfrac": fg_vfrac,
            "run_status": result["run_status"],
        },
    }


def scenario_safety_dynamics() -> dict[str, object]:
    result = collect("energy", True, [], RUN_TIMEOUT_SECONDS)
    has_recycle = "C6RYCLE" in result["stream_names"]
    has_three_columns = all(name in result["block_types"] for name in ["C-1", "C-2", "C-3"])
    return {
        "skill": "aspen-safety-dynamics",
        "passed": result["run_status"] == 0 and has_recycle and has_three_columns,
        "checks": {
            "model_mode": "steady-state benchmark only",
            "run_status": result["run_status"],
            "has_recycle_stream": has_recycle,
            "has_three_column_train": has_three_columns,
            "dynamic_equivalence_proven": False,
        },
    }


def main():
    scenario_results = [
        scenario_basics(),
        scenario_troubleshooting(),
        scenario_sensitivity(),
        scenario_optimization(),
        scenario_distillation(),
        scenario_safety_dynamics(),
    ]

    payload = {
        "summary": {
            "total": len(scenario_results),
            "passed": sum(1 for result in scenario_results if result["passed"]),
        },
        "results": scenario_results,
    }

    output_path = Path("benchmarks/skill_scenarios_summary.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
