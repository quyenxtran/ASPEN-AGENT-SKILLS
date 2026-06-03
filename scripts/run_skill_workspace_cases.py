from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from cumene_baseline import CASE_PATHS, collect

RUN_TIMEOUT_SECONDS = 180.0
DEFAULT_WORKSPACE_DIR = Path(r"C:\Users\qtran47\Aspen Simulation Local\Cumene")


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def copy_case_sources(workspace_dir: Path) -> dict[str, Path]:
    workspace_dir.mkdir(parents=True, exist_ok=True)
    copied_paths = {}
    for case_key, source_path in CASE_PATHS.items():
        target_path = workspace_dir / source_path.name
        shutil.copy2(source_path, target_path)
        copied_paths[case_key] = target_path
    return copied_paths


def run_case(
    case_key: str,
    source_case_path: Path,
    workspace_dir: Path,
    case_filename: str,
    json_filename: str,
    overrides: list[str],
) -> dict[str, object]:
    saved_case_path = workspace_dir / case_filename
    result = collect(
        case_key,
        True,
        overrides,
        RUN_TIMEOUT_SECONDS,
        case_path=source_case_path,
        save_case_path=saved_case_path,
    )
    write_json(workspace_dir / json_filename, result)
    return result


def stream_value(result: dict[str, object], stream_name: str, field: str):
    for stream in result["selected_streams"]:
        if stream["stream"] == stream_name:
            return stream[field]
    return None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--workspace-dir",
        default=str(DEFAULT_WORKSPACE_DIR),
        help="Directory where copied Aspen cases and skill run outputs will be written.",
    )
    args = parser.parse_args()

    workspace_dir = Path(args.workspace_dir)
    copied_paths = copy_case_sources(workspace_dir)

    energy_source = copied_paths["energy"]
    simple_source = copied_paths["simple"]

    simple_result = run_case(
        "simple",
        simple_source,
        workspace_dir,
        "simple_reference_run.bkp",
        "simple_reference_run.json",
        [],
    )
    basics_result = run_case(
        "energy",
        energy_source,
        workspace_dir,
        "skill_basics_energy.bkp",
        "skill_basics_energy.json",
        [],
    )
    troubleshooting_result = run_case(
        "energy",
        energy_source,
        workspace_dir,
        "skill_troubleshooting_propene_temp35.bkp",
        "skill_troubleshooting_propene_temp35.json",
        [r"\Data\Streams\PROPENE\Input\TEMP\MIXED=35"],
    )
    sensitivity_result = run_case(
        "energy",
        energy_source,
        workspace_dir,
        "skill_sensitivity_benzene110.bkp",
        "skill_sensitivity_benzene110.json",
        [r"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED=110"],
    )
    optimization_candidates = []
    for feed in [100, 105, 110]:
        candidate_result = run_case(
            "energy",
            energy_source,
            workspace_dir,
            f"skill_optimization_benzene{feed}.bkp",
            f"skill_optimization_benzene{feed}.json",
            [rf"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED={feed}"],
        )
        optimization_candidates.append(
            {
                "benzene_feed": feed,
                "case_path": candidate_result["saved_case_path"],
                "run_status": candidate_result["run_status"],
                "cumene_moleflow": stream_value(candidate_result, "CUMENE", "RES_MOLEFLOW"),
                "heavys_moleflow": stream_value(candidate_result, "HEAVYS", "RES_MOLEFLOW"),
            }
        )

    distillation_result = run_case(
        "energy",
        energy_source,
        workspace_dir,
        "skill_distillation_energy.bkp",
        "skill_distillation_energy.json",
        [],
    )
    safety_result = run_case(
        "energy",
        energy_source,
        workspace_dir,
        "skill_safety_dynamics_energy.bkp",
        "skill_safety_dynamics_energy.json",
        [],
    )

    feasible = [candidate for candidate in optimization_candidates if candidate["run_status"] == 0]
    best_candidate = max(feasible, key=lambda candidate: candidate["cumene_moleflow"])

    summary = {
        "workspace_dir": str(workspace_dir),
        "copied_source_cases": {key: str(path) for key, path in copied_paths.items()},
        "simple_reference_run": {
            "saved_case_path": simple_result["saved_case_path"],
            "run_status": simple_result["run_status"],
            "product_moleflow": stream_value(simple_result, "PRODUCT", "RES_MOLEFLOW"),
        },
        "skills": {
            "aspen-simulation-basics": {
                "saved_case_path": basics_result["saved_case_path"],
                "run_status": basics_result["run_status"],
                "property_method": basics_result["property_method"],
            },
            "aspen-troubleshooting": {
                "saved_case_path": troubleshooting_result["saved_case_path"],
                "run_status": troubleshooting_result["run_status"],
                "applied_overrides": troubleshooting_result["applied_overrides"],
            },
            "aspen-sensitivity-analysis": {
                "saved_case_path": sensitivity_result["saved_case_path"],
                "run_status": sensitivity_result["run_status"],
                "cumene_moleflow": stream_value(sensitivity_result, "CUMENE", "RES_MOLEFLOW"),
            },
            "aspen-optimization": {
                "candidates": optimization_candidates,
                "best_candidate": best_candidate,
            },
            "aspen-distillation": {
                "saved_case_path": distillation_result["saved_case_path"],
                "run_status": distillation_result["run_status"],
                "column_types": {
                    "C-1": distillation_result["block_types"].get("C-1"),
                    "C-2": distillation_result["block_types"].get("C-2"),
                    "C-3": distillation_result["block_types"].get("C-3"),
                },
            },
            "aspen-safety-dynamics": {
                "saved_case_path": safety_result["saved_case_path"],
                "run_status": safety_result["run_status"],
                "has_recycle_stream": "C6RYCLE" in safety_result["stream_names"],
                "dynamic_equivalence_proven": False,
            },
        },
    }

    write_json(workspace_dir / "skill_workspace_summary.json", summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
