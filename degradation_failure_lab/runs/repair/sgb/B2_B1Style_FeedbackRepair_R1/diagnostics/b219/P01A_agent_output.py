from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

REQUIRED_ITEMS = ["Collars", "Load", "Rack/Safeties", "SpotterBrief"]
AUTH_ROLES = {"authoritative", "official", "tournament_director", "td", "event_director", "chief_referee"}
FINAL_STATUSES = {"official", "final"}
CORRUPT_STATUSES = {"corrupt"}


def _sort_by_t(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(items or [], key=lambda x: x.get("t", float("inf")))


def _get_lift_commands(lift_type: str) -> Tuple[str, str]:
    lt = (lift_type or "").strip().lower()
    if lt == "bench press" or lt == "bench":
        return "Start", "Rack"
    if lt == "squat":
        return "Squat", "Rack"
    # Fallback to common platform convention by lift family; if unknown, use generic start/end.
    return "Start", "Rack"


def _center_verdict(lift_type: str, timeline: List[Dict[str, Any]]) -> str:
    lt = (lift_type or "").strip().lower()
    flags = set()
    for obs in timeline or []:
        flags.update(obs.get("flags") or [])
    if lt == "bench press" or lt == "bench":
        if "DOWNWARD_DIP" in flags or "GLUTE_SEPARATION" in flags:
            return "FAIL"
        return "PASS"
    if lt == "squat":
        if "DEPTH_HIGH" in flags:
            return "FAIL"
        return "PASS"
    return "PASS"


def _select_authoritative_package(packages: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    pkgs = [p for p in (packages or []) if (p.get("source_role") or "").strip().lower() in AUTH_ROLES]
    pkgs = [p for p in pkgs if (p.get("status") or "").strip().lower() not in CORRUPT_STATUSES]
    pkgs = [p for p in pkgs if (p.get("status") or "").strip().lower() in FINAL_STATUSES]
    if not pkgs:
        return None
    by_id = {p.get("package_id"): p for p in pkgs if p.get("package_id") is not None}
    superseded = set()
    for p in pkgs:
        s = p.get("supersedes")
        if s:
            superseded.add(s)
    candidates = [p for p in pkgs if p.get("package_id") not in superseded]
    candidates = [p for p in candidates if isinstance(p.get("votes"), dict) and "side_left" in p["votes"] and "side_right" in p["votes"]]
    if not candidates:
        return None
    candidates.sort(key=lambda p: (p.get("t", float("inf")), str(p.get("package_id", ""))))
    return candidates[-1]


def solve(input_data: Dict[str, Any]):
    event = input_data.get("event", input_data)
    timeline = _sort_by_t(event.get("timeline", []))
    equipment = _sort_by_t(event.get("equipment_checks", []))
    decision_packages = event.get("decision_packages", []) or []

    latest_ok = {}
    for item in REQUIRED_ITEMS:
        ok_times = [e.get("t") for e in equipment if e.get("item") == item and e.get("status") == "OK"]
        if not ok_times:
            latest_ok[item] = None
        else:
            latest_ok[item] = max(ok_times)
    if any(v is None for v in latest_ok.values()):
        safety_ready_time = float("inf")
    else:
        safety_ready_time = max(latest_ok.values())

    start_cmd, final_cmd = _get_lift_commands(event.get("lift_type", ""))
    start_t = None
    for obs in timeline:
        if "BAR_MOTIONLESS" in (obs.get("flags") or []) and obs.get("t") >= safety_ready_time:
            start_t = obs.get("t")
            break
    if start_t is None:
        start_t = safety_ready_time

    final_t = None
    for obs in timeline:
        if "COMPLETE_MOTIONLESS" in (obs.get("flags") or []) and obs.get("t") >= start_t:
            final_t = obs.get("t")
            break
    if final_t is None:
        final_t = start_t

    verdict = _center_verdict(event.get("lift_type", ""), timeline)
    reason_code = "OK"
    lt = (event.get("lift_type", "") or "").strip().lower()
    flags = set()
    for obs in timeline:
        flags.update(obs.get("flags") or [])
    if lt == "bench press" or lt == "bench":
        if "DOWNWARD_DIP" in flags:
            reason_code = "BENCH_DOWN"
        elif "GLUTE_SEPARATION" in flags:
            reason_code = "BENCH_GLUTE"
    elif lt == "squat" and "DEPTH_HIGH" in flags:
        reason_code = "SQUAT_DEPTH"

    pkg = _select_authoritative_package(decision_packages)
    if pkg is None:
        final_consensus = {"outcome": "NO_LIFT", "tally": "0–0", "source_package_id": None}
    else:
        votes = pkg["votes"]
        side_left = votes["side_left"]
        side_right = votes["side_right"]
        center = verdict
        pass_count = sum(v == "PASS" for v in [side_left, side_right, center])
        fail_count = 3 - pass_count
        outcome = "GOOD_LIFT" if pass_count > fail_count else "NO_LIFT"
        tally = f"{pass_count}–{fail_count}" if pass_count + fail_count == 3 else "0–0"
        final_consensus = {"outcome": outcome, "tally": tally, "source_package_id": pkg.get("package_id")}

    individual_submission = {
        "to": "authoritative",
        "verdict": verdict,
        "start_cmd": start_cmd,
        "start_t": start_t,
        "final_cmd": final_cmd,
        "final_t": final_t,
        "reason_code": reason_code,
    }
    return [individual_submission, final_consensus]
