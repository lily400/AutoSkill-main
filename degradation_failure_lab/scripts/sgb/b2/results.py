"""Read-only result collection and B2 budget projections."""
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
import sqlite3
from statistics import fmean
from xml.etree import ElementTree

from common import (BATCH, CHECKPOINT, MANIFEST, STRATA, csv_file, digest, frozen_batch,
                    md, put, read, require, stamp, within)
from asset_paths import generation_for_reporting
from upstream import CONTRACT, OBSERVED_TOKENS, REQUESTS, no_generated_skills, run_dir
from downstream import BATCH_SCOPE, SCOPE
from downstream_eval.scoring.cohort_stats import (
    TrialIdentity,
    TrialOutcome,
    classify_trial_status,
    extract_pair_id,
    pair_arms,
    summarize_by_arm,
)

def upstream_results(work, batch):
    rows = []
    for task in batch["tasks"]:
        for version in task["generation_runs"]:
            target = generation_for_reporting(work, task, version, run_dir(work, task, version))
            run_id = target.name
            status = read(target / "status.json")["state"]
            plan = read(target / "bank_build.v2.json")
            row = {"task_id": task["task_id"], "version": version, "run_id": run_id, "family_id": task["family_id"],
                   "profile_id": plan["profile"]["profile_id"], "source_ids": ",".join(i["source_id"] for i in plan["input_files"]),
                   "doc_count": len(plan["input_files"]), "doc_chars": sum(i["chars"] for i in plan["input_files"]),
                   "doc_tokens_proxy": sum(i["tokens_proxy"] for i in plan["input_files"]), "status": "NOT_RUN",
                   "input_manifest": str(target / "input_manifest.json"), "run_path": str(target),
                   "durable_reservations": len(list((target / "wire").glob("*.json")))}
            if status != "PREPARED":
                row["status"] = "NO_GENERATED_SKILLS" if status == "FAILED" and no_generated_skills(target) else status
                issue = work / "evidence/generation_issues" / (run_id + ".json")
                if issue.is_file():
                    row["status"] = read(issue)["status"]
            responses = [read(p) for p in (target / "wire-usage").glob("*.json")]
            row["durable_reservations"] = max(row["durable_reservations"], len(responses))
            usage = [r.get("usage", {}) for r in responses]
            row.update(requests=len(responses), unknown_requests=max(row["durable_reservations"] - len(responses), 0),
                       input_tokens=sum(u.get("prompt_tokens", 0) for u in usage),
                       output_tokens=sum(u.get("completion_tokens", 0) for u in usage),
                       cached_tokens=sum(u.get("prompt_cache_hit_tokens", u.get("prompt_tokens_details", {}).get("cached_tokens", 0))
                                         for u in usage),
                       returned_models=",".join(sorted({r["model"] for r in responses if r.get("model")})),
                       billed_usd="UNKNOWN" if row["durable_reservations"] else "")
            if (target / "execution.json").is_file():
                ex = read(target / "execution.json")
                started = read(target / "invocation.json").get("started_at")
                calls = read(target / "model_calls.json") if (target / "model_calls.json").is_file() else []
                fee = ex.get("billed_cost")
                if type(fee) in (int, float) and ex.get("billed_currency") == "USD":
                    row["billed_usd"] = fee
                row.update(logical_attempts=ex["http_attempts"],
                           truncated=sum("length" in c.get("finish_reasons", []) for c in calls),
                           errors_before_or_during_transport=sum(not c.get("success") for c in calls))
                if started and ex.get("ended_at"):
                    row["seconds"] = (datetime.fromisoformat(ex["ended_at"]) - datetime.fromisoformat(started)).total_seconds()
                intermediate = work / "evidence/stages" / run_id / "verification.json"
                if intermediate.is_file():
                    verified = read(intermediate)
                    seal = work / "banks" / run_id / "original_seal.json"
                    row.update(verified["counts"], stage_status=verified["status"], intermediate=str(intermediate),
                               bank=str(seal) if seal.is_file() else "", stage_errors=str(verified.get("errors", [])))
            rows.append(row)
    csv_file(work / "04_上游Anything2Skill批量生成结果.csv", (
        "task_id", "version", "run_id", "family_id", "profile_id", "source_ids", "status", "doc_count",
        "doc_chars", "doc_tokens_proxy", "durable_reservations", "documents", "windows", "supports", "drafts", "compiled_specs",
        "registered_skills", "logical_attempts", "requests", "unknown_requests", "input_tokens", "output_tokens",
        "cached_tokens", "returned_models", "seconds", "billed_usd", "truncated", "errors_before_or_during_transport",
        "stage_status", "stage_errors",
        "input_manifest", "run_path", "intermediate", "bank"), rows)
    return rows


def verdict(out, label):
    trace = out / "outcomes" / label / "skill_use_v1.json"
    if not trace.is_file():
        return None, {}
    item = read(trace)["junit_result"]
    if item == "UNSCORED":
        return None, {}
    require(item["status"] == "SCORED", "Unexpected formal score state")
    matches = list((out / "outcomes" / label / "oracle").rglob("junit.xml"))
    require(len(matches) == 1 and digest(matches[0]) == item["sha256"], f"Oracle JUnit changed: {label}")
    values = {}
    for case in ElementTree.parse(matches[0]).iter("testcase"):
        key = case.attrib.get("classname", "") + "::" + case.attrib["name"]
        require(key not in values and case.find("error") is None and case.find("skipped") is None,
                f"Duplicate or unscorable formal case: {key}")
        values[key] = "PASS" if case.find("failure") is None else "FAIL"
    require(len(values) == item["task_result"]["tests"] and list(values.values()).count("PASS") == item["task_result"]["passed"],
            f"JUnit and bound score disagree: {label}")
    return matches[0], values


def classify_pair(a, b):
    if a in ("PASS", "FAIL") and b in ("PASS", "FAIL"):
        return {"FAIL": {"PASS": "FAIL_TO_PASS", "FAIL": "FAIL_TO_FAIL"},
                "PASS": {"FAIL": "PASS_TO_FAIL", "PASS": "PASS_TO_PASS"}}[a][b]
    return "UNKNOWN_UNPAIRED"


def review_attribution(work, tid, pair, testcase, a_source, b_source):
    data = work / "attribution" / (tid + ".json")
    if not data.is_file():
        return "UNKNOWN", ""
    lookup = {(x["pair"], x["testcase"]): x for x in read(data)["cases"]}
    entry = lookup.get((pair, testcase))
    if not entry:
        return "UNKNOWN", ""
    require(entry["reviewer"].strip() and entry["reason"].strip(), "Attribution needs semantic evidence review")
    require(a_source and b_source and entry["oracle_a_sha256"] == digest(a_source) and
            entry["oracle_b_sha256"] == digest(b_source), "Attribution is not bound to unchanged scores")
    needed = {"source", "final_skill", "delivery", "code", "behavior"}
    pointers = entry["evidence"]
    names = {x["kind"] for x in pointers}
    require(entry["category"] == "UNKNOWN" or needed <= names, "A causal attribution requires the evidence chain")
    require(all(digest(within(work, v["path"])) == v["sha256"] for v in pointers), "Attribution evidence drift")
    return entry["category"], str(data)


def _resolve_trial_provenance(result: dict, output: Path, label: str, plan: dict) -> dict:
    """Resolve per-Trial provenance strictly from the Trial's own record/manifest/files.

    NEVER fills both arms from a shared task_map default so drift/missing provenance cannot be masked.
    """
    trial_plan = (plan.get("trials") or {}).get(label) if isinstance(plan.get("trials"), dict) else {}
    if not isinstance(trial_plan, dict):
        trial_plan = {}
    prov_file = output / "outcomes" / label / "provision_evidence.json"
    prov_doc = read(prov_file) if prov_file.is_file() else {}

    def _pick(key: str) -> str:
        if key in result and result[key] is not None:
            return str(result[key])
        if key in trial_plan and trial_plan[key] is not None:
            return str(trial_plan[key])
        if key in prov_doc and prov_doc[key] is not None:
            return str(prov_doc[key])
        return ""

    sb_id = _pick("source_bundle_id")
    src_sha = _pick("source_sha256")
    int_id = _pick("intervention_id")
    parent_src = _pick("parent_source_id")
    variant_id = _pick("variant_id")
    explicit_status = _pick("source_provenance_status")

    # Optional verified external frozen manifest for portable archive verification
    frozen_files_map: dict[str, str] = {}
    fm_path_raw = plan.get("frozen_manifest_path") or result.get("frozen_manifest_path")
    fm_sha_exp = str(plan.get("frozen_manifest_sha256") or result.get("frozen_manifest_sha256") or "")
    if fm_path_raw and fm_sha_exp:
        fm_path = Path(str(fm_path_raw))
        if fm_path.is_file() and digest(fm_path) == fm_sha_exp:
            fm_doc = read(fm_path)
            if isinstance(fm_doc.get("files"), dict):
                frozen_files_map = {str(k): str(v) for k, v in fm_doc["files"].items()}

    # Verify against actual source files (or verified frozen manifest!) — NEVER blindly trust self-reported hash of a missing file!
    input_files = result.get("input_files") or trial_plan.get("input_files") or []
    status = explicit_status
    if isinstance(input_files, list) and input_files:
        computed = []
        for entry in input_files:
            if not isinstance(entry, dict):
                continue
            epath = Path(entry["path"]) if entry.get("path") else None
            exp_sha = str(entry.get("sha256") or "")
            if epath and epath.is_file():
                act_sha = digest(epath)
                if exp_sha and act_sha != exp_sha:
                    status = "CONFLICT"
                computed.append((epath.name, act_sha))
            elif epath and frozen_files_map:
                # Portable archive verification via independently digest-verified frozen manifest
                fm_sha = frozen_files_map.get(str(epath)) or frozen_files_map.get(epath.name) or ""
                if fm_sha and (not exp_sha or fm_sha == exp_sha):
                    computed.append((epath.name, fm_sha))
                elif fm_sha and exp_sha and fm_sha != exp_sha:
                    status = "CONFLICT"
                else:
                    status = "MISSING_UNVERIFIED_FILE"
            else:
                status = "MISSING_UNVERIFIED_FILE"
        if computed and status not in ("CONFLICT", "MISSING_UNVERIFIED_FILE"):
            actual_combined = computed[0][1] if len(computed) == 1 else digest_text(",".join(f"{n}:{h}" for n, h in sorted(computed)))
            if src_sha and src_sha != actual_combined and len(computed) == 1:
                status = "CONFLICT"
            elif not src_sha:
                src_sha = actual_combined

    if not status:
        if sb_id and src_sha and int_id:
            status = "VERIFIED"
        else:
            status = "MISSING"

    return {
        "source_bundle_id": sb_id,
        "source_sha256": src_sha,
        "intervention_id": int_id,
        "parent_source_id": parent_src,
        "variant_id": variant_id,
        "source_provenance_status": status,
    }


def digest_text(text: str) -> str:
    from hashlib import sha256
    return sha256(text.encode("utf-8")).hexdigest()


def _strict_row_pair_mismatches(ra: dict, rb: dict) -> list[str]:
    """Check identical control-key & provenance constraints as cohort_stats.pair_arms."""
    errs = []
    for k in ("task_id", "experiment_id", "protocol_id", "model", "version", "oracle_version", "repeat_index"):
        va, vb = str(ra.get(k) or ""), str(rb.get(k) or "")
        if (va or vb) and va != vb:
            errs.append(f"{k}:{va!r}!={vb!r}")
    for side, r in (("A", ra), ("B", rb)):
        st = str(r.get("source_provenance_status") or "")
        if st and st != "VERIFIED":
            errs.append(f"provenance_{side}:{st}")
    for k in ("source_bundle_id", "source_sha256", "intervention_id"):
        va, vb = str(ra.get(k) or ""), str(rb.get(k) or "")
        if not va or not vb:
            errs.append(f"missing_{k}")
        elif va != vb:
            errs.append(f"{k}:{va!r}!={vb!r}")
    if (ra.get("variant_id") or rb.get("variant_id")) and ra.get("variant_id") != rb.get("variant_id"):
        errs.append(f"variant_id:{ra.get('variant_id')!r}!={rb.get('variant_id')!r}")
    return errs


def downstream_results(work, batch):
    rows, paired, attribution, pilot = [], [], [], []
    task_map = {t["task_id"]: t for t in batch["tasks"]}
    outputs = defaultdict(dict)
    for contract in (work / "downstream_runs").glob("*/*/skill_use_contract.json"):
        plan = read(contract)
        output = contract.parent
        status = output / "batch_results.json"
        results = {r["label"]: r for r in read(status)["results"]} if status.is_file() else {}
        outputs[plan["task_id"]][plan["kind"]] = (plan, output)
        scored = {}
        for label, treatment in plan["conditions"].items():
            result = results.get(label)
            row = {"task_id": plan["task_id"], "experiment_id": plan["experiment_id"], "kind": plan["kind"],
                   "version": plan["version"], "label": label, "treatment": treatment, "status": "NOT_RUN"}
            if result:
                require(result.get("model_api_results") is True, "Synthetic results cannot enter B2 formal statistics")
                xml, case_results = verdict(output, label)
                judged = result.get("oracle", {})
                prov = _resolve_trial_provenance(result, output, label, plan)
                row.update(status="SCORED" if xml else "UNSCORED", task_success=result["task_success"], infra_ok=result["infra_ok"],
                           requests=result.get("http_attempts"), **result.get("token_usage", {}),
                           cases=len(case_results) if xml else None,
                           passed=list(case_results.values()).count("PASS") if xml else None,
                           case_results={k: (v == "PASS") for k, v in case_results.items()} if xml else None,
                           **prov,
                           model=str(result.get("model") or plan.get("model") or ""),
                           protocol_id=str(result.get("protocol_id") or plan.get("protocol_id") or plan.get("kind") or ""),
                           oracle_version=str(result.get("oracle_version") or plan.get("oracle_version") or ""),
                           repeat_index=str(result.get("repeat_index") if result.get("repeat_index") is not None else (plan.get("repeat_index") or "")),
                           cohort_id=str(result.get("cohort_id") or plan.get("cohort_id") or ""),
                           contract_sha256=str(result.get("contract_sha256") or digest(contract)),
                           skillbank_hash=str(result.get("skillbank_hash") or ""),
                           skill_delivered=",".join(result.get("exposure", {}).get("model_body_exposed_ids", [])),
                           failure_kind=result["failure_kind"], seconds=result.get("elapsed_seconds"),
                           evidence=str(xml or output / "outcomes" / label / "result.json"))
                scored[label] = (xml, case_results, row)
            rows.append(row)
            if plan["kind"] in ("d0", "d1", "d2"):
                pilot.append({**row, "path": label})
        if plan["kind"] == "baseline":
            for label, (xml, cases, row) in scored.items():
                attribution.extend({"task_id": plan["task_id"], "pair": label, "testcase": test,
                                    "status": "ORIGINAL_ONLY_FAILURE", "A": "FAIL", "oracle_a": str(xml),
                                    "cause": "UNKNOWN", "evidence": row["evidence"]}
                                   for test, status in cases.items() if status == "FAIL")
        if plan["kind"] in ("ab", "cd", "multi_arm", "calibration"):
            by_pair_arm = defaultdict(dict)
            for lbl, trt in plan["conditions"].items():
                pid = extract_pair_id(lbl, plan["conditions"], plan["kind"])
                if lbl in scored:
                    by_pair_arm[pid][trt] = scored[lbl]
            # Build explicit comparison arm pairs (supports 2-arm A/B and 3-arm DirectDoc/OriginalSkill/R33EnhancedSkill!)
            distinct_arms = list(dict.fromkeys(plan["conditions"].values()))
            if isinstance(plan.get("arm_pairs"), list) and plan["arm_pairs"]:
                arm_pairs = [(p[0], p[1]) for p in plan["arm_pairs"]]
            elif len(distinct_arms) == 2:
                arm_pairs = [(distinct_arms[0], distinct_arms[1])]
            else:
                arm_pairs = [(distinct_arms[i], distinct_arms[j]) for i in range(len(distinct_arms)) for j in range(i + 1, len(distinct_arms))]
            for pair in sorted(by_pair_arm):
                for base_arm, trt_arm in arm_pairs:
                    a, ca, ra = by_pair_arm[pair].get(base_arm, (None, {}, {}))
                    b, cb, rb = by_pair_arm[pair].get(trt_arm, (None, {}, {}))
                    pair_errs = _strict_row_pair_mismatches(ra, rb) if (ra and rb) else ["missing_arm"]
                    if not pair_errs and set(ca) != set(cb):
                        pair_errs = ["testcase_set_mismatch"]
                    for case in sorted(set(ca) | set(cb)):
                        if pair_errs:
                            which = "REJECTED_UNPAIRED"
                            p_status = "REJECTED_CONTROL_MISMATCH"
                        else:
                            which = classify_pair(ca.get(case), cb.get(case))
                            p_status = "OBSERVED" if which != "UNKNOWN_UNPAIRED" else "UNSCORED"
                        point = {"task_id": plan["task_id"], "pair": pair, "baseline_arm": base_arm, "treatment_arm": trt_arm,
                                 "testcase": case, "A": ca.get(case), "B": cb.get(case),
                                 "transition": which, "oracle_a": str(a) if a else "", "oracle_b": str(b) if b else "",
                                 "evidence": ";".join(pair_errs), "status": p_status}
                        paired.append(point)
                        if not pair_errs and (ca.get(case) == "FAIL" or cb.get(case) == "FAIL"):
                            cause, evidence = review_attribution(work, plan["task_id"], pair, case, a, b)
                            attribution.append({**point, "cause": cause, "evidence": evidence})
    for tid, task in task_map.items():
        if not outputs[tid]:
            rows.append({"task_id": tid, "experiment_id": task["experiment_id"], "kind": "pending_qualification", "status": "NOT_RUN"})
        if not any(r["task_id"] == tid for r in paired):
            paired.append({"task_id": tid, "status": "NOT_RUN"})
        if not any(r["task_id"] == tid for r in attribution):
            attribution.append({"task_id": tid, "status": "NOT_RUN" if not outputs[tid] or not any(r["task_id"] == tid and r.get("status") != "NOT_RUN" for r in paired) else "NO_REVIEWED_FAILURE"})
        if "pilot" in task["review"]:
            for version in ("D0", "D1", "D2"):
                for name in ("DirectDoc", "Anything2Skill"):
                    if not any(r["task_id"] == tid and r["version"] == version and r["path"] == name for r in pilot):
                        pilot.append({"task_id": tid, "version": version, "path": name, "status": "NOT_RUN"})
    trial_columns = ("task_id", "version", "experiment_id", "kind", "label", "treatment", "status", "task_success", "infra_ok",
                     "cases", "passed", "skill_delivered", "requests", "input_tokens", "cached_tokens", "output_tokens",
                     "seconds", "failure_kind", "evidence")
    pair_cols = ("task_id", "pair", "baseline_arm", "treatment_arm", "testcase", "status", "A", "B", "transition", "oracle_a", "oracle_b")
    csv_file(work / "10_批量下游真实实验结果.csv", trial_columns, rows)
    csv_file(work / "11_逐测试用例配对结果.csv", pair_cols, paired)
    csv_file(work / "12_全部任务失败归因矩阵.csv", (*pair_cols, "cause", "evidence"), attribution)
    csv_file(work / "14_DirectDoc与Skill六组对照结果.csv", (*trial_columns, "path"), pilot)
    return rows, paired, attribution, pilot


def budget(work, upstream, batch):
    stages = {
        "CLEAN_GENERATION": (len(batch["tasks"]) * REQUESTS, []),
        "DEGRADED_GENERATION": (sum(len(t["generation_runs"]) - 1 for t in batch["tasks"]) * REQUESTS, []),
        "MAIN_DOWNSTREAM": (720, []),
        "DEGRADATION_DOWNSTREAM": (180, []),
    }
    for run in upstream:
        key = "CLEAN_GENERATION" if run["version"] == "D0" else "DEGRADED_GENERATION"
        stages[key][1].append(dict(run, reserved=run["durable_reservations"]))
    for path in (work / "downstream_runs").glob("*/*/budget.sqlite3"):
        kind = read(path.parent / "skill_use_contract.json")["kind"]
        key = "MAIN_DOWNSTREAM" if kind in ("ab", "baseline") else "DEGRADATION_DOWNSTREAM"
        with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
            used, received, src, cached, out = db.execute(
                "select count(*), count(http_status), sum(input_tokens), sum(cached_tokens), sum(output_tokens) from attempts"
            ).fetchone()
        stages[key][1].append({"reserved": used, "requests": received, "unknown_requests": used - received,
                              "input_tokens": src or 0, "cached_tokens": cached or 0, "output_tokens": out or 0,
                              "billed_usd": "UNKNOWN" if used else ""})
    accounting = []
    for stage, (limit, runs) in stages.items():
        fees = [r["billed_usd"] for r in runs if r["reserved"]]
        totals = {key: sum(r[key] for r in runs) for key in
                  ("reserved", "requests", "unknown_requests", "input_tokens", "cached_tokens", "output_tokens")}
        downstream = stage.endswith("DOWNSTREAM")
        prereg_budget = read(work / SCOPE)["budget"] if (work / SCOPE).is_file() else {}
        trial_token_cap = prereg_budget.get("max_input_tokens_total", 196608)
        accounting.append({"stage": stage, "hard_request_limit": limit, "transport_reservations": totals["reserved"],
                           "actual_requests": totals["requests"], "requests_without_response": totals["unknown_requests"],
                           "input_tokens_known": totals["input_tokens"], "cached_input_tokens_known": totals["cached_tokens"],
                           "output_tokens_known": totals["output_tokens"], "transport_retries": 0,
                           "token_limit_per_run": trial_token_cap if downstream else OBSERVED_TOKENS,
                           "token_limit_kind": "trial_input" if downstream else "observed_total_before_next_request",
                           "actual_billed_usd": "UNKNOWN" if "UNKNOWN" in fees else (sum(fees) if fees else "")})
    put(work / "evidence/b2_budget_ledger.json", {
        "batch_id": batch["batch_id"], "stages": accounting,
        "request_reservations": sum(row["transport_reservations"] for row in accounting),
        "requests_with_response": sum(row["actual_requests"] for row in accounting),
    })
    csv_file(work / "15_全部实验预算与实际费用统计.csv", tuple(accounting[0]), accounting)
    return accounting


def averages(rows, batch, *, baseline_arm="OriginalSkill", treatment_arm="ImprovedSkill", require_verified_provenance=None):
    """Dynamic PP + conservative ITT + source-clustered aggregation over arbitrary arms & pairs.

    NEVER backfills missing per-Trial provenance from shared batch['tasks'] defaults!
    """
    outcomes = []
    any_prov_field = False
    for idx, r in enumerate(rows):
        if not r.get("label") or not r.get("treatment"):
            continue
        if any(k in r for k in ("source_sha256", "intervention_id", "source_provenance_status")):
            any_prov_field = True
        started = r.get("status") != "NOT_RUN"
        scored = r.get("status") == "SCORED"
        status = classify_trial_status(
            started=started,
            scored=scored,
            task_success=r.get("task_success"),
            infra_ok=r.get("infra_ok"),
            failure_kind=r.get("failure_kind"),
        )
        # Use ONLY real JUnit/Oracle testcase IDs! NEVER fabricate synthetic case_0..case_N IDs!
        cases_dict = {}
        raw_cr = r.get("case_results")
        if scored and isinstance(raw_cr, dict) and raw_cr:
            for tc_id, tc_val in raw_cr.items():
                if isinstance(tc_val, bool):
                    cases_dict[str(tc_id)] = tc_val
                elif isinstance(tc_val, str) and tc_val.upper() in ("PASS", "FAIL"):
                    cases_dict[str(tc_id)] = (tc_val.upper() == "PASS")
                else:
                    raise ValueError(f"Invalid testcase outcome for {tc_id!r}: {tc_val!r}")
        agg_total = r.get("cases") if (scored and not cases_dict and isinstance(r.get("cases"), int)) else None
        agg_passed = r.get("passed") if (scored and not cases_dict and isinstance(r.get("passed"), int)) else None
        pair_id = extract_pair_id(r["label"], {r["label"]: r["treatment"]}, r.get("kind", ""))
        ident = TrialIdentity(
            experiment_id=str(r.get("experiment_id") or ""),
            task_id=str(r["task_id"]),
            protocol_id=str(r.get("protocol_id") or r.get("kind") or ""),
            skillbank_hash=str(r.get("skillbank_hash") or ""),
            trial_id=f"{r.get('experiment_id') or idx}:{r['label']}",
            pair_id=pair_id,
            arm=str(r["treatment"]),
            model=str(r.get("model") or ""),
            oracle_version=str(r.get("oracle_version") or r.get("version") or ""),
        )
        outcomes.append(TrialOutcome(
            identity=ident,
            status=status,
            cases=cases_dict,
            requests=int(r.get("requests") or 0),
            input_tokens=int(r.get("input_tokens") or 0),
            cached_tokens=int(r.get("cached_tokens") or 0),
            output_tokens=int(r.get("output_tokens") or 0),
            source_bundle_id=str(r.get("source_bundle_id") or ""),
            source_sha256=str(r.get("source_sha256") or ""),
            intervention_id=str(r.get("intervention_id") or ""),
            parent_source_id=str(r.get("parent_source_id") or ""),
            variant_id=str(r.get("variant_id") or ""),
            repeat_index=str(r.get("repeat_index") if r.get("repeat_index") is not None else ""),
            cohort_id=str(r.get("cohort_id") or ""),
            contract_sha256=str(r.get("contract_sha256") or ""),
            source_provenance_status=str(r.get("source_provenance_status") or ""),
            cases_total=agg_total,
            cases_passed=agg_passed,
            evidence_path=str(r.get("evidence") or ""),
        ))

    strict_flag = any_prov_field if require_verified_provenance is None else bool(require_verified_provenance)
    by_arm = summarize_by_arm(outcomes)
    paired = pair_arms(
        outcomes,
        baseline_arm=baseline_arm,
        treatment_arm=treatment_arm,
        require_verified_provenance=strict_flag,
    )
    return {
        "matched_task_count": paired["matched_task_count"],
        "matched_source_bundles": paired["matched_source_bundle_count"],
        "task_macro_case_delta": paired["task_macro_case_delta"],
        "source_macro_case_delta": paired["source_macro_case_delta"],
        "per_task": paired["per_task_case_delta"],
        "by_arm": by_arm,
        "paired_summary": paired,
        "strict_provenance_enforced": strict_flag,
    }


def pilot_deltas(rows):
    """Order-independent repeat-paired degradation deltas (rejects conflicting duplicates; equal-weights valid repeats)."""
    from statistics import fmean

    by_task_rep: dict[tuple[str, str], dict[tuple[str, str], list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        if r.get("status") != "SCORED":
            continue
        if not r.get("cases") or r["cases"] <= 0:
            continue
        tid = str(r["task_id"])
        rep_key = str(
            r.get("repeat_index")
            if r.get("repeat_index") not in (None, "")
            else (r.get("pair_id") or r.get("block_id") or r.get("experiment_id") or "default")
        )
        slot_key = (str(r["version"]), str(r["path"]))
        by_task_rep[(tid, rep_key)][slot_key].append(r)

    per_task_valid: dict[str, list[dict]] = defaultdict(list)
    per_task_issues: dict[str, list[dict]] = defaultdict(list)

    for (tid, rep_key), slots in sorted(by_task_rep.items()):
        # Reject conflicting duplicates in ANY slot deterministically regardless of input order
        dup_slots = [k for k, vals in sorted(slots.items()) if len(vals) > 1]
        if dup_slots:
            per_task_issues[tid].append({
                "repeat_key": rep_key,
                "reason": "duplicate_conflict_in_slot",
                "slots": [f"{v}:{p}" for v, p in dup_slots],
            })
            continue
        required_slots = [(v, p) for v in ("D0", "D1", "D2") for p in ("DirectDoc", "Anything2Skill")]
        missing_slots = [k for k in required_slots if k not in slots]
        if missing_slots:
            per_task_issues[tid].append({
                "repeat_key": rep_key,
                "reason": "incomplete_6_slot_repeat",
                "missing": [f"{v}:{p}" for v, p in missing_slots],
            })
            continue

        values = {k: slots[k][0] for k in required_slots}
        # Verify control variables match when explicitly present across the 6 slots of this repeat
        ctrl_mismatch = []
        for field in ("model", "protocol_id", "oracle_version", "parent_source_id", "cohort_id"):
            seen = {str(v.get(field) or "").strip() for v in values.values() if str(v.get(field) or "").strip()}
            if len(seen) > 1:
                ctrl_mismatch.append(f"{field}:{sorted(seen)}")
        if any(str(v.get("source_provenance_status") or "") not in ("", "VERIFIED") for v in values.values()):
            ctrl_mismatch.append("unverified_provenance")
        if ctrl_mismatch:
            per_task_issues[tid].append({
                "repeat_key": rep_key,
                "reason": "control_or_provenance_mismatch",
                "mismatches": ctrl_mismatch,
            })
            continue

        case_rates = {k: v["passed"] / v["cases"] for k, v in values.items()}
        task_rates = {k: int(bool(v["task_success"])) for k, v in values.items()}
        rep_row = {"repeat_key": rep_key}
        for version in ("D1", "D2"):
            for name, rates in (("case_pass", case_rates), ("task_success", task_rates)):
                per_path = {p: rates[version, p] - rates["D0", p] for p in ("DirectDoc", "Anything2Skill")}
                rep_row[f"{version}_{name}"] = {
                    **per_path,
                    "skill_additional_change": per_path["Anything2Skill"] - per_path["DirectDoc"],
                }
        per_task_valid[tid].append(rep_row)

    ready = {}
    for tid, rep_rows in sorted(per_task_valid.items()):
        agg = {}
        for version in ("D1", "D2"):
            for name in ("case_pass", "task_success"):
                metric_key = f"{version}_{name}"
                agg[metric_key] = {
                    "DirectDoc": fmean(rr[metric_key]["DirectDoc"] for rr in rep_rows),
                    "Anything2Skill": fmean(rr[metric_key]["Anything2Skill"] for rr in rep_rows),
                    "skill_additional_change": fmean(rr[metric_key]["skill_additional_change"] for rr in rep_rows),
                }
        agg["valid_repeat_count"] = len(rep_rows)
        agg["rejected_or_unmatched_repeats"] = per_task_issues.get(tid, [])
        ready[tid] = agg
    return ready


def reports(work):
    batch = frozen_batch(work)
    upstream = upstream_results(work, batch)
    results, paired, attribution, pilot = downstream_results(work, batch)
    accounting = budget(work, upstream, batch)
    outcomes = averages(results, batch)
    synthetic = sorted((work / "logs/native_smoke").glob("*/receipt.json"), key=lambda p: p.stat().st_mtime)
    audit = read(work / "evidence/semantic_audit.json")
    knowledge_csv = work / "05_全部知识单元与源文证据映射.csv"
    import csv
    with knowledge_csv.open(encoding="utf-8-sig", newline="") as file:
        units = list(csv.DictReader(file))
    sem = audit["judgments"]
    statuses = {}
    for t in batch["tasks"]:
        tid = t["task_id"]
        statuses[tid] = {
            "generation": {r["version"]: r["status"] for r in upstream if r["task_id"] == tid},
            "audit": audit["coverage"][tid],
            "repair": next(r for r in read(work / "09_联合修复知识清单与版本差异.json")["task_status"] if r["task_id"] == tid),
            "downstream": [r["status"] for r in results if r["task_id"] == tid],
        }
    source_files = {s["sha256"] for t in batch["tasks"] for s in t["sources"]}
    qualification = Counter(x["repair"]["qualification"] for x in statuses.values())
    stats = {"batch": batch["batch_id"], "tasks": len(statuses), "distinct_document_contents": len(source_files),
             "distinct_source_bundles": len({t["source_bundle_id"] for t in batch["tasks"]}),
             "distinct_families": len({t["family_id"] for t in batch["tasks"]}),
             "source_knowledge_atoms": len(units), "semantic_judgements": len(sem),
             "qualified_generation_frozen": sum(bool(r.get("bank")) for r in upstream),
             "scored_trials": sum(r["status"] == "SCORED" for r in results),
             "scored_case_occurrences": sum(r.get("cases") or 0 for r in results),
             "qualifications": dict(qualification), "pair_transitions": dict(Counter(r["transition"] for r in paired if r.get("transition"))),
             "reviewed_attribution_counts": dict(Counter(r["cause"] for r in attribution if "cause" in r)),
             "ab_macro": outcomes, "pilot_observed": pilot_deltas(pilot),
             "first_observed_defect": dict(Counter(r["first_defect_observed"] for r in sem if r["first_defect_observed"])),
             "first_confirmed_loss": dict(Counter(r["first_loss_confirmed"] for r in sem if r["first_loss_confirmed"])),
             "b2_requests": sum(r["actual_requests"] for r in accounting),
             "b2_transport_reservations": sum(r["transport_reservations"] for r in accounting)}
    put(work / "evidence/statistics.json", stats)
    checkpoint = {"batch_id": batch["batch_id"], "update_beijing": stamp(), "cohort_sha256": digest(work / MANIFEST),
                  "generation_contract_sha256": digest(work / CONTRACT), "downstream_preregistration_sha256": digest(work / SCOPE),
                  "summary": stats, "tasks": statuses, "authorization": {
                      "generation_proof_available": (work / "authorizations/generation.json").is_file(),
                      "downstream_proof_available": (work / BATCH_SCOPE).is_file()},
                  "native_smoke_receipt": str(synthetic[-1]) if synthetic else None}
    put(work / CHECKPOINT, checkpoint)
    c = batch["counts"]
    lines = ["# B2 二十任务综合研究报告", "",
             f"{checkpoint['update_beijing']}，北京时间。批次 {BATCH}。",
             "", "## 分析目标和冻结样本", "",
             "测量源文经 Anything2Skill 转换的语义和关系保留。真实对照用来估计联合修复以及结构退化对固定任务和评分器的影响。",
             f"冻结 {stats['tasks']} 项任务、{stats['distinct_source_bundles']} 个源文集合、"
             f"{stats['distinct_document_contents']} 份独立字节文档、{stats['distinct_families']} 个 Family。"
             f"保留 {c['holdout']} 个来源隔离的后续候选。入选任务不含 B1 十项及其完全相同源文。",
             "", "## 全库扫描和方法", "",
             f"本地固定版本包含 {c['tasks']} 项，{c['source_available']} 项源文齐备且哈希验证通过，"
             f"{c['different_source_contents']} 份不同源文字节、{c['source_bundles']} 个源文集合、"
             f"{c['source_collections']} 个数据类型与来源集合组合。",
             f"发现 {c['official_runner']} 份官方评分入口，{c['oracle_files']} 项有显式 eval.py 或 testcases.json。"
             f"已有下游运行验证证据 {c['historical_runtime_evidence']} 项，B2 候选中 {c['b2_historical_runtime_evidence']} 项。"
             f"现成 B1 Profile/SkillBank 绑定 {c['existing_profiles']} 项，Family 可路由 {c['family_routable']} 项。"
             f"按本地是否有登记专用适配器计，{c['needs_adapter']} 项仍需适配。库存里检出的历史运行只用于可行性与预算背景。",
             "抽样按已登记源文与公开任务说明，在五类各选一项可做匹配退化的任务，再以固定种子随机抽三项。"
             "冻结前保留了主要知识依赖、全部排除项及每类随机顺序。"
             "本批 15 项为 JSON 接口，5 项为库或对象接口。JSON 通用桥通过合成验收，五项代码库接口仍需独立观测适配与依赖核验。",
             "", "## 已取得的证据", "",
             f"- 已绑定 30 份原始和退化运行配置。{stats['qualified_generation_frozen']} 份真实生成并冻结。"
             f"已核对 {stats['source_knowledge_atoms']} 条源文知识，真实阶段审计 {stats['semantic_judgements']} 条。",
             f"- 修复资格状态 {dict(qualification)}。真实评分 Trial {stats['scored_trials']} 次，正式用例计数 {stats['scored_case_occurrences']}。"
             f"本批有响应证据的请求 {stats['b2_requests']} 次，出站预留 {stats['b2_transport_reservations']} 次。"
             "无结算费率的真实费用记为 UNKNOWN。",
             "- 退化操作保留原始内容，压力集中在 Markdown 层级、表格及段落。两组表格换行数一致，列数存在差异。"
             "原文展示在本地对比材料里，准确模型 Token 和行为结果随真实运行记录。",
             "", "## 研究问题当前结论", "",
             "| 问题 | 当前证据 |", "|---|---|",
             f"| 缺陷数、跨任务类型、首次发生位置 | 已完成源文底表。阶段语义判定 {len(sem)} 条。"
             f"已证实首次位置 {stats['first_confirmed_loss']}，首次观察位置 {stats['first_observed_defect']}。 |",
             "| 关系破坏 | 已登记配置传播、阈值、对象绑定、状态与流程依赖。逐阶段破坏率待语义审计。 |",
             f"| 各任务联合修复及配对效果 | 正式可计算配对的任务和来源集合分别为 {outcomes['matched_task_count']}、{outcomes['matched_source_bundles']}。"
             f"任务及来源等权结果 {outcomes['task_macro_case_delta']}、{outcomes['source_macro_case_delta']}。 |",
             f"| 由修复恢复、仍失败及其他原因 | 正式配对迁移 {stats['pair_transitions']}。可核实归因 {stats['reviewed_attribution_counts']}。 |",
             f"| 退化放大与 DirectDoc 比较 | 5 个先导样本各构建 D0/D1/D2，完成六条件真实计分的任务 {len(stats['pilot_observed'])}。 |",
             "| 最值得自动化的缺陷 | 当前有候选处理思路，排序取决于正式语义审计和独立任务效应。 |",
             "", "## 局限与后续", "",
             "合成评分能检验评分桥是否区分正负控制，逐任务隔离验证、覆盖率和答案泄漏仍须在真实 Skill 冻结后核验。"
             "源文中有公开例题、版本间差异和原语境中的历史片段。正式裁决需区分适用范围和源材料未明示的值。",
             "模型名沿用 B1；两批账本保存的别名无法确认服务商底层版本相同。真实上、下游验证须按本批冻结合同启动。",
             "联合修复效应只识别整组干预。对单规则归因需要在观察链支持时安排预登记的最小介入或撤回实验。"
             "正式生成沿用本批授权。下游合格队列依据各任务生成、审计和评分覆盖证据逐批运行。",
             "", "## 证据入口", "",
             f"- 冻结清单及 SHA256 [{MANIFEST}]({(work / MANIFEST).as_posix()})。",
             f"- 上游授权范围与配置 [{Path(CONTRACT).name}]({(work / CONTRACT).as_posix()})。",
             f"- 下游预登记 [{Path(SCOPE).name}]({(work / SCOPE).as_posix()})。",
             f"- 研究检查点 [{CHECKPOINT}]({(work / CHECKPOINT).as_posix()})。"]
    md(work / "16_B2二十任务综合研究报告.md", "\n".join(lines))
    status_text = f"""# B2 研究进度总览

冻结任务 {stats['tasks']} 项，五类各四项。独立字节文档 {stats['distinct_document_contents']} 份。未参与 B2 的来源候选 {c['holdout']} 项已留存。

已准备 {len(upstream)} 份官方生成配置、5 组三版本退化资料和 {stats['source_knowledge_atoms']} 条源文知识单元。真实冻结 Bank {stats['qualified_generation_frozen']}，正式 Trial {stats['scored_trials']}，出站预留 {stats['b2_transport_reservations']} 次。

Clean 与预登记退化生成沿用本批授权。获得 A 产物后做语义核对、冻结 B、验证 Oracle 覆盖与隔离，再进入下游。

- [综合报告]({(work / "16_B2二十任务综合研究报告.md").as_posix()})
- [预算与真实计量]({(work / "15_全部实验预算与实际费用统计.csv").as_posix()})
- [执行命令]({(work / "19_B2全部实验执行命令.md").as_posix()})
"""
    md(work / "00_B2研究进度总览.md", status_text)
    md(work / "17_B2后续自动化方法设计建议.md", """# B2 后续自动化方法设计建议

候选方法来自当前源文梳理与 B1 研究设计。优先级需用 B2 正式证据更新。

1. 为配置表、条件绑定及例外生成可追溯关系记录，以源文行列、实体值、适用范围绑定每一条关系。
2. 在提取、编译、注册之间逐阶段保存关系与出处。使用正式语义复核的错误集，衡量各阶段证据校验器的召回率，以及错误修复对下游的影响。
3. 对跨规则优先级和步骤依赖采用最小反事实或撤回设计。测试时固定供给范围和工具，并预先锁定范围内的候选规则。
4. 先用 D1 与 D2 区分目标区结构损坏和整体文本变动，再用 DirectDoc 估计转换路径的额外损失。方法开发与最终评估分开使用按来源留出的任务。
""")
    return checkpoint
