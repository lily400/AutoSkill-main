"""Semantic review intake, first-observed loss and minimal body-only Skill repair."""
from collections import Counter
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import shutil

from common import active_run_id, checked, csv_file, digest, frozen_batch, md, put, read, ref, require, stamp, within, write
from upstream import no_generated_skills, run_dir, source_text, text_metrics
from pydantic_oracle import TASK_ID as PYDANTIC_TASK_ID
from file_oracle import FILE_TASKS

STAGES = {
    "source": ("documents.json", "doc_id"),
    "window": ("windows.json", "window_id"),
    "support": ("support_records.json", "support_id"),
    "draft": ("skill_drafts.json", "draft_id"),
    "spec": ("skill_specs.json", "skill_id"),
    "registration": ("registered_skill_specs.json", "skill_id"),
    "final": ("skill_files.json", None),
}
STATUSES = {"COMPLETE", "PARTIAL", "MISSING", "CONFLICT", "MISBOUND", "UNSUPPORTED", "UNKNOWN", "NOT_APPLICABLE"}
DEFECTS = STATUSES - {"UNKNOWN", "COMPLETE", "NOT_APPLICABLE"}
FIELDS = ("entity", "entity_type", "parameter", "value", "condition", "action", "conclusion",
          "exception", "priority", "dependency", "applicable_scope")


def catalogue(work):
    """Bind source-only human annotations to exact source lines and immutable bytes."""
    annotations = read(work / "evidence/source_knowledge_annotations.json")
    by_task = {}
    for task in frozen_batch(work)["tasks"]:
        existing = annotations.get(task["task_id"], [])
        require(existing, f"Missing source review for {task['task_id']}")
        sources = {s["source_id"]: s for s in task["sources"]}
        known = []
        for i, item in enumerate(existing, 1):
            source = sources[item["source_id"]]
            path = Path(source["file"])
            require(digest(path) == source["sha256"], f"Stale rule source: {path}")
            lines = source_text(path.read_bytes()).splitlines()
            first, last = item["lines"]
            require(1 <= first <= last <= len(lines), f"Invalid source range: {task['task_id']}")
            excerpt = "\n".join(lines[first-1:last]).strip()
            require(excerpt and item["claim"] and item["entity"], "A source atom requires evidence, entity and claim")
            known.append({
                "task_id": task["task_id"], "knowledge_id": task["case_id"] + f"-K{i:02}",
                "source_id": item["source_id"], "source_location": f"L{first}-L{last}",
                "source_sha256": source["sha256"], "evidence": excerpt, "claim": item["claim"],
                "source_status": item.get("source_status", "COMPLETE"), "relationship": item["relationship"],
                **{k: item.get(k) for k in FIELDS},
            })
        require(len({(x["source_id"], x["source_location"], x["claim"]) for x in known}) == len(known), "Duplicate source atom")
        by_task[task["task_id"]] = known
    return by_task


def review_stage(segments, directory, output):
    require(set(segments) == set(STAGES), "Each semantic judgement requires all seven stages")
    first, last_complete, unresolved = None, True, False
    for stage, (filename, key) in STAGES.items():
        node = segments[stage]
        status = node["status"]
        require(status in STATUSES and node["reason"].strip(), f"Review rationale missing: {stage}")
        entries = node.get("ids", [])
        if stage in ("source", "final"):
            known = output.get(stage, [])
        else:
            known = [x[key] for x in read(directory / filename)]
        require(set(entries) <= set(known), f"Unknown stage evidence identity: {stage}")
        if status == "NOT_APPLICABLE":
            supports = read(directory / "support_records.json")
            require(stage == "window" and not known and supports and
                    all(x.get("metadata", {}).get("extraction_unit") == "section" for x in supports),
                    "A bypassed Window requires observed section extraction")
            continue
        if status != "UNKNOWN":
            require(entries or (status == "MISSING" and node.get("scope_checked")), f"No reviewed evidence for {stage}")
        if stage != "source" and status in DEFECTS and first is None:
            first = {"first_defect_observed": stage, "first_loss_confirmed": stage if last_complete and not unresolved else "UNKNOWN"}
        unresolved |= status == "UNKNOWN"
        last_complete = status == "COMPLETE"
    return first or {"first_defect_observed": "", "first_loss_confirmed": ""}


def package_ids(freeze_dir):
    return {f.parent.name: f for f in (freeze_dir / "skills").glob("*/SKILL.md")}


def audit_one(work, task, version, knowledge):
    run_id = active_run_id(work, task, version)
    directory = work / "evidence/stages" / run_id
    review = work / "reviews" / (run_id + ".json")
    freeze_dir = work / "banks" / run_id / "A"
    seal = freeze_dir.parent / "original_seal.json"
    empty_bank = not seal.is_file()
    if empty_bank:
        target = run_dir(work, task, version)
        if read(target / "status.json")["state"] != "FAILED" or not no_generated_skills(target):
            return "NOT_RUN", []
        seal = directory / "verification.json"
        if not seal.is_file() or not review.is_file():
            return "NO_GENERATED_SKILLS", []
    stage_inventory = {p.name: digest(p) for p in sorted(directory.glob("*.json"))}
    if not review.is_file():
        return "NEEDS_SEMANTIC_REVIEW", []
    doc = read(review)
    require(doc["reviewer"].strip() and doc["stage_files_sha256"] == stage_inventory and
            doc["original_seal_sha256"] == digest(seal), f"Review drift: {review}")
    ids = {x["knowledge_id"] for x in knowledge}
    indexed = {x["knowledge_id"]: x for x in doc["judgments"]}
    require(len(indexed) == len(doc["judgments"]) and ids <= set(indexed), "Missing or duplicate knowledge judgement")
    created = set(indexed) - ids
    require(all(indexed[x]["stages"]["final"]["status"] == "UNSUPPORTED" for x in created),
            "Additional judgements must identify unsupported generated claims")
    followup_path = review.with_suffix(".second.json")
    followup = {}
    if followup_path.is_file():
        supplement = read(followup_path)
        require(supplement["initial_review_sha256"] == digest(review), "Independent recheck input changed")
        followup = supplement["reviews"]
    sources = [x["source_id"] for x in knowledge]
    final_ids = list(package_ids(freeze_dir))
    results = []
    for kid, decision in indexed.items():
        require(decision.get("claim") or kid in ids, "Unsupported additions need their actual generated claim")
        result = review_stage(decision["stages"], directory, {"source": sources, "final": final_ids})
        second = decision.get("second_review") or followup.get(kid)
        if second and second.get("evidence"):
            require(digest(within(work, second["evidence"]["path"])) == second["evidence"]["sha256"],
                    "Independent recheck evidence changed")
        if second:
            require(second["reviewer"].strip() and second["reviewer"] != doc["reviewer"] and
                    second["reason"].strip(), "Independent recheck needs a second reviewer and rationale")
        source_unresolved = decision["stages"]["source"]["status"] in ("UNKNOWN", "CONFLICT")
        flagged = bool(decision.get("requires_recheck")) or any(
            x["status"] in ("UNKNOWN", "CONFLICT", "MISBOUND") for x in decision["stages"].values())
        results.append({"task_id": task["task_id"], "version": version, "run_id": run_id, "knowledge_id": kid,
                        "reviewer": doc["reviewer"], "second_review": second, "review": str(review),
                        "stages": decision["stages"], **result, "structural_missing": bool(decision.get("structural_missing")),
                        "requires_recheck": source_unresolved or (flagged and not second)})
    return "NO_GENERATED_SKILLS" if empty_bank else "REVIEWED", results


def audit(work):
    by_task = catalogue(work)
    records = []
    status = {}
    for task in frozen_batch(work)["tasks"]:
        status[task["task_id"]] = {}
        for version in task["generation_runs"]:
            state, found = audit_one(work, task, version, by_task[task["task_id"]])
            records.extend(found)
            status[task["task_id"]][version] = state
    csv_file(work / "05_全部知识单元与源文证据映射.csv",
             ("task_id", "knowledge_id", "source_id", "source_location", *FIELDS, "relationship",
              "claim", "source_sha256", "source_status", "evidence"), [v for rows in by_task.values() for v in rows])
    rows = [{"task_id": t, "version": ver, "state": state} for t, versions in status.items() for ver, state in versions.items()]
    rows.extend({"task_id": x["task_id"], "version": x["version"], "state": "REVIEWED", "knowledge_id": x["knowledge_id"],
                 "stage": stage, "status": v["status"], "first_defect_observed": x["first_defect_observed"],
                 "first_loss_confirmed": x["first_loss_confirmed"], "review": x["review"]}
                for x in records for stage, v in x["stages"].items())
    csv_file(work / "07_各阶段知识损失统计.csv",
             ("task_id", "version", "state", "knowledge_id", "stage", "status",
              "first_defect_observed", "first_loss_confirmed", "review"), rows)
    manifest = {"coverage": status, "judgments": records,
                "second_review": [r for r in records if r["requires_recheck"]]}
    put(work / "evidence/semantic_audit.json", manifest)
    counts = Counter(v for versions in status.values() for v in versions.values())
    definitions = {
        "COMPLETE": "所需内容、关系和范围均正确", "PARTIAL": "实体存在但字段、范围或关系不完整",
        "MISSING": "在已审核的适用范围内缺失", "CONFLICT": "表达彼此矛盾或与同条件原文冲突",
        "MISBOUND": "正确片段绑定到错误实体、参数或条件",
        "UNSUPPORTED": "生成主张缺少适用源文支持", "UNKNOWN": "证据缺失、无法判定或未审核",
        "NOT_APPLICABLE": "该官方运行直接从文档章节提取，未经过 Window 实体",
    }
    lines = ["# B2 知识完整性与知识关系审计", "",
             f"源文已登记 {sum(map(len, by_task.values()))} 项初始知识单元，覆盖 {len(by_task)} 个任务。"
             "源文核对覆盖任务相关规则与关系。后续审计可据已冻结源文登记新增证据。",
             f"版本审计进度 {dict(counts)}。真实逐阶段语义条目 {len(records)}，"
             f"独立复核队列 {len(manifest['second_review'])} 项。",
             "阶段用 SGB 官方导出中的 ingest、extract、compile、register 对应实体。"
             "首个观察到异常的阶段和有完整前序证据的首次损失分别记录。",
             "", "| 判定 | 定义 |", "|---|---|"]
    lines.extend(f"| {k} | {v} |" for k, v in definitions.items())
    lines += ["", "规则判断由语义核对给出。文件哈希、行号和阶段 ID 校验用于追溯。"
              "仅出现关键词或相似片段时保留为待复核证据。未运行结果的分子、分母留空。"]
    md(work / "06_知识完整性与知识关系审计报告.md", "\n".join(lines))
    return manifest, by_task


def body_repair(original, replacements):
    text = original.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    separator = newline + "---" + newline
    require(text.startswith("---" + newline) and separator in text, "Invalid original Skill frontmatter")
    header, body = text.split(separator, 1)
    for old, new in replacements:
        require(old and old != new and body.count(old) == 1, "Patch must affect one exact Skill body range")
        body = body.replace(old, new, 1)
    return (header + separator + body).encode()


def scoped_repair(original, *, body_replacements=(), description_replacement=None, allowed_scopes=("body",), acceptance_kwargs=None):
    """Configurable scoped repair supporting body/description/examples/triggers/constraints with immutability guards.

    When acceptance_kwargs is provided (dict), runs formal ten-layer acceptance and attaches its verdict.
    """
    from downstream_eval.sgb.repair_acceptance import ScopedRepairSpec, apply_scoped_repair, run_ten_layer_acceptance

    spec = ScopedRepairSpec(
        allowed_scopes=frozenset(allowed_scopes),
        body_replacements=list(body_replacements),
        description_replacement=description_replacement,
    )
    repaired_bytes, audit_record = apply_scoped_repair(original, spec)
    if acceptance_kwargs is not None:
        audit_record["acceptance"] = run_ten_layer_acceptance(
            original_bytes=original,
            repaired_bytes=repaired_bytes,
            **acceptance_kwargs,
        )
    return repaired_bytes, audit_record


def apply_and_verify_enhancement(
    original: bytes,
    *,
    body_replacements=(),
    description_replacement=None,
    allowed_scopes=("body",),
    acceptance_kwargs: dict,
    required_layers=(),
):
    """New formal enhancement entry point (historical freeze_repair remains untouched).

    Always runs ten-layer acceptance, enforces zero failed layers and explicit verification of
    all caller-required layers, and separates NOT_CONFIGURED layers instead of reporting all-pass.
    """
    require(isinstance(acceptance_kwargs, dict) and bool(acceptance_kwargs), "Enhancement entry requires explicit acceptance_kwargs")
    repaired_bytes, audit_record = scoped_repair(
        original,
        body_replacements=body_replacements,
        description_replacement=description_replacement,
        allowed_scopes=allowed_scopes,
        acceptance_kwargs=acceptance_kwargs,
    )
    acc = audit_record["acceptance"]
    require(not acc["failed_layers"], f"Enhancement failed acceptance layers: {acc['failed_layers']}")
    for req_layer in required_layers:
        st = acc["layers"].get(req_layer, {}).get("status")
        require(st == "PASS", f"Declared required layer {req_layer!r} did not PASS (status={st!r})")
    return repaired_bytes, audit_record


def freeze_repair(work, task, defects, units):
    run_id = active_run_id(work, task, "D0")
    bank = work / "banks" / run_id
    a, b = bank / "A", bank / "B"
    proposal = work / "repairs" / (run_id + ".json")
    if not proposal.is_file():
        return None
    seal = read(bank / "original_seal.json")
    from degradation_lab.io import inventory
    require(inventory(a) == seal["files"], "Original SkillBank changed")
    reviewed = read(proposal)
    require(reviewed["reviewer"] and reviewed.get("source_only") is True and
            reviewed["original_seal_sha256"] == digest(bank / "original_seal.json"), "Repair proposal is unbound")
    allowed = {x["knowledge_id"] for x in defects if not x["structural_missing"]}
    accepted, applied, replacements = set(), [], {}
    old_paths = package_ids(a)
    for patch in reviewed["patches"]:
        sid = patch["skill_id"]
        kid = patch["knowledge_id"]
        require(sid in old_paths and kid in allowed and kid in units, "Repair requires a known, recoverable source atom and existing UUID")
        unit = units[kid]
        require(patch["source_sha256"] == unit["source_sha256"] and patch["source_location"] == unit["source_location"]
                and patch["reason"].strip() and unit["evidence"], "Repair source evidence changed")
        replacements.setdefault(sid, []).append((patch["before"], patch["after"]))
        accepted.add(kid)
        applied.append({**patch, "source_id": unit["source_id"], "claim": unit["claim"],
                        "knowledge_relation": unit["relationship"]})
    excluded = {x["knowledge_id"]: x["reason"] for x in reviewed["exclusions"]}
    require(len(accepted) >= 2 and accepted.isdisjoint(excluded) and allowed <= accepted | set(excluded)
            and all(excluded.values()), "Joint repair requires two recoverable defects and disposition of every candidate")
    planned = {old_paths[sid].relative_to(a).as_posix(): body_repair(old_paths[sid].read_bytes(), changes)
               for sid, changes in replacements.items()}
    require(all(digest(a / p) != sha256(data).hexdigest() for p, data in planned.items()), "Repair did not change Skill bytes")
    diff = []
    for p, data in sorted(planned.items()):
        diff.extend(unified_diff((a / p).read_text(encoding="utf-8").splitlines(), data.decode().splitlines(),
                                 fromfile="A/" + p, tofile="B/" + p, lineterm=""))
    # B has the same package sizes and paths except the approved body files. A remains the official freeze.
    expected_skills = {p: h for p, h in seal["files"].items() if p.startswith("skills/")}
    expected_skills.update({p: sha256(data).hexdigest() for p, data in planned.items()})
    for path, expected in expected_skills.items():
        written = b / path
        data = planned[path] if path in planned else (a / path).read_bytes()
        require(sha256(data).hexdigest() == expected, "Repair package hash mismatch")
        write(written, data, frozen=True)
    require({"skills/" + p: h for p, h in inventory(b / "skills").items()} == expected_skills, "Extra files in repaired bank")
    diff_path = md(b / "patch.diff", "\n".join(diff), frozen=True)
    token_delta = sum(text_metrics(data)["tokens_proxy"] - text_metrics((a / p).read_bytes())["tokens_proxy"]
                      for p, data in planned.items())
    document = {"run_id": run_id, "status": "REPAIR_FROZEN", "proposal": ref(proposal), "A": ref(bank / "original_seal.json"),
                "B_skill_files": expected_skills, "knowledge_coverage": sorted(accepted), "patches": applied,
                "exclusions": excluded, "skill_count_A": len(old_paths), "skill_count_B": len(package_ids(b)),
                "delta_tokens_proxy": token_delta, "diff": ref(diff_path)}
    put(b / "repair_seal.json", document, frozen=True)
    return document


def repair(work):
    semantic, knowledge = audit(work)
    tasks = frozen_batch(work)["tasks"]
    qualifications, documents = [], []
    for task in tasks:
        tid = task["task_id"]
        state = semantic["coverage"][tid]["D0"]
        issues = [r for r in semantic["judgments"] if r["task_id"] == tid and r["version"] == "D0"
                  and r["stages"]["final"]["status"] in DEFECTS]
        units = {x["knowledge_id"]: x for x in knowledge[tid]}
        recoverable = [r for r in issues if r["knowledge_id"] in units and not r["structural_missing"]
                       and r["stages"]["source"]["status"] == "COMPLETE" and
                       r["stages"]["final"]["status"] in ("PARTIAL", "MISSING", "MISBOUND", "CONFLICT")]
        group, verdict = "NOT_RUN", None
        if state == "NO_GENERATED_SKILLS":
            group = "C"
        if state == "REVIEWED":
            if any(r["requires_recheck"] for r in semantic["judgments"] if r["task_id"] == tid and r["version"] == "D0"):
                group = "E"
            elif not issues:
                group = "D"
            elif (task["adapter"] == "CODE_DOC_BRIDGE" and tid not in FILE_TASKS and tid != PYDANTIC_TASK_ID) or not recoverable:
                group = "C"
            elif len(recoverable) == 1:
                group = "B"
            else:
                group = "A"
                verdict = freeze_repair(work, task, recoverable, units)
        oracle_issue = work / "verification" / (tid + "-oracle_issue.json")
        if oracle_issue.is_file() and read(oracle_issue)["status"] == "CONFIRMED_SCORER_DISCREPANCY":
            group = "E"
        qualifications.append({"task_id": tid, "audit": state, "qualification": group, "defects": len(issues) if state == "REVIEWED" else "",
                               "recoverable": len(recoverable) if state == "REVIEWED" else "",
                               "structural_missing": sum(r["structural_missing"] for r in issues) if state == "REVIEWED" else "",
                               "freeze_status": verdict["status"] if verdict else "NOT_RUN"})
        if verdict:
            documents.append({"task_id": tid, **verdict})
    csv_file(work / "08_联合修复资格判定表.csv",
             ("task_id", "audit", "qualification", "defects", "recoverable", "structural_missing", "freeze_status"), qualifications)
    put(work / "09_联合修复知识清单与版本差异.json", {"status": "SOME_FROZEN" if documents else "NOT_RUN",
        "frozen_repairs": documents, "task_status": qualifications})
    return qualifications
