
"""Authorize one exact Clean Anything2Skill generation.

Preview:
    python scripts/sgb/authorize_generation.py --case case102_capacity --run-id e06g001

Approve:
    python scripts/sgb/authorize_generation.py --case case102_capacity --run-id e06g001 --approve

This script never calls a model.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")


def fail(message):
    raise SystemExit("BLOCKED: " + message)


def inside(relative):
    path = Path(relative)
    if path.is_absolute():
        fail("Absolute paths are not allowed")
    result = (ROOT / path).resolve()
    if not result.is_relative_to(ROOT.resolve()):
        fail("Path escapes project")
    return result


def load(path):
    if not path.is_file():
        fail("Missing file: " + str(path))
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_gate(path, updated, original):
    if path.read_bytes() != original:
        fail("Gate changed during authorization")

    stamp = datetime.now(timezone.utc).strftime(
        "%Y%m%dT%H%M%S%fZ"
    )
    backup = path.with_name(path.name + ".bak." + stamp)
    shutil.copy2(path, backup)

    temp = path.with_name(path.name + ".tmp." + stamp)
    try:
        with temp.open("xb") as file:
            file.write(
                (json.dumps(updated, ensure_ascii=False, indent=2)
                 + "\n").encode("utf-8")
            )
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

    return backup


def authorize_continuation(args, case_id, run_id):
    if args.generation_config or args.proxy_mode:
        fail("B1 continuation must inherit the parent configuration and transport")
    if not args.approval_evidence:
        fail("B1 continuation requires current approval evidence")
    evidence_path = inside(args.approval_evidence)
    if not evidence_path.is_file():
        fail("Missing current user authorization evidence")
    import copy
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from degradation_lab.runner import ExperimentRunner, continuation_budget_record
    from degradation_lab.artifacts import run_refs
    identity, parent, bundle, config = ExperimentRunner(ROOT).resume_context(args.resume_from)
    if identity["case_id"] != case_id or identity["condition_id"] != "clean":
        fail("Continuation case/condition mismatch")
    limits = {"max_http_calls": args.max_http_calls,
              "max_observed_total_tokens": args.max_observed_total_tokens}
    if any(type(v) is not int or v < config[k] for k,v in limits.items()):
        fail("B1 continuation requires both nondecreasing cumulative limits")
    if not args.extend_cumulative_budget and any(v != config[k] for k,v in limits.items()):
        fail("B1 continuation requires both unchanged cumulative limits unless explicitly extended")
    if any(ref["run_id"] == run_id for ref in run_refs(ROOT)):
        fail("Generation ID already used")
    if (parent.parent / run_id).exists():
        fail("Generation ID already used")
    parent_case = bundle["case"]
    parent_gate = inside(parent_case["execution_gate"])
    grant = copy.deepcopy(load(parent_gate))
    evidence = {"path": args.approval_evidence, "sha256": sha256(evidence_path)}
    configuration = parent_case["generation_config"]
    extension = (continuation_budget_record(ROOT, parent, case_id, run_id, evidence, limits)
                 if args.extend_cumulative_budget else None)
    request = {"authorization_status": "AUTHORIZED", "run_id": run_id, "case_id": case_id,
               "condition_id": "clean", "configuration": configuration,
               "configuration_sha256": sha256(inside(configuration)),
               **limits, "repeat": 1, "resume_from": args.resume_from,
               "parent_manifest_sha256": sha256(parent / "artifact_manifest.json"),
               "approval_evidence": evidence}
    if "proxy_mode" in grant.get("requested_generation", {}):
        request["proxy_mode"] = grant["requested_generation"]["proxy_mode"]
    grant.update(status="PASS", requested_generation=request,
                 authorized_at=datetime.now(timezone.utc).isoformat(),
                 reason="Explicit B1 continuation; exact cumulative limits and original admission retained")
    for key in ("fresh_budget_authorization", "transport_authorization"):
        if key in grant:
            grant[key]["approval_evidence"] = evidence
    grant["continuation_authorization"] = {
        "authorization_status": "AUTHORIZED", "approval_evidence": evidence,
        "parent_authorization": {"path": parent_case["execution_gate"], "sha256": sha256(parent_gate)},
        "parent_configuration_sha256": sha256(parent / "config.json"),
        "parent_input_manifest_sha256": sha256(parent / "input_manifest.json"),
    }
    if extension is not None:
        grant["continuation_authorization"]["budget_extension"] = extension
    output = inside(args.authorization_output)
    print(json.dumps(grant, ensure_ascii=False, indent=2))
    if not args.approve:
        print("PREVIEW_ONLY: Add --approve to authorize")
        return
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(grant, ensure_ascii=False, indent=2) + "\n")
    print("AUTHORIZED_CONTINUATION:", run_id)
    print("AUTHORIZATION:", args.authorization_output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--generation-config")
    parser.add_argument("--authorization-output")
    parser.add_argument("--approval-evidence", help="Project-relative record of the current explicit user authorization")
    parser.add_argument("--proxy-mode", choices=("direct",), help="Explicit B1 transport change; requires approval evidence")
    parser.add_argument("--resume-from")
    parser.add_argument("--extend-cumulative-budget", action="store_true",
                        help="Exact proof-bound nondecreasing B1 continuation limits")
    parser.add_argument("--max-http-calls", type=int)
    parser.add_argument("--max-observed-total-tokens", type=int)
    args = parser.parse_args()

    case_id = args.case
    run_id = args.run_id
    if args.extend_cumulative_budget and not (args.resume_from and args.authorization_output):
        fail("Cumulative budget extension requires an explicit B1 continuation grant")

    if not IDENTIFIER.fullmatch(case_id):
        fail("Invalid case ID")
    if not IDENTIFIER.fullmatch(run_id):
        fail("Invalid run ID")

    case = load(
        ROOT / "cases" / "sgb" / case_id / "case.json"
    )

    if case.get("case_id") != case_id:
        fail("Case identity mismatch")

    conditions = load(
        ROOT / "cases" / "sgb" / case_id / "conditions.json"
    )
    if not any(
        c.get("condition_id") == "clean"
        and c.get("kind") == "clean"
        for c in conditions.get("conditions", [])
    ):
        fail("No admitted Clean condition")

    inputs = load(
        ROOT / "cases" / "sgb" / case_id
        / "inputs" / "clean.json"
    )

    if (inputs.get("case_id") != case_id
            or inputs.get("condition_id") != "clean"):
        fail("Input manifest mismatch")

    if not inputs.get("inputs"):
        fail("No source documents")

    for item in inputs["inputs"]:
        if sha256(inside(item["path"])) != item["sha256"]:
            fail("Source hash mismatch: " + item["path"])

    if args.resume_from and args.authorization_output:
        return authorize_continuation(args, case_id, run_id)
    if bool(args.generation_config) != bool(args.authorization_output):
        fail("B1 requires both --generation-config and --authorization-output")
    if args.proxy_mode and (not args.generation_config or not args.approval_evidence):
        fail("Explicit proxy mode requires a B1 configuration and current approval evidence")
    config_rel = args.generation_config or case["generation_config"]
    if args.generation_config:
        if args.resume_from:
            fail("B1 authorization here supports independent fresh generation only")
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        from degradation_lab.runner import ExperimentRunner
        fresh_limits = None
        if args.max_http_calls is not None or args.max_observed_total_tokens is not None:
            if args.max_http_calls is None or args.max_observed_total_tokens is None or not args.approval_evidence:
                fail("Fresh B1 budget requires both limits and explicit approval evidence")
            fresh_limits = {"max_http_calls": args.max_http_calls,
                            "max_observed_total_tokens": args.max_observed_total_tokens}
        ExperimentRunner(ROOT).resolve(case_id, "clean", generation_config=config_rel,
                                       budget_limits=fresh_limits, proxy_mode=args.proxy_mode)
    config_path = inside(config_rel)
    config = load(config_path)

    http = config.get("max_http_calls")
    tokens = config.get("max_observed_total_tokens")

    if type(http) is not int or http <= 0:
        fail("Invalid HTTP budget")
    if type(tokens) is not int or tokens <= 0:
        fail("Invalid Token budget")
    if not config.get("llm", {}).get("model"):
        fail("Missing generation model")
    if not config.get("credential_env"):
        fail("Missing credential configuration")

    parent = None
    if args.resume_from:
        if not IDENTIFIER.fullmatch(args.resume_from):
            fail("Invalid parent run ID")
        parent = ROOT / "runs/gen/sgb" / case_id / "clean" / args.resume_from
        invocation = load(parent / "invocation.json")
        if (invocation.get("run_id") != args.resume_from
                or invocation.get("case_id") != case_id
                or invocation.get("condition_id") != "clean"
                or invocation.get("execution_kind") != "official"
                or load(parent / "status.json").get("state") != "FAILED"
                or load(parent / "case.json") != case):
            fail("Matching failed official parent required")
        manifest = load(parent / "artifact_manifest.json")
        if not manifest or any(not (parent / n).resolve().is_relative_to(parent.resolve())
                               or sha256((parent / n).resolve()) != h
                               for n, h in manifest.items()):
            fail("Parent artifact hash mismatch")
        prior = load(parent / "config.json")
        limits = {"max_http_calls": args.max_http_calls,
                  "max_observed_total_tokens": args.max_observed_total_tokens}
        if any(type(v) is not int or v < prior[k] for k, v in limits.items()):
            fail("Explicit nondecreasing cumulative limits required")
        http, tokens = limits["max_http_calls"], limits["max_observed_total_tokens"]
    elif ((args.max_http_calls is not None or args.max_observed_total_tokens is not None)
            and not args.generation_config):
        fail("Budget overrides require --resume-from or an explicit fresh B1 authorization")

    gate_path = inside(case["execution_gate"])
    original = gate_path.read_bytes()
    gate = load(gate_path)

    if args.authorization_output:
        if gate.get("status") != "PASS" or gate.get("case_id", case_id) != case_id:
            fail("Original source admission must pass")
        task_id = gate.get("task_id")
        if not task_id:
            from degradation_lab.sgb import load_registry
            _, rows = load_registry(ROOT)
            matches = [row for row in rows if row.get("generation_case_id") == case_id]
            if (len(matches) != 1 or {s["sha256"] for s in matches[0]["sources"]} !=
                    {i["source_sha256"] for i in inputs["inputs"]}):
                fail("Original gate needs an unambiguous admitted task/source binding")
            task_id = matches[0]["original_task_id"]
        evidence = None
        if args.approval_evidence:
            evidence_path = inside(args.approval_evidence)
            if not evidence_path.is_file():
                fail("Missing current user authorization evidence")
            evidence = {"path": args.approval_evidence, "sha256": sha256(evidence_path)}
        if (ROOT / "runs/gen/sgb" / case_id / "clean" / run_id).exists():
            fail("Generation ID already used")
        from degradation_lab.artifacts import run_refs
        if any(ref["run_id"] == run_id for ref in run_refs(ROOT)):
            fail("Generation ID already used")
        grant = {
            "status": "PASS", "scope": "b1-clean-generation",
            "authorization_contract": "exact-generation-v1", "case_id": case_id,
            "task_id": task_id,
            "source_admission": {"path": case["execution_gate"], "sha256": sha256(gate_path)},
            "input_manifest_sha256": sha256(ROOT / "cases/sgb" / case_id / "inputs/clean.json"),
            "authorized_at": datetime.now(timezone.utc).isoformat(),
            "reason": "Explicit user-authorized B1-Clean run; original admission retained",
            "requested_generation": {
                "authorization_status": "AUTHORIZED", "run_id": run_id,
                "case_id": case_id, "condition_id": "clean", "configuration": config_rel,
                "configuration_sha256": sha256(config_path), "max_http_calls": http,
                "max_observed_total_tokens": tokens, "repeat": 1,
            },
        }
        if evidence is not None:
            grant["requested_generation"]["approval_evidence"] = evidence
        if args.proxy_mode:
            grant["requested_generation"]["proxy_mode"] = args.proxy_mode
            grant["transport_authorization"] = {
                "authorization_status": "AUTHORIZED", "proxy_mode": args.proxy_mode,
                "approval_evidence": evidence,
                "base_configuration": {"path": case["generation_config"],
                                       "sha256": sha256(inside(case["generation_config"]))},
                "configuration": {"path": config_rel, "sha256": sha256(config_path)},
                "source_admission": grant["source_admission"],
                "input_manifest_sha256": grant["input_manifest_sha256"],
            }
        if fresh_limits is not None:
            grant["fresh_budget_authorization"] = {
                "authorization_status": "AUTHORIZED", "limits": fresh_limits,
                "approval_evidence": evidence,
                "base_configuration": {"path": case["generation_config"],
                                       "sha256": sha256(inside(case["generation_config"]))},
            }
        output = inside(args.authorization_output)
        print(json.dumps(grant, ensure_ascii=False, indent=2))
        if not args.approve:
            print("PREVIEW_ONLY: Add --approve to authorize")
            return
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps(grant, ensure_ascii=False, indent=2) + "\n")
        print("AUTHORIZED_GENERATION:", run_id)
        print("AUTHORIZATION:", args.authorization_output)
        return

    if gate.get("authorization_contract") != "exact-generation-v1":
        fail("Unsupported authorization contract")
    if not isinstance(gate.get("requested_generation"), dict):
        fail("Missing generation authorization object")
    if not gate.get("task_id"):
        fail("Missing task identity")

    approval = {
        "authorization_status": "AUTHORIZED",
        "run_id": run_id,
        "case_id": case_id,
        "condition_id": "clean",
        "configuration": config_rel,
        "configuration_sha256": sha256(config_path),
        "max_http_calls": http,
        "max_observed_total_tokens": tokens,
    }

    if parent is not None:
        approval.update(resume_from=args.resume_from,
                        parent_manifest_sha256=sha256(parent / "artifact_manifest.json"))

    print(json.dumps({
        "case_id": case_id,
        "run_id": run_id,
        "model": config["llm"]["model"],
        "max_http_calls": http,
        "max_observed_total_tokens": tokens,
        "configuration_sha256": sha256(config_path),
        "note": "Token threshold is not a strict hard cap",
    }, ensure_ascii=False, indent=2))

    if (
        gate.get("status") == "PASS"
        and all(
            gate["requested_generation"].get(k) == v
            for k, v in approval.items()
        )
    ):
        print("ALREADY_AUTHORIZED")
        return

    if not args.approve:
        print("PREVIEW_ONLY: Add --approve to authorize")
        return

    # Never approve a generation identity already used.
    target = (
        ROOT / "runs" / "gen" / "sgb"
        / case_id / "clean" / run_id
    )

    if target.exists():
        fail("Generation run already exists")

    for pattern in (
        "gen/sgb/*/*/*/invocation.json",
        "case*/*/*/invocation.json",
    ):
        for path in (ROOT / "runs").glob(pattern):
            if load(path).get("run_id") == run_id:
                fail("Generation ID already used")

    index = ROOT / "results" / "run_index.jsonl"
    if index.is_file():
        for line in index.read_text(encoding="utf-8").splitlines():
            if line.strip() and json.loads(line).get("run_id") == run_id:
                fail("Run ID found in historical index")

    task_id = gate["task_id"]
    downstream = ROOT / "runs" / "eval" / "sgb" / task_id

    if downstream.exists() and any(
        downstream.glob("*/batch.started")
    ):
        fail("A downstream trial already started for this task")

    gate["status"] = "PASS"
    gate["reason"] = "User-authorized Clean generation " + run_id
    gate["requested_generation"] = approval

    backup = save_gate(gate_path, gate, original)

    print("AUTHORIZED_GENERATION:", run_id)
    print("BACKUP:", backup)
    if parent is not None:
        print(f"NEXT: python scripts/lab.py resume --run {args.resume_from} --run-id {run_id}"
              f" --max-http-calls {http} --max-observed-total-tokens {tokens}")
    else:
        print("NEXT: python scripts/lab.py run"
              f" --case {case_id} --condition clean --repeat 1 --run-id {run_id}")


if __name__ == "__main__":
    main()
