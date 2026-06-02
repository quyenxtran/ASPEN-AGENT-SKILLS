from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import win32com.client as win32


CASE_PATHS = {
    "energy": Path(
        r"C:\Program Files\AspenTech\Aspen Plus V14.0\GUI\Examples\Energy Analysis\2.1 Cumene Plant Base Case Model.bkp"
    ),
    "simple": Path(
        r"C:\Program Files\AspenTech\Aspen Plus V14.0\GUI\Examples\Bulk Chemicals\cumene.bkp"
    ),
}

STREAM_SELECTIONS = {
    "energy": ["PROPENE", "C6RYCLE", "CUMENE", "HEAVYS", "FGTOFUEL"],
    "simple": ["FEED", "REAC-OUT", "RECYCLE", "PRODUCT"],
}

KEY_FIELDS = ["RES_TEMP", "RES_PRES", "RES_MOLEFLOW", "RES_MASSFLOW", "RES_VFRAC", "PPOPSET"]


def node_value(aspen, path: str):
    node = aspen.Tree.FindNode(path)
    if node is None:
        return None
    try:
        return node.Value
    except Exception:
        return None


def set_node_value(aspen, path: str, raw_value: str):
    node = aspen.Tree.FindNode(path)
    if node is None:
        raise ValueError(f"missing node: {path}")
    try:
        value = float(raw_value)
        if value.is_integer():
            value = int(value)
    except ValueError:
        value = raw_value
    node.Value = value
    return value


def child_names(aspen, path: str) -> list[str]:
    node = aspen.Tree.FindNode(path)
    if node is None:
        return []
    try:
        return [child.Name for child in node.Elements]
    except Exception:
        return []


def block_types(aspen, path: str) -> dict[str, str | None]:
    node = aspen.Tree.FindNode(path)
    if node is None:
        return {}
    result = {}
    try:
        for child in node.Elements:
            try:
                result[child.Name] = child.Value
            except Exception:
                result[child.Name] = None
    except Exception:
        return {}
    return result


def stream_snapshot(aspen, stream_name: str) -> dict[str, object]:
    output_root = rf"\Data\Streams\{stream_name}\Output"
    snapshot = {"stream": stream_name}
    for field in KEY_FIELDS:
        snapshot[field] = node_value(aspen, rf"{output_root}\{field}")
    return snapshot


def wait_for_engine(aspen, timeout_seconds: float) -> None:
    deadline = time.time() + timeout_seconds
    while getattr(aspen.Engine, "IsRunning", False):
        if time.time() >= deadline:
            raise TimeoutError(f"Aspen run exceeded timeout of {timeout_seconds} seconds")
        time.sleep(0.25)


def collect(case_key: str, run_case: bool, overrides: list[str], timeout_seconds: float) -> dict[str, object]:
    case_path = CASE_PATHS[case_key]
    if not case_path.exists():
        raise FileNotFoundError(case_path)

    aspen = win32.Dispatch("Apwn.Document")
    aspen.InitFromArchive2(str(case_path))
    aspen.Visible = False
    aspen.SuppressDialogs = True

    try:
        applied_overrides = []
        for override in overrides:
            path, raw_value = override.split("=", 1)
            applied_overrides.append({"path": path, "value": set_node_value(aspen, path, raw_value)})

        if run_case:
            aspen.Engine.Run2()
            wait_for_engine(aspen, timeout_seconds)

        result = {
            "case_key": case_key,
            "case_path": str(case_path),
            "property_method": node_value(aspen, r"\Data\Properties\Specifications\Input\GOPSETNAME"),
            "global_liquid_density_method": node_value(
                aspen, r"\Data\Properties\Specifications\Input\GLIQDENSITY"
            ),
            "global_vapor_eos": node_value(aspen, r"\Data\Properties\Specifications\Input\GVAPOREOS"),
            "steam_basis": node_value(aspen, r"\Data\Properties\Specifications\Input\GFREE_WATER"),
            "run_status": node_value(aspen, r"\Data\Results Summary\Run-Status\Output\PER_ERROR"),
            "applied_overrides": applied_overrides,
            "stream_names": child_names(aspen, r"\Data\Streams"),
            "block_types": block_types(aspen, r"\Data\Blocks"),
            "selected_streams": [
                stream_snapshot(aspen, stream_name) for stream_name in STREAM_SELECTIONS[case_key]
            ],
        }
    finally:
        aspen.Close(False)

    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", choices=sorted(CASE_PATHS), default="energy")
    parser.add_argument("--run", action="store_true", help="Run the Aspen case before capturing values.")
    parser.add_argument("--output", help="Optional JSON output path.")
    parser.add_argument(
        "--timeout-seconds",
        type=float,
        default=180.0,
        help="Maximum time to wait for Aspen to finish a run.",
    )
    parser.add_argument(
        "--set",
        action="append",
        default=[],
        help=r"Override a node before running, for example \Data\Streams\PROPENE\Input\TEMP\MIXED=35",
    )
    args = parser.parse_args()

    result = collect(args.case, args.run, args.set, args.timeout_seconds)

    payload = json.dumps(result, indent=2)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(payload + "\n", encoding="utf-8")

    print(payload)


if __name__ == "__main__":
    main()
