"""R3 Tamper-Proof Manifest-Pinned Benchmark Scorer (Fair 3-Method Comparison).

Hard invariants:
  1. Verifies sha256(pinned_bundles.json) against separately frozen pinned_manifest.json BEFORE scoring.
     Any single-byte tamper (even a trailing newline!) raises ValueError and refuses to score.
  2. Output projection uses pre-declared schema_fields ONLY (NEVER inspects expected string to choose display fields!).
  3. All 3 methods ('flat', 'scoped_local', 'scoped_graph_joint') receive the EXACT SAME parsed SKILL.md
     artifact and public contract.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
import json
import pathlib
from typing import Any, Dict, List, Tuple

from ..resolvers import METHODS, execute_r3_query
from ..schema import PrecedenceEdge
from ..scoped_parser import parse_document_to_r3_ir
from ..skill_codec import parse_r3_skillbank, render_r3_markdown_block

BUNDLES_PATH = pathlib.Path(__file__).with_name("pinned_bundles.json")
MANIFEST_PATH = pathlib.Path(__file__).with_name("pinned_manifest.json")


def verify_pinned_manifest(bundles_path: pathlib.Path = BUNDLES_PATH, manifest_path: pathlib.Path = MANIFEST_PATH) -> Tuple[str, Dict[str, Any]]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_bytes = bundles_path.read_bytes()
    actual_sha = sha256(raw_bytes).hexdigest()
    expected_sha = manifest["bundles_sha256"]
    if actual_sha != expected_sha:
        raise ValueError(f"Manifest SHA-256 mismatch: expected {expected_sha}, got {actual_sha}")
    suite = json.loads(raw_bytes.decode("utf-8"))
    if suite.get("output_schema_fields") != manifest["output_schema_fields"]:
        raise ValueError("Output schema fields mismatch against pinned manifest.")
    return actual_sha, suite


def project_output_by_schema(qtype: str, res: Dict[str, Any]) -> Dict[str, str]:
    """Fixed pre-declared output projection (NEVER looks at expected answer!)."""
    status = str(res.get("status"))
    reason = str(res.get("reason", ""))
    if qtype == "threshold_check":
        primary = str(res.get("limit"))
    elif qtype == "package_selection":
        primary = str(res.get("source_package_id"))
    elif qtype == "joint_decision":
        if status == "RESOLVED":
            primary = f"{res.get('value_a')}|{res.get('value_b')}|{res.get('joint_version')}"
        else:
            primary = "None"
    else:
        primary = str(res.get("verdict"))
    return {"status": status, "reason": reason, "primary_value": primary}


def classify_outcome(expected: Dict[str, str], actual: Dict[str, str]) -> Tuple[bool, str]:
    exact = (
        actual["status"] == expected["status"]
        and actual["primary_value"] == expected["primary_value"]
        and (expected["status"] != "CONFLICT" or actual["reason"] == expected["reason"])
    )
    if exact:
        if expected["status"] == "RESOLVED":
            return True, "CORRECT_RESOLUTION"
        if expected["status"] == "CONFLICT":
            return True, "CORRECT_CONFLICT"
        return True, "CORRECT_ABSTAIN"

    # Error breakdown
    if expected["status"] in ("CONFLICT", "UNKNOWN") and actual["status"] == "RESOLVED":
        return False, "FALSE_ALLOW"
    if expected["status"] == "RESOLVED" and actual["status"] == "CONFLICT":
        return False, "FALSE_CONFLICT"
    if expected["status"] == "CONFLICT" and actual["status"] != "CONFLICT":
        return False, "MISSED_CONFLICT"
    if expected["status"] == "RESOLVED" and actual["status"] == "UNKNOWN":
        return False, "OVER_ABSTAIN"
    return False, "WRONG_DECISION"


def score_pinned_bundles(
    bundles_path: pathlib.Path = BUNDLES_PATH,
    manifest_path: pathlib.Path = MANIFEST_PATH,
) -> Dict[str, Any]:
    suite_sha, suite = verify_pinned_manifest(bundles_path, manifest_path)
    rows: List[Dict[str, Any]] = []
    by_method_counts: Dict[str, Counter] = {m: Counter() for m in METHODS}

    for case in suite["cases"]:
        # Step 1: Parse upstream document -> attach manual fixture edges if explicitly declared -> render SKILL.md -> parse back!
        ir = parse_document_to_r3_ir(case["source_text"], include_m1=True, include_m2=True)
        for me in case.get("manual_edges", []):
            ir.precedence_edges.append(PrecedenceEdge(**me))
        rendered_md = "# Anonymized Skill\n" + render_r3_markdown_block(ir)
        parsed_skill = parse_r3_skillbank({"anon_skill": rendered_md})
        skill_sha = sha256(rendered_md.encode("utf-8")).hexdigest()[:16]

        qtype = case["query"]["query_type"]
        exp = case["expected"]
        per_m = {}

        for m in METHODS:
            res = execute_r3_query(parsed_skill, case["contract_text"], case["query"], method=m)
            proj = project_output_by_schema(qtype, res)
            ok, bucket = classify_outcome(exp, proj)
            by_method_counts[m][bucket] += 1
            per_m[m] = (ok, bucket, proj)
            rows.append({
                "case_id": case["case_id"],
                "source_bundle_id": case["source_bundle_id"],
                "origin": case["origin"],
                "edge_mode": case["edge_mode"],
                "intervention_type": case["intervention_type"],
                "contract_mode": case["contract_mode"],
                "method": m,
                "rendered_skill_sha16": skill_sha,
                "expected_status": exp["status"],
                "expected_reason": exp["reason"],
                "expected_primary": exp["primary_value"],
                "actual_status": proj["status"],
                "actual_reason": proj["reason"],
                "actual_primary": proj["primary_value"],
                "passed": ok,
                "bucket": bucket,
            })

    # Compute exact Method 3 vs Method 2 delta breakdown (wins, regressions, ties!)
    delta_m3_vs_m2 = {"m3_wins": [], "m3_regressions": [], "ties_both_pass": [], "ties_both_fail": []}
    by_case = {}
    for r in rows:
        by_case.setdefault(r["case_id"], {})[r["method"]] = r
    for cid, mmap in by_case.items():
        p2, p3 = mmap["scoped_local"]["passed"], mmap["scoped_graph_joint"]["passed"]
        if p3 and not p2:
            delta_m3_vs_m2["m3_wins"].append(cid)
        elif p2 and not p3:
            delta_m3_vs_m2["m3_regressions"].append(cid)
        elif p2 and p3:
            delta_m3_vs_m2["ties_both_pass"].append(cid)
        else:
            delta_m3_vs_m2["ties_both_fail"].append(cid)

    summary = {
        m: {
            "passed": sum(1 for r in rows if r["method"] == m and r["passed"]),
            "total": len(suite["cases"]),
            "buckets": dict(by_method_counts[m]),
        }
        for m in METHODS
    }
    return {
        "bundles_sha256": suite_sha,
        "summary": summary,
        "delta_m3_vs_m2": delta_m3_vs_m2,
        "rows": rows,
    }
