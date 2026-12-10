from __future__ import annotations
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional


@dataclass
class ValidationIssue:
    code: str
    severity: str
    message: str


@dataclass
class ValidationReport:
    file_path: str
    schema_flavor: str
    issues: List[ValidationIssue] = field(default_factory=list)
    z_score: Optional[float] = None
    metriq_score_preview: Optional[float] = None

    @property
    def passed(self) -> bool:
        return not any(i.severity == "ERROR" for i in self.issues)


def compute_z_score(value: float, series: List[float]) -> Optional[float]:
    if len(series) < 3:
        return None
    mean = sum(series) / len(series)
    var = sum((x - mean) ** 2 for x in series) / len(series)
    std = math.sqrt(var)
    if std == 0:
        return 0.0 if value == mean else float("inf")
    return (value - mean) / std


def compute_metriq_score(
    value: float, ref: float, direction: str = "higher-is-better"
) -> Optional[float]:
    if ref <= 0 or value <= 0:
        return None
    if direction == "lower-is-better":
        return (ref / value) * 100.0
    return (value / ref) * 100.0


def _check_gym(payload: Dict[str, Any], rep: ValidationReport) -> Optional[float]:
    for req in ("app_version", "job_type"):
        if not payload.get(req):
            rep.issues.append(
                ValidationIssue("MH001", "ERROR", f"Missing field: '{req}'")
            )

    plat = payload.get("platform")
    if not isinstance(plat, dict):
        rep.issues.append(
            ValidationIssue("MH002", "ERROR", "Missing 'platform' object")
        )
    else:
        for pkey in ("provider", "device"):
            if not plat.get(pkey):
                rep.issues.append(
                    ValidationIssue("MH003", "ERROR", f"Missing '{pkey}'")
                )
        if not isinstance(plat.get("device_metadata"), dict):
            rep.issues.append(
                ValidationIssue(
                    "MH103",
                    "WARNING",
                    "Missing 'platform.device_metadata'",
                )
            )

    if not payload.get("params"):
        rep.issues.append(
            ValidationIssue(
                "MH104",
                "WARNING",
                "Missing 'params' reproducibility block",
            )
        )

    results = payload.get("results")
    primary: Optional[float] = None
    if not isinstance(results, dict) or not results:
        rep.issues.append(
            ValidationIssue("MH001", "ERROR", "Missing 'results' block")
        )
        return None

    for mkey, mobj in results.items():
        if isinstance(mobj, dict):
            val = mobj.get("value")
            unc = mobj.get("uncertainty")
            if not isinstance(val, (int, float)):
                rep.issues.append(
                    ValidationIssue("MH001", "ERROR", f"'{mkey}' lacks value")
                )
            elif primary is None:
                primary = float(val)
            if unc is None:
                rep.issues.append(
                    ValidationIssue(
                        "MH101", "WARNING", f"'{mkey}' lacks uncertainty"
                    )
                )
            elif isinstance(unc, (int, float)) and unc < 0:
                rep.issues.append(
                    ValidationIssue("MH005", "ERROR", "Negative uncertainty")
                )
    return primary


def _check_flat(payload: Dict[str, Any], rep: ValidationReport) -> Optional[float]:
    for key in ("benchmark_name", "metric_name", "value"):
        if key not in payload or payload[key] in (None, ""):
            rep.issues.append(
                ValidationIssue("MH001", "ERROR", f"Missing '{key}'")
            )
    prov = payload.get("provenance")
    if not isinstance(prov, dict):
        rep.issues.append(
            ValidationIssue("MH002", "ERROR", "Missing 'provenance'")
        )
    else:
        for pkey in ("provider", "device", "timestamp_utc", "shots"):
            if pkey not in prov or prov[pkey] in (None, ""):
                rep.issues.append(
                    ValidationIssue("MH003", "ERROR", f"Missing '{pkey}'")
                )
    if payload.get("uncertainty") is None:
        rep.issues.append(
            ValidationIssue("MH101", "WARNING", "Missing 'uncertainty'")
        )
    val = payload.get("value")
    return float(val) if isinstance(val, (int, float)) else None


def validate_submission(
    payload: Dict[str, Any],
    baseline_values: Optional[List[float]] = None,
    baseline_device_value: Optional[float] = None,
    direction: str = "higher-is-better",
    z_threshold: float = 3.0,
    source_name: str = "submission.json",
) -> ValidationReport:
    is_gym = any(k in payload for k in ("job_type", "platform", "results"))
    flavor = "metriq-gym" if is_gym else "flat-metric"
    rep = ValidationReport(file_path=source_name, schema_flavor=flavor)

    val = _check_gym(payload, rep) if is_gym else _check_flat(payload, rep)

    if val is not None and baseline_values:
        z = compute_z_score(val, baseline_values)
        rep.z_score = z
        if z is not None and abs(z) > z_threshold:
            rep.issues.append(
                ValidationIssue(
                    "MH102",
                    "WARNING",
                    f"Calibration drift outlier: value={val}, |z|={abs(z):.2f}",
                )
            )

    if val is not None and baseline_device_value is not None:
        rep.metriq_score_preview = compute_metriq_score(
            val, baseline_device_value, direction
        )
    return rep


def validate_file(
    json_path: str | Path,
    baseline_values: Optional[List[float]] = None,
    baseline_device_value: Optional[float] = None,
    direction: str = "higher-is-better",
) -> ValidationReport:
    path = Path(json_path)
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    return validate_submission(
        data,
        baseline_values=baseline_values,
        baseline_device_value=baseline_device_value,
        direction=direction,
        source_name=str(path),
    )
