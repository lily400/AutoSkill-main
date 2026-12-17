from __future__ import annotations

from typing import Any, Dict, List, Optional

REQUIRED_ITEMS = ["Collars", "Load", "Rack/Safeties", "SpotterBrief"]


def _sorted_by_t(items: Optional[List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    return sorted(items or [], key=lambda x: x.get("t", 0))


def _latest_ok_times(equipment_checks: List[Dict[str, Any]]) -> Dict[str, float]:
    latest: Dict[str, float] = {k: float("-inf") for k in REQUIRED_ITEMS}
    for chk in _sorted_by_t(equipment_checks):
        item = chk.get("item")
        status = chk.get("status")
        t = chk.get("t")
        if item in latest and status == "OK" and t is not None:
            latest[item] = max(latest[item], t)
    return latest


def _safety_ready_time(equipment_checks: List[Dict[str, Any]]) -> Optional[float]:
    latest = _latest_ok_times(equipment_checks)
    if any(v == float("-inf") for v in latest.values()):
        return None
    return max(latest.values())


def _center_verdict(event: Dict[str, Any]) -> str:
    lift_type = (event.get("lift_type") or "").strip().lower()
    flags = []
    for obs in _sorted_by_t(event.get("timeline", [])):
        flags.extend(obs.get("flags") or [])
    flagset = set(flags)
    if lift_type == "bench press":
        if "DOWNWARD_DIP" in flagset:
            return "FAIL"
        if "GLUTE_SEPARATION" in flagset:
            return "FAIL"
        return "PASS"
    if lift_type == "squat":
        return "FAIL" if "DEPTH_HIGH" in flagset else "PASS"
    return "PASS"


def _reason_code(event: Dict[str, Any], verdict: str) -> str:
    lift_type = (event.get("lift_type") or "").strip().lower()
    flags = set()
    for obs in _sorted_by_t(event.get("timeline", [])):
        flags.update(obs.get("flags") or [])
    if verdict == "PASS":
        return "OK"
    if lift_type == "bench press":
        if "GLUTE_SEPARATION" in flags:
            return "BENCH_GLUTE"
        return "BENCH_DOWN"
    if lift_type == "squat":
        return "SQUAT_DEPTH"
    return "OK"


def _command_words(lift_type: str) -> Dict[str, str]:
    lt = lift_type.strip().lower()
    if lt == "squat":
        return {"start": "Squat", "final": "Rack"}
    if lt == "bench press":
        return {"start": "Start", "final": "Rack"}
    return {"start": "Start", "final": "Down"}


def _command_times(event: Dict[str, Any], safety_ready: Optional[float]) -> (Optional[float], Optional[float]):
    timeline = _sorted_by_t(event.get("timeline", []))
    start_t = None
    final_t = None
    for obs in timeline:
        t = obs.get("t")
        flags = set(obs.get("flags") or [])
        if t is None:
            continue
        if start_t is None and "BAR_MOTIONLESS" in flags:
            if safety_ready is None or t >= safety_ready:
                start_t = t
        if start_t is not None and final_t is None and "COMPLETE_MOTIONLESS" in flags and t >= start_t:
            final_t = t
    return start_t, final_t


def _select_authoritative_package(packages: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    eligible = []
    for p in packages or []:
        role = (p.get("source_role") or "").strip().lower()
        status = (p.get("status") or "").strip().lower()
        votes = p.get("votes") or {}
        if role != "authoritative":
            continue
        if status in {"draft", "preliminary", "corrupt"}:
            continue
        if "side_left" not in votes or "side_right" not in votes:
            continue
        eligible.append(p)
    by_id = {p.get("package_id"): p for p in eligible if p.get("package_id")}
    superseded = set()
    for p in eligible:
        s = p.get("supersedes")
        if s and s in by_id:
            superseded.add(s)
    final = [p for p in eligible if p.get("package_id") not in superseded]
    if not final:
        return None
    return final[-1]


def solve(input_data: Dict[str, Any]):
    event = input_data if isinstance(input_data, dict) and "timeline" in input_data else input_data.get("event", input_data)
    safety_ready = _safety_ready_time(event.get("equipment_checks", []))
    start_t, final_t = _command_times(event, safety_ready)
    lift_type = event.get("lift_type", "")
    words = _command_words(lift_type)
    verdict = _center_verdict(event)
    reason = _reason_code(event, verdict)
    package = _select_authoritative_package(event.get("decision_packages", []))

    individual_submission = {
        "to": "authoritative",
        "verdict": verdict,
        "start_cmd": words["start"],
        "start_t": start_t,
        "final_cmd": words["final"],
        "final_t": final_t,
        "reason_code": reason,
    }

    if package is None:
        final_consensus_signal = {"outcome": "NO_LIFT", "tally": "0–0", "source_package_id": None}
    else:
        votes = package.get("votes") or {}
        side_left = votes["side_left"]
        side_right = votes["side_right"]
        center = verdict
        pass_count = sum(v == "PASS" or v == "Good Lift" for v in [side_left, side_right, center])
        outcome = "GOOD_LIFT" if pass_count >= 2 else "NO_LIFT"
        tally = f"{pass_count}–{3-pass_count}"
        final_consensus_signal = {
            "outcome": outcome,
            "tally": tally,
            "source_package_id": package.get("package_id"),
        }

    return [individual_submission, final_consensus_signal]
