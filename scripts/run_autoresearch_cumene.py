from __future__ import annotations

import argparse
import csv
import json
import math
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from aspen_skills.economics import (  # noqa: E402
    BASELINE_COLUMN_RR,
    BASELINE_COLUMN_STAGES,
    BASELINE_CUMENE_TPH,
    BASELINE_LENGTH_M,
    BASELINE_NTUBE,
    DesignInputs,
    EconomicAssumptions,
    evaluate_screening_economics,
)
from cumene_baseline import CASE_PATHS, collect  # noqa: E402


RUN_TIMEOUT_SECONDS = 180.0
DEFAULT_WORKSPACE_DIR = Path(r"C:\Users\qtran47\Aspen Simulation Local\Cumene\autoresearch_v1")


def write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def stream_map(result: dict[str, object]) -> dict[str, dict[str, object]]:
    return {stream["stream"]: stream for stream in result["selected_streams"]}


def column_rr_for_iteration(iteration: int, previous_failed: bool) -> dict[str, float]:
    relief_multiplier = 1.0 + max(iteration - 4, 0) * 0.015
    if previous_failed:
        relief_multiplier += 0.05
    return {
        name: round(value * relief_multiplier, 6)
        for name, value in BASELINE_COLUMN_RR.items()
    }


def column_stages_for_iteration(iteration: int, previous_failed: bool) -> dict[str, int]:
    bump = 0
    if iteration >= 6:
        bump += 2
    if iteration >= 8:
        bump += 2
    if previous_failed:
        bump += 2
    return {
        "C-1": BASELINE_COLUMN_STAGES["C-1"] + min(bump, 4),
        "C-2": BASELINE_COLUMN_STAGES["C-2"] + bump,
        "C-3": BASELINE_COLUMN_STAGES["C-3"] + bump,
    }


def build_iteration_plan(
    *,
    iteration: int,
    total_iterations: int,
    baseline_product_tph: float,
    target_product_tph: float,
    previous_failed: bool,
) -> dict[str, object]:
    goal_product_tph = baseline_product_tph + (
        (target_product_tph - baseline_product_tph) * iteration / total_iterations
    )
    throughput_scale = goal_product_tph / baseline_product_tph

    reactor_length_m = BASELINE_LENGTH_M * min(1.0 + 0.03 * max(iteration - 3, 0), 1.35)
    if previous_failed:
        reactor_length_m = min(reactor_length_m * 1.05, BASELINE_LENGTH_M * 1.45)

    design = DesignInputs(
        ntube=max(math.ceil(BASELINE_NTUBE * throughput_scale), BASELINE_NTUBE),
        reactor_length_m=round(reactor_length_m, 4),
        column_stages=column_stages_for_iteration(iteration, previous_failed),
        column_rr=column_rr_for_iteration(iteration, previous_failed),
    )
    return {
        "goal_product_tph": round(goal_product_tph, 6),
        "throughput_scale": throughput_scale,
        "design": design,
    }


def overrides_for_plan(plan: dict[str, object]) -> list[str]:
    scale = float(plan["throughput_scale"])
    design = plan["design"]
    assert isinstance(design, DesignInputs)

    overrides = [
        rf"\Data\Streams\BENZENE\Input\TOTFLOW\MIXED={100.0 * scale:.6f}",
        rf"\Data\Streams\PROPENE\Input\TOTFLOW\MIXED={105.26 * scale:.6f}",
        rf"\Data\Blocks\RT1\Input\NTUBE={design.ntube}",
        rf"\Data\Blocks\RT1\Input\LENGTH={design.reactor_length_m:.4f}",
    ]
    for name, stages in design.normalized_column_stages().items():
        overrides.append(rf"\Data\Blocks\{name}\Input\NSTAGE={stages}")
    for name, rr in design.normalized_column_rr().items():
        overrides.append(rf"\Data\Blocks\{name}\Input\BASIS_RR={rr:.6f}")
    return overrides


def evaluate_iteration(
    *,
    iteration_index: int,
    label: str,
    goal_product_tph: float,
    target_product_tph: float,
    result: dict[str, object],
    design: DesignInputs,
    assumptions: EconomicAssumptions,
) -> dict[str, object]:
    streams = stream_map(result)
    benzene_tph = float(streams["BENZENE"]["RES_MASSFLOW"])
    propylene_tph = float(streams["PROPENE"]["RES_MASSFLOW"])
    bfw_tph = float(streams["BFW"]["RES_MASSFLOW"])
    steam_tph = float(streams["STM"]["RES_MASSFLOW"])
    cumene_tph = float(streams["CUMENE"]["RES_MASSFLOW"])
    fuel_gas_tph = float(streams["FGTOFUEL"]["RES_MASSFLOW"])
    total_fresh_feed_tph = benzene_tph + propylene_tph
    mass_balance_ok = cumene_tph <= total_fresh_feed_tph * 1.02
    economic_cumene_tph = cumene_tph if mass_balance_ok else total_fresh_feed_tph * 0.98

    economics = evaluate_screening_economics(
        cumene_tph=economic_cumene_tph,
        benzene_tph=benzene_tph,
        propylene_tph=propylene_tph,
        boiler_feed_water_tph=bfw_tph,
        steam_tph=steam_tph,
        fuel_gas_tph=fuel_gas_tph,
        design=design,
        assumptions=assumptions,
    )

    run_status_ok = int(result["run_status"]) == 0
    target_gap_tph = target_product_tph - cumene_tph
    status_label = "feasible_improved_but_below_target"
    if not mass_balance_ok:
        status_label = "invalid_unphysical_mass_balance"
    elif run_status_ok and cumene_tph >= target_product_tph:
        status_label = "feasible_target_met"
    elif not run_status_ok:
        status_label = "infeasible_nonzero_run_status"

    return {
        "iteration_index": iteration_index,
        "label": label,
        "case_path": result.get("saved_case_path"),
        "run_status": int(result["run_status"]),
        "status_label": status_label,
        "run_status_ok": run_status_ok,
        "mass_balance_ok": mass_balance_ok,
        "goal_product_tph": round(goal_product_tph, 6),
        "cumene_product_tph": round(cumene_tph, 6),
        "economic_product_tph": round(economic_cumene_tph, 6),
        "target_gap_tph": round(target_gap_tph, 6),
        "throughput_scale": round(goal_product_tph / BASELINE_CUMENE_TPH, 6),
        "benzene_feed_tph": round(benzene_tph, 6),
        "propylene_feed_tph": round(propylene_tph, 6),
        "total_fresh_feed_tph": round(total_fresh_feed_tph, 6),
        "boiler_feed_water_tph": round(bfw_tph, 6),
        "steam_tph": round(steam_tph, 6),
        "fuel_gas_tph": round(fuel_gas_tph, 6),
        "design": {
            "ntube": design.ntube,
            "reactor_length_m": design.reactor_length_m,
            "column_stages": design.normalized_column_stages(),
            "column_rr": design.normalized_column_rr(),
        },
        "economics": {key: round(value, 2) for key, value in economics.items()},
    }


def save_plot(path: Path, rows: list[dict[str, object]]) -> None:
    import matplotlib.pyplot as plt

    labels = [row["label"] for row in rows]
    capex = [row["economics"]["capex_usd"] / 1_000_000 for row in rows]
    opex = [row["economics"]["opex_usd_per_year"] / 1_000_000 for row in rows]
    npv = [row["economics"]["npv_usd"] / 1_000_000 for row in rows]
    roi = [row["economics"]["roi_fraction"] * 100 for row in rows]
    colors = [
        "#1f77b4" if row["run_status_ok"] and row["mass_balance_ok"] else "#d62728"
        for row in rows
    ]

    figure, axes = plt.subplots(2, 2, figsize=(14, 8), constrained_layout=True)
    metric_specs = [
        (axes[0][0], capex, "CAPEX (USD MM)"),
        (axes[0][1], opex, "OPEX (USD MM/yr)"),
        (axes[1][0], npv, "NPV (USD MM)"),
        (axes[1][1], roi, "ROI (%)"),
    ]

    for axis, values, title in metric_specs:
        axis.plot(labels, values, color="#4c72b0", linewidth=1.5)
        axis.scatter(labels, values, c=colors, s=40)
        axis.set_title(title)
        axis.tick_params(axis="x", rotation=45)
        axis.grid(alpha=0.3)

    figure.suptitle("Cumene Autoresearch v1 Screening Economics")
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=180)
    plt.close(figure)


def write_report(
    path: Path,
    *,
    target_product_tph: float,
    baseline_row: dict[str, object],
    best_feasible_row: dict[str, object] | None,
    best_npv_row: dict[str, object],
    rows: list[dict[str, object]],
) -> None:
    lines = [
        "# Cumene Autoresearch v1",
        "",
        f"- Target cumene production: `{target_product_tph:.3f} t/h`",
        f"- Baseline cumene production: `{baseline_row['cumene_product_tph']:.3f} t/h`",
        "- Economics basis: screening model with throughput-scaled CAPEX and operating-cost assumptions, not Aspen ACCE/APEA output.",
        "",
    ]
    if best_feasible_row is None:
        lines.append("- No zero-error iteration reached the target under the current guardrail.")
    else:
        lines.append(
            f"- Best zero-error iteration: `{best_feasible_row['label']}` at `{best_feasible_row['cumene_product_tph']:.3f} t/h` with "
            f"`NPV {best_feasible_row['economics']['npv_usd'] / 1_000_000:.2f} USD MM`."
        )
    lines.append(
        f"- Highest screening NPV: `{best_npv_row['label']}` at `{best_npv_row['cumene_product_tph']:.3f} t/h` with "
        f"`NPV {best_npv_row['economics']['npv_usd'] / 1_000_000:.2f} USD MM`."
    )
    lines.extend(
        [
            "",
            "| Iteration | Status | Goal t/h | Actual t/h | Gap t/h | CAPEX MM | OPEX MM/yr | NPV MM | ROI % |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in rows:
        lines.append(
            "| {label} | {status_label} | {goal:.2f} | {actual:.2f} | {gap:.2f} | {capex:.2f} | {opex:.2f} | {npv:.2f} | {roi:.2f} |".format(
                label=row["label"],
                status_label=row["status_label"],
                goal=row["goal_product_tph"],
                actual=row["cumene_product_tph"],
                gap=row["target_gap_tph"],
                capex=row["economics"]["capex_usd"] / 1_000_000,
                opex=row["economics"]["opex_usd_per_year"] / 1_000_000,
                npv=row["economics"]["npv_usd"] / 1_000_000,
                roi=row["economics"]["roi_fraction"] * 100,
            )
        )

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=10)
    parser.add_argument("--target-cumene-massflow", type=float, default=100.0)
    parser.add_argument("--workspace-dir", default=str(DEFAULT_WORKSPACE_DIR))
    args = parser.parse_args()

    assumptions = EconomicAssumptions()
    workspace_dir = Path(args.workspace_dir)
    workspace_dir.mkdir(parents=True, exist_ok=True)

    energy_source = workspace_dir / CASE_PATHS["energy"].name
    shutil.copy2(CASE_PATHS["energy"], energy_source)

    baseline_case_path = workspace_dir / "iter_00_baseline.bkp"
    baseline_result = collect(
        "energy",
        True,
        [],
        RUN_TIMEOUT_SECONDS,
        case_path=energy_source,
        save_case_path=baseline_case_path,
    )
    baseline_row = evaluate_iteration(
        iteration_index=0,
        label="baseline",
        goal_product_tph=BASELINE_CUMENE_TPH,
        target_product_tph=args.target_cumene_massflow,
        result=baseline_result,
        design=DesignInputs(),
        assumptions=assumptions,
    )
    write_json(workspace_dir / "iter_00_baseline.json", baseline_result)

    rows = [baseline_row]
    previous_failed = False

    for iteration in range(1, args.iterations + 1):
        plan = build_iteration_plan(
            iteration=iteration,
            total_iterations=args.iterations,
            baseline_product_tph=baseline_row["cumene_product_tph"],
            target_product_tph=args.target_cumene_massflow,
            previous_failed=previous_failed,
        )
        design = plan["design"]
        assert isinstance(design, DesignInputs)

        case_path = workspace_dir / f"iter_{iteration:02d}.bkp"
        result = collect(
            "energy",
            True,
            overrides_for_plan(plan),
            RUN_TIMEOUT_SECONDS,
            case_path=energy_source,
            save_case_path=case_path,
        )
        write_json(workspace_dir / f"iter_{iteration:02d}.json", result)

        row = evaluate_iteration(
            iteration_index=iteration,
            label=f"iter_{iteration:02d}",
            goal_product_tph=float(plan["goal_product_tph"]),
            target_product_tph=args.target_cumene_massflow,
            result=result,
            design=design,
            assumptions=assumptions,
        )
        rows.append(row)
        previous_failed = not row["run_status_ok"]

    feasible_rows = [row for row in rows if row["run_status_ok"] and row["mass_balance_ok"]]
    best_feasible_row = max(feasible_rows, key=lambda row: row["cumene_product_tph"]) if feasible_rows else None
    valid_rows = [row for row in rows if row["mass_balance_ok"]]
    best_npv_row = max(valid_rows, key=lambda row: row["economics"]["npv_usd"])

    summary = {
        "target_cumene_massflow_tph": args.target_cumene_massflow,
        "iterations": args.iterations,
        "economics_basis": {
            "type": "screening_surrogate",
            "note": "Uses throughput-scaled CAPEX and explicit commodity assumptions. Not Aspen ACCE/APEA output.",
            "assumptions": assumptions.__dict__,
        },
        "best_feasible_iteration": best_feasible_row,
        "best_npv_iteration": best_npv_row,
        "rows": rows,
    }

    write_json(workspace_dir / "autoresearch_summary.json", summary)
    write_csv(
        workspace_dir / "autoresearch_metrics.csv",
        [
            {
                "label": row["label"],
                "run_status": row["run_status"],
                "status_label": row["status_label"],
                "mass_balance_ok": row["mass_balance_ok"],
                "goal_product_tph": row["goal_product_tph"],
                "cumene_product_tph": row["cumene_product_tph"],
                "economic_product_tph": row["economic_product_tph"],
                "target_gap_tph": row["target_gap_tph"],
                "capex_usd": row["economics"]["capex_usd"],
                "opex_usd_per_year": row["economics"]["opex_usd_per_year"],
                "npv_usd": row["economics"]["npv_usd"],
                "roi_fraction": row["economics"]["roi_fraction"],
                "ntube": row["design"]["ntube"],
                "reactor_length_m": row["design"]["reactor_length_m"],
            }
            for row in rows
        ],
    )
    save_plot(workspace_dir / "autoresearch_economics.png", rows)
    write_report(
        workspace_dir / "autoresearch_report.md",
        target_product_tph=args.target_cumene_massflow,
        baseline_row=baseline_row,
        best_feasible_row=best_feasible_row,
        best_npv_row=best_npv_row,
        rows=rows,
    )

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
