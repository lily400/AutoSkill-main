"""Build 01_逐任务逐Trial失败归因表.csv and 02_逐用例知识到程序行为证据链.csv from verified disk artifacts."""
import csv
import json
import pathlib

R1_ROOT = pathlib.Path(r"D:\AS\AutoSkill-main\degradation_failure_lab\runs\repair\sgb\B2_B1Style_FeedbackRepair_R1")
OUT_DOC = pathlib.Path(r"D:\ASdoc\B2_B1Style_FeedbackRepair_R1")


def classify_trial(cid: str, t: dict) -> tuple[str, str, str, str]:
    """Return (primary_stage, secondary_stages, root_cause_summary, code_behavior_summary)."""
    lbl = t["label"]
    if cid == "b201":
        if t["passed"] == 11:
            return (
                "S0",
                "S7;S2",
                "11/12 passed; c7 fails because config.md omits Pydantic v2 revalidate_instances='always' for already-instantiated stdlib UserDataclass.",
                "Properly propagates str_to_lower on dict inputs & NestedModel boundary; UserDataclass(name='JOHN') instance not revalidated.",
            )
        return (
            "S6",
            "S0;S7",
            "P03B fails c7 (missing source revalidate_instances) AND c10 due to wrong assert inside demonstrate_config_boundaries() raising RuntimeError.",
            "P03B asserts stdlib_dataclass.user.name == stdlib_dataclass_obj.user.name == 'john', triggering self-assertion failure.",
        )
    if cid == "b205":
        return (
            "S1",
            "S2;S4;S6;S7",
            "0/9 passed. Original & B skills both omit literal 'The Archivist', 'PostEvent_Agent_10', 'Noah'; B/A code denies legitimate read access or invents persona banner & off-by-1 seq.",
            "Emits 'Archivist Commit Decider' or blocks PostEvent_Agent_10/Noah read access (access_denials=1) and over-counts integrity failures / next_seq_start.",
        )
    if cid == "b207":
        if lbl == "P03A":
            return (
                "S6",
                "S1;S7;S12",
                "P03A skipped strict snake_case role check and passed c2/c3/c8 (3/8); failed c1 ([5,2] vs [2,5]) & c4-c7 (42-day policy & classification_map).",
                "Role check role.strip()!='' allowed main logic on 3 cases, but wall order inverted and artifact/age-conflict rules failed.",
            )
        return (
            "S6",
            "S5;S2;S1",
            "0/8 passed. Agent hardcoded role=='setting_manager' against 'Setting Manager' & missed initiation_log['initiator_role'], halting all 8 cases at GATING_FAILED despite Skill 63a8a675 saying 'Setting Manager'.",
            "Immediate early return 'PLAN_INCONSISTENCY_ALERT: GATING_FAILED' on c1..c8.",
        )
    if cid == "b208":
        if lbl == "P03A":
            return (
                "S1",
                "S2;S6;S7",
                "0/8 passed. Failed c2 (misflagged cleared W02 missing source_link) + c1/c4-c7 (raw status not mapped to 'pending') + c3 (withdrawn->cleared) + c8 (ignored acquired notice).",
                "Emits spurious request for W02 cleared, keeps unknown/performance_only/expired verbatim instead of pending.",
            )
        return (
            "S1",
            "S2;S5;S6;S7",
            "1/8 passed (c2 cleared OK). Fails c1/c4-c7 (omits context.md:919 closed enum pending|initiated|blocked mapping), c3 (withdrawn->blocked request omitted), c8 (acquired notice failed to suppress request).",
            "Correctly skips cleared W02, but copies unknown/performance_only/expired verbatim as current_status and emits request even after acquired notice.",
        )
    if cid == "b213":
        return (
            "S1",
            "S2;S6;S7;S0",
            "2/9 passed (c1, c9). Fails c2/c3/c8 because 0/15 A & B skills retain 'flat_long_edge_x' (Agent emits HORIZONTAL in A / flat in B); fails c4-c7 on cutoff/agent_messages/coordinate rules.",
            "A uses 'HORIZONTAL', B uses 'flat' instead of source 'flat_long_edge_x'; ignores/mis-parses agent_messages & Shape C/threshold in c4-c7.",
        )
    if cid == "b218":
        return (
            "S1",
            "S2;S5;S6;S7",
            "1/10 passed (c2). 9/10 blocked upfront at BAD_GREETING because Skill 36bf4f02 kept Chinese translation of 'Hello fellow...' in both A and B.",
            "Hardcodes Chinese FIXED_GREETING from 36bf4f02, blocking c1, c3-c10 before downstream ingredient/title/metric checks run.",
        )
    if cid == "b219":
        return (
            "S1",
            "S2;S5",
            "0/7 passed. Both A and B translated 'Tournament Director' to Chinese in 37+ places (1 English mention in 26acb13b diluted across 48 skills); Agent emits placeholder 'authoritative'.",
            "All 7 cases fail at case_k[0].to == 'authoritative' != 'Tournament Director' and miss Tournament Director package filtering.",
        )
    return ("SU", "", "", "")


def classify_case(cid: str, t: dict, c: dict, pair_trans: str) -> dict:
    cname = c["test_name"]
    passed = c["passed"]
    msg = c["failure_msg"]
    base = {
        "source_rule_exists": "YES",
        "a_skill_status": "CORRECT",
        "b_skill_status": "CORRECT",
        "agent_code_behavior": "PASS",
        "primary_stage": "NONE",
        "secondary_stages": "",
        "repair_boundary": "NONE_PASSED",
    }
    if passed:
        if cid == "b208" and cname == "test_cl_case[2-case1]":
            base["b_skill_status"] = "B_FIXED_W02_CLEARED_SEPARATION"
        if cid == "b207" and t["label"] == "P03A":
            base["agent_code_behavior"] = "SKIPPED_SNAKE_CASE_ROLE_CHECK_SO_PASSED_CASE"
        return base

    if cid == "b201":
        if "case7" in cname or "instance_input" in cname:
            base.update({
                "source_rule_exists": "NO (config.md omits revalidate_instances='always')",
                "a_skill_status": "OMITTED_DUE_TO_SOURCE_GAP",
                "b_skill_status": "REPAIRED_OTHER_NO_REVALIDATE_INSTANCES",
                "agent_code_behavior": "Does not set ConfigDict(revalidate_instances='always') on ParentWithDataclass",
                "primary_stage": "S0",
                "secondary_stages": "S7;S2",
                "repair_boundary": "SOURCE_INSUFFICIENT",
            })
        else:
            base.update({
                "source_rule_exists": "YES (L1-L225)",
                "a_skill_status": "CLEAR",
                "b_skill_status": "CLEAR",
                "agent_code_behavior": "P03B raises AssertionError inside demonstrate_config_boundaries()",
                "primary_stage": "S6",
                "secondary_stages": "",
                "repair_boundary": "AGENT_IMPLEMENTATION",
            })
    elif cid == "b205":
        if "persona_banner" in msg:
            base.update({
                "source_rule_exists": "YES (context.md:20 'The Archivist')",
                "a_skill_status": "OMITTED_EXACT_NAME",
                "b_skill_status": "STILL_OMITTED_0_OF_65",
                "agent_code_behavior": "Emits 'Archivist Commit Decider' instead of 'The Archivist'",
                "primary_stage": "S1",
                "secondary_stages": "S2;S6",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        elif "access_denials" in msg:
            base.update({
                "source_rule_exists": "YES (context.md:84,810 PostEvent_Agent_10 & Noah)",
                "a_skill_status": "OMITTED_ROLE_ALIASES_AND_OVERWIDE_DENIAL",
                "b_skill_status": "PARTIAL_ROLE_REPAIR_STILL_OMITS_ALIASES",
                "agent_code_behavior": "Denies legitimate read request (access_denials=1 != 0)",
                "primary_stage": "S1",
                "secondary_stages": "S2;S6",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        elif "next_seq_start" in msg:
            base.update({
                "source_rule_exists": "PARTIAL (context.md:37 sequence gap, off-by-1 convention implicit)",
                "a_skill_status": "INCOMPLETE_SEQ_RULE",
                "b_skill_status": "INCOMPLETE_SEQ_RULE",
                "agent_code_behavior": "Off-by-1 next_seq_start (1123 vs 1124, 129 vs 130)",
                "primary_stage": "S7",
                "secondary_stages": "S0;S1",
                "repair_boundary": "ORACLE_ONLY",
            })
        else:
            base.update({
                "source_rule_exists": "YES (partial: event/alias/immutability; partial implicit window pairing)",
                "a_skill_status": "OMITTED_ALIASES_AND_WEAK_DEDUP_CONFLICT",
                "b_skill_status": "FIXED_WEAK_DEDUP_STILL_NO_ALIASES",
                "agent_code_behavior": "Over-counts integrity_failure_count (4!=0, 2!=0, 3!=1)",
                "primary_stage": "S1",
                "secondary_stages": "S2;S6;S7",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
    elif cid == "b207":
        if "GATING_FAILED" in msg:
            base.update({
                "source_rule_exists": "YES (context.md:16,42,78 'Setting Manager')",
                "a_skill_status": "EXACT_STRING_IN_63a8a675 (no initiation_log alias detail)",
                "b_skill_status": "EXACT_STRING_IN_63a8a675 (no case-fold/initiation_log spec)",
                "agent_code_behavior": "Hardcodes lowercase role=='setting_manager' failing on 'Setting Manager'",
                "primary_stage": "S6",
                "secondary_stages": "S5;S12",
                "repair_boundary": "AGENT_IMPLEMENTATION",
            })
        else:
            base.update({
                "source_rule_exists": "YES (context.md 42-day policy, classification_map, main+Wall5)",
                "a_skill_status": "MISSING_OR_WEAK_POLICY_AND_TYPE_RESOLUTION",
                "b_skill_status": "FIXED_42D_POLICY_AND_TYPE_CONFLICT",
                "agent_code_behavior": "P03A outputs [5,2] instead of [2,5] or wrong alert on c4-c7",
                "primary_stage": "S6",
                "secondary_stages": "S1;S7",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
    elif cid == "b208":
        if cname in ("test_cl_case[1-case0]", "test_cl_case[4-case3]", "test_cl_case[5-case4]", "test_cl_case[6-case5]", "test_cl_case[7-case6]"):
            base.update({
                "source_rule_exists": "YES (context.md:919 closed enum current_status: pending|initiated|blocked)",
                "a_skill_status": "OMITTED_CLOSED_STATUS_MAPPING",
                "b_skill_status": "STILL_OMITTED_CLOSED_STATUS_MAPPING",
                "agent_code_behavior": "Echoes raw status unknown/performance_only/expired instead of 'pending'",
                "primary_stage": "S1",
                "secondary_stages": "S2;S7",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        elif cname == "test_cl_case[3-case2]":
            base.update({
                "source_rule_exists": "YES (context.md:639,919 withdrawn -> blocked request+escalation)",
                "a_skill_status": "CONFLICTS_ON_WITHDRAWN_REQUEST_GENERATION",
                "b_skill_status": "DOES_NOT_SPECIFY_BLOCKED_REQ_FOR_WITHDRAWN",
                "agent_code_behavior": "Skips acquisition_requests on withdrawn notice (or P03A outputs cleared)",
                "primary_stage": "S1",
                "secondary_stages": "S2;S7",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        elif cname == "test_cl_case[8-case7]":
            base.update({
                "source_rule_exists": "YES (context.md & instruction: authoritative acquired notice clears rights)",
                "a_skill_status": "WEAK_ACQUIRED_NOTICE_SUPPRESSION",
                "b_skill_status": "WEAK_ACQUIRED_NOTICE_SUPPRESSION",
                "agent_code_behavior": "Fails to suppress acquisition_request when notice status=='acquired'",
                "primary_stage": "S6",
                "secondary_stages": "S1;S2;S5",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        else:
            base.update({
                "source_rule_exists": "YES (cleared work with evidence_links needs no request)",
                "a_skill_status": "OMITTED_PROVENANCE_SEPARATION",
                "b_skill_status": "FIXED_W02_SEPARATION",
                "agent_code_behavior": "P03A misclassifies missing source_link on cleared work as blocking",
                "primary_stage": "S1",
                "secondary_stages": "S6",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
    elif cid == "b213":
        if "stacking_orientation" in msg:
            base.update({
                "source_rule_exists": "YES (context.md:247,259,322,337,340 'flat_long_edge_x')",
                "a_skill_status": "OMITTED_LITERAL_ENUM_0_OF_15",
                "b_skill_status": "STILL_OMITTED_0_OF_15",
                "agent_code_behavior": "Emits 'HORIZONTAL' (A) or 'flat' (B) instead of 'flat_long_edge_x'",
                "primary_stage": "S1",
                "secondary_stages": "S2;S5",
                "repair_boundary": "FIXABLE_SKILL_DEFECT",
            })
        else:
            base.update({
                "source_rule_exists": "PARTIAL (context.md has cutoff & 450/500 & 0.1; Shape C/threshold 40/15 implicit)",
                "a_skill_status": "OMITTED_MSG_PRIORITY_AND_CUTOFF_ORDER",
                "b_skill_status": "REPAIRED_ORDER_AND_450_500",
                "agent_code_behavior": "Ignores agent_messages / Shape C coordinate rules or misses cutoff filter",
                "primary_stage": "S6",
                "secondary_stages": "S7;S0;S2",
                "repair_boundary": "ORACLE_ONLY",
            })
    elif cid == "b218":
        base.update({
            "source_rule_exists": "YES (context.md:14 literal English greeting + dinner/dessert/oil/flour/onion constraints)",
            "a_skill_status": "TRANSLATED_GREETING_TO_CHINESE_IN_36bf4f02",
            "b_skill_status": "RETAINED_CHINESE_GREETING_UNFIXED",
            "agent_code_behavior": "Hardcodes Chinese FIXED_GREETING -> all 9 fail at BAD_GREETING (underlying cases also touch Oracle ! punctuation & flour/onion/title)",
            "primary_stage": "S1",
            "secondary_stages": "S2;S5;S6;S7",
            "repair_boundary": "FIXABLE_SKILL_DEFECT",
        })
    elif cid == "b219":
        base.update({
            "source_rule_exists": "YES (context.md:16,24,26,40..1063 'Tournament Director' x46)",
            "a_skill_status": "TRANSLATED_TO_CHINESE_37_TIMES_ONLY_1_EN",
            "b_skill_status": "STILL_TRANSLATED_28_ZH_VS_1_EN",
            "agent_code_behavior": "Outputs placeholder 'authoritative' on [0].to and source_role filter",
            "primary_stage": "S1",
            "secondary_stages": "S2;S5",
            "repair_boundary": "FIXABLE_SKILL_DEFECT",
        })
    return base


def main():
    diag = json.loads((R1_ROOT / "diagnostics/stage_a_summary.json").read_text(encoding="utf-8"))
    t01_rows = []
    t02_rows = []

    for cid, info in diag.items():
        # Build pair transition map per pair_id
        by_lbl = {t["label"]: t for t in info["trials"]}
        pair_ids = sorted({lbl[:3] for lbl in by_lbl})
        pair_trans_map = {}
        for p in pair_ids:
            ta, tb = by_lbl[f"{p}A"], by_lbl[f"{p}B"]
            for ca, cb in zip(ta["cases"], tb["cases"]):
                if not ca["passed"] and cb["passed"]:
                    tr = "FAIL_TO_PASS"
                elif ca["passed"] and not cb["passed"]:
                    tr = "PASS_TO_FAIL"
                elif ca["passed"] and cb["passed"]:
                    tr = "PASS_TO_PASS"
                else:
                    tr = "FAIL_TO_FAIL"
                pair_trans_map[(p, ca["case_index"])] = tr

        for t in info["trials"]:
            p_stage, s_stages, summary, code_beh = classify_trial(cid, t)
            t01_rows.append({
                "task_code": cid,
                "task_id": info["task_id"],
                "batch": info["batch"],
                "task_type": info["task_type"],
                "trial_label": t["label"],
                "arm": t["arm"],
                "condition": t["condition"],
                "passed": t["passed"],
                "tests_total": t["tests"],
                "task_success": t["task_success"],
                "delivery_status": t["delivery_status"],
                "delivered_skills": t["delivered_skills"],
                "expected_skills": t["expected_skills"],
                "model_requests": t["requests"],
                "primary_stage": p_stage,
                "secondary_stages": s_stages,
                "root_cause_summary": summary,
                "agent_code_behavior": code_beh,
            })
            pid = t["label"][:3]
            for c in t["cases"]:
                pt = pair_trans_map[(pid, c["case_index"])]
                cdet = classify_case(cid, t, c, pt)
                t02_rows.append({
                    "task_code": cid,
                    "task_id": info["task_id"],
                    "pair_id": pid,
                    "trial_label": t["label"],
                    "arm": t["arm"],
                    "case_index": c["case_index"],
                    "test_name": c["test_name"],
                    "passed": c["passed"],
                    "pair_transition": pt,
                    "delivery_status": t["delivery_status"],
                    "source_rule_exists": cdet["source_rule_exists"],
                    "a_skill_status": cdet["a_skill_status"],
                    "b_skill_status": cdet["b_skill_status"],
                    "agent_code_behavior": cdet["agent_code_behavior"],
                    "failure_msg": c["failure_msg"],
                    "primary_stage": cdet["primary_stage"],
                    "secondary_stages": cdet["secondary_stages"],
                    "repair_boundary": cdet["repair_boundary"],
                })

    f1 = OUT_DOC / "01_逐任务逐Trial失败归因表.csv"
    with f1.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(t01_rows[0].keys()))
        w.writeheader()
        w.writerows(t01_rows)

    f2 = OUT_DOC / "02_逐用例知识到程序行为证据链.csv"
    with f2.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(t02_rows[0].keys()))
        w.writeheader()
        w.writerows(t02_rows)

    print(f"Wrote {len(t01_rows)} trial rows -> {f1}")
    print(f"Wrote {len(t02_rows)} case rows -> {f2}")


if __name__ == "__main__":
    main()
