from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from flask import Flask, jsonify, render_template, request


app = Flask(__name__)


# Default eligibility criteria. Adjust as needed.
MIN_CGPA: float = 6.5
MIN_ATTENDANCE_PERCENT: float = 75.0
MAX_ACTIVE_BACKLOGS: int = 0


@dataclass
class EligibilityResult:
    eligible: bool
    reasons: List[str]
    criteria: Dict[str, str]


def parse_float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_int(value: str, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def evaluate_eligibility(*, cgpa: float, attendance_percent: float, active_backlogs: int) -> EligibilityResult:
    reasons: List[str] = []

    if cgpa < MIN_CGPA:
        reasons.append(f"CGPA {cgpa:.2f} is below the minimum required {MIN_CGPA:.2f}.")

    if attendance_percent < MIN_ATTENDANCE_PERCENT:
        reasons.append(
            f"Attendance {attendance_percent:.1f}% is below the minimum required {MIN_ATTENDANCE_PERCENT:.1f}%."
        )

    if active_backlogs > MAX_ACTIVE_BACKLOGS:
        reasons.append(
            f"Active backlogs {active_backlogs} exceed the allowed maximum of {MAX_ACTIVE_BACKLOGS}."
        )

    eligible = len(reasons) == 0

    criteria = {
        "min_cgpa": f">= {MIN_CGPA}",
        "min_attendance_percent": f">= {MIN_ATTENDANCE_PERCENT}%",
        "max_active_backlogs": f"<= {MAX_ACTIVE_BACKLOGS}",
    }

    return EligibilityResult(eligible=eligible, reasons=reasons, criteria=criteria)


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/check")
def check_form():
    full_name = (request.form.get("full_name") or "").strip() or "Candidate"
    cgpa = parse_float(request.form.get("cgpa"), 0.0)
    attendance_percent = parse_float(request.form.get("attendance_percent"), 0.0)
    active_backlogs = parse_int(request.form.get("active_backlogs"), 0)

    result = evaluate_eligibility(
        cgpa=cgpa, attendance_percent=attendance_percent, active_backlogs=active_backlogs
    )

    return render_template(
        "index.html",
        full_name=full_name,
        cgpa=cgpa,
        attendance_percent=attendance_percent,
        active_backlogs=active_backlogs,
        result=result,
    )


@app.post("/api/check")
def check_api():
    payload = request.get_json(silent=True) or {}
    cgpa = parse_float(payload.get("cgpa"), 0.0)  # type: ignore[arg-type]
    attendance_percent = parse_float(payload.get("attendance_percent"), 0.0)  # type: ignore[arg-type]
    active_backlogs = parse_int(payload.get("active_backlogs"), 0)  # type: ignore[arg-type]

    evaluation = evaluate_eligibility(
        cgpa=cgpa, attendance_percent=attendance_percent, active_backlogs=active_backlogs
    )

    return jsonify(
        {
            "eligible": evaluation.eligible,
            "reasons": evaluation.reasons,
            "criteria": evaluation.criteria,
        }
    )


if __name__ == "__main__":
    # Useful for `python app.py` local runs
    app.run(host="0.0.0.0", port=5173, debug=True)

