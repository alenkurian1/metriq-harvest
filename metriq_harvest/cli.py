from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from metriq_harvest.validator import validate_file


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="metriq-harvest")
    p.add_argument("input", help="Path to benchmark JSON")
    p.add_argument("--baseline", default=None)
    p.add_argument("--ref-value", type=float, default=None)
    p.add_argument(
        "--direction",
        choices=["higher-is-better", "lower-is-better"],
        default="higher-is-better",
    )
    p.add_argument("--json", action="store_true", dest="as_json")
    args = p.parse_args(argv)

    base = (
        [float(x) for x in args.baseline.split(",") if x.strip()]
        if args.baseline
        else None
    )
    rep = validate_file(Path(args.input), base, args.ref_value, args.direction)

    if args.as_json:
        print(
            json.dumps(
                {
                    "file": rep.file_path,
                    "passed": rep.passed,
                    "z_score": rep.z_score,
                    "metriq_score": rep.metriq_score_preview,
                },
                indent=2,
            )
        )
        return 0 if rep.passed else 1

    st = "PASS" if rep.passed else "FAIL"
    print(f"[metriq-harvest] Preflight Status: {st} ({rep.file_path}) [format={rep.schema_flavor}]")
    if rep.metriq_score_preview is not None:
        print(f"  Metriq-Score Preview ({args.direction}): {rep.metriq_score_preview:.2f}")
    if rep.z_score is not None:
        print(f"  Baseline Z-Score: {rep.z_score:+.2f}")
    for i in rep.issues:
        print(f"  [{i.severity}] {i.code}: {i.message}")
    if not rep.issues:
        print("  All schema, provenance, and baseline checks passed cleanly.")
    return 0 if rep.passed else 1


if __name__ == "__main__":
    sys.exit(main())
