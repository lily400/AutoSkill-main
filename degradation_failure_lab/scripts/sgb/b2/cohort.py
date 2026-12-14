"""Discover pinned SGB data and select from source/public-instruction reviews."""
from collections import Counter
from pathlib import Path
import random
import tomllib

from common import (BATCH, CANDIDATES, LAB, MANIFEST, SEED, STRATA, checked, csv_file,
                    digest, frozen_batch, jsonl, md, put, read, ref, require, stamp, within)

SG = LAB / "data/manifests/sgb"
PIN = LAB / "configs/datasets/sgb.json"
REVIEW = "evidence/source_public_review.json"
BINDINGS = SG / "b1/task_bindings.v1.jsonl"
FAMILIES = SG / "b1/task_family_map.v1.jsonl"
HOLDOUT_FAMILIES = {"docling", "faker", "librosa", "moviepy", "pdfplumber", "pypdf2", "scikit-image"}
COLUMNS = ("task_id", "task_key", "source_type", "collection", "source_bundle_id", "source_count",
           "source_available", "source_file_hashes", "family_id", "family_route", "existing_profile_binding",
           "public_instruction_available", "official_runner_exists", "oracle_file_present",
           "runtime_evidence", "adapter", "b1_duplicate", "b1_document_overlap", "holdout", "stratum", "disposition")


def inventory(work):
    pin = read(PIN)
    snapshot = within(LAB, pin["snapshot"])
    registry = within(LAB, pin["registry"])
    require(digest(registry) == pin["registry_sha256"], "SGB registry hash drift")
    require(digest(snapshot / "snapshot_manifest.json") == pin["snapshot_manifest_sha256"], "Snapshot manifest hash drift")
    b1 = {x["task_key"] for x in jsonl(BINDINGS)}
    family = {row["task_key"]: row for row in jsonl(FAMILIES)}
    rows = jsonl(registry)
    prior_hashes = {s["sha256"] for row in rows if row["task_key"] in b1 for s in row["sources"]}
    official = (set((snapshot / "skill_evaluation").glob("*/*/task.toml")) |
                set((snapshot / "skill_evaluation").glob("*/*/*/task.toml")))
    seen, digests, results = set(), {}, []
    source_hashes = set()
    adapter_base = LAB / "downstream_eval/tasks/sgb/audited"
    for row in rows:
        tid, key = row["original_task_id"], row["task_key"]
        candidates = [snapshot / p for p in row["official_assets"]
                      if p.startswith("skill_evaluation/") and p.endswith("/task.toml")]
        require(len(candidates) == 1 and candidates[0] in official, f"Official task ambiguous: {tid}")
        task_path = candidates[0]
        seen.add(task_path)
        task = tomllib.loads(task_path.read_text(encoding="utf-8"))
        task_dir = task_path.parent
        task_type = row["source_type"]
        route = family[key]
        fid = route["primary_family_id"]
        source = row["sources"]
        hashes = {s["sha256"] for s in source}
        available = bool(source)
        for item in source:
            path = within(LAB, item["path"])
            if path not in digests:
                digests[path] = digest(path) if path.is_file() else None
            available &= digests[path] == item["sha256"]
        if available:
            source_hashes.update(hashes)
        instruction = task_dir / "instruction.md"
        runner = task_dir / row["official_task"]["validation"]["runner"]
        oracle = runner.is_file() and any(
            (task_dir / "tests" / name).is_file() for name in ("eval.py", "testcases.json"))
        if (adapter_base / tid / "runtime.lock.json").is_file() or key in b1:
            adapter = "EXISTING"
        elif task_type == "domain_knowledge_doc" and (task_dir / "tests/testcases.json").is_file():
            adapter = "JSON_BRIDGE"
        elif task_type == "code_doc":
            adapter = "CODE_DOC_BRIDGE"
        else:
            adapter = "SCRIPT_VERIFIER_REQUIRED"
        results.append({
            "task_id": tid, "task_key": key, "source_type": task_type, "collection": row["collection"],
            "source_bundle_id": row["source_bundle_id"], "source_count": len(source), "source_available": available,
            "source_file_hashes": sorted(hashes), "family_id": fid, "family_route": route["routing_status"],
            "existing_profile_binding": key in b1, "public_instruction_available": instruction.is_file(),
            "official_runner_exists": runner.is_file(), "oracle_file_present": oracle,
            "runtime_evidence": row["runtime_status"], "adapter": adapter, "b1_duplicate": key in b1,
            "b1_document_overlap": bool(hashes & prior_hashes), "holdout": fid in HOLDOUT_FAMILIES or row["collection"] in HOLDOUT_FAMILIES,
            "official_task_path": str(task_dir), "instruction": ref(instruction) if instruction.is_file() else None,
            "runtime_kind": row["official_task"]["runtime"]["docker_image"],
            "submission_kind": row["official_task"]["submission"]["kind"],
            "evaluation_kind": row["official_task"]["evaluation"]["type"],
            "enabled": task.get("task", {}).get("status", row["official_task"]["task"]["status"]) == "enabled",
            "sources": [{**s, "file": str(within(LAB, s["path"]))} for s in source],
        })
    require(seen == official and len(results) == len(seen) and len(b1) == 10, "SGB/B1 task index mismatch")
    # Same-source tasks are held out together even if a Future registry alias changes Family names.
    holdout_hashes = {h for r in results if r["holdout"] for h in r["source_file_hashes"]}
    for row in results:
        row["holdout"] |= bool(holdout_hashes.intersection(row["source_file_hashes"]))
    summary = dict(
        tasks=len(results), source_available=sum(r["source_available"] for r in results),
        official_runner=sum(r["official_runner_exists"] for r in results),
        oracle_files=sum(r["oracle_file_present"] for r in results),
        oracle_or_runner=sum(r["oracle_file_present"] or r["official_runner_exists"] for r in results),
        historical_runtime_evidence=sum(r["runtime_evidence"] != "NOT_RUN" for r in results),
        b2_historical_runtime_evidence=sum(not r["b1_duplicate"] and r["runtime_evidence"] != "NOT_RUN" for r in results),
        existing_profiles=sum(r["existing_profile_binding"] for r in results),
        family_routable=sum(r["family_route"] in ("READY", "READY_PRIMARY_BATCH") for r in results),
        needs_adapter=sum(r["adapter"] != "EXISTING" for r in results),
        b1_duplicate=sum(r["b1_duplicate"] for r in results), different_source_contents=len(source_hashes),
        source_aliases=len({s["source_id"] for r in results if r["source_available"] for s in r["sources"]}),
        source_bundles=len({r["source_bundle_id"] for r in results if r["source_available"]}),
        source_collections=len({(r["source_type"], r["collection"]) for r in results if r["source_available"]}),
        families=len({r["family_id"] for r in results if r["family_id"]}),
        holdout=sum(r["holdout"] for r in results), by_task_type=dict(Counter(r["source_type"] for r in results)),
    )
    return {"revision": pin["revision"], "assets": {"pin": ref(PIN), "registry": ref(registry),
            "family_map": ref(FAMILIES), "b1_bindings": ref(BINDINGS)}, "counts": summary, "tasks": results}


def disposition(row, review, selected):
    if row["b1_duplicate"]:
        return "B1_EXCLUDED"
    if row["holdout"]:
        return "SOURCE_HOLDOUT"
    if not row["source_available"]:
        return "SOURCE_MISSING_OR_CHANGED"
    if not row["enabled"] or not row["public_instruction_available"]:
        return "PUBLIC_TASK_UNAVAILABLE"
    if row["family_route"] not in ("READY", "READY_PRIMARY_BATCH"):
        return "FAMILY_PENDING"
    if row["source_type"] == "code_repo":
        return "SCRIPT_RUNTIME_OUTSIDE_INITIAL_ADAPTER"
    if not row["official_runner_exists"] or not row["oracle_file_present"]:
        return "ORACLE_ASSETS_NOT_FOUND"
    if row["task_id"] not in review:
        return "NO_SOURCE_DEPENDENCE_REVIEW_FOR_CURRENT_DRAW"
    if row["task_id"] not in selected:
        return "REVIEWED_NOT_DRAWN"
    return "SELECTED"


def discover(work):
    data = inventory(work)
    reviews = read(work / REVIEW)["tasks"]
    selected = {t["task_id"] for t in frozen_batch(work)["tasks"]} if (work / MANIFEST).exists() else set()
    for row in data["tasks"]:
        row["stratum"] = reviews.get(row["task_id"], {}).get("stratum", "")
        row["disposition"] = disposition(row, reviews, selected)
    frozen = bool(selected)
    for key, value in data["assets"].items():
        checked(value)
    put(work / "evidence/inventory.json", data)
    csv_file(work / CANDIDATES, COLUMNS, data["tasks"])
    return data


def select(work, count):
    if (work / MANIFEST).exists():
        existing = frozen_batch(work)
        require(len(existing["tasks"]) == count, "Existing cohort count differs. Use a fresh B2 workspace.")
        return existing
    data = discover(work)
    reviews = read(work / REVIEW)["tasks"]
    by_name = {r["task_id"]: r for r in data["tasks"]}
    rng = random.Random(SEED)
    used_families, used_docs = set(), set()
    picks, draw = [], {}
    for stratum in STRATA:
        group = []
        for name, review in sorted(reviews.items()):
            row = by_name[name]
            require(review["stratum"] in STRATA and row["disposition"] == "REVIEWED_NOT_DRAWN",
                    f"Review included an ineligible task: {name}")
            if review["stratum"] == stratum:
                require(review["source_id"] in {s["source_id"] for s in row["sources"]}, f"Unbound review source: {name}")
                group.append(row)
        rng.shuffle(group)
        draw[stratum] = [{"task_id": r["task_id"], "decision": "NOT_DRAWN"} for r in group]
        quota = count // len(STRATA) + (list(STRATA).index(stratum) < count % len(STRATA))
        pinned = [r for r in group if "pilot" in reviews[r["task_id"]]]
        require(len(pinned) == 1, f"One prespecified pilot needed in {stratum}")
        pool = pinned + [r for r in group if r not in pinned]
        statuses = {r["task_id"]: r for r in draw[stratum]}
        chosen = 0
        for row in pool:
            if chosen == quota:
                break
            name = row["task_id"]
            hashes = set(row["source_file_hashes"])
            if row["family_id"] in used_families or hashes & used_docs:
                statuses[name]["decision"] = "SHARED_DOCUMENT_OR_FAMILY"
                continue
            used_families.add(row["family_id"])
            used_docs.update(hashes)
            picks.append({**row, "review": reviews[name]})
            statuses[name]["decision"] = "PILOT_PRESPECIFIED" if row in pinned else "STRATIFIED_DRAW"
            chosen += 1
        require(chosen == quota, f"{stratum} has {chosen}/{quota} independent reviewed tasks")
    for i, row in enumerate(picks, 1):
        label = f"b2{i:02}"
        row.update(case_id="case" + label, experiment_id=f"{BATCH}-{label}",
                   draw_decision=next(x["decision"] for x in draw[row["stratum"]] if x["task_id"] == row["task_id"]))
        order = ["P01A", "P01B", "P02B", "P02A", "P03A", "P03B"]
        row["paired_order"] = order if rng.getrandbits(1) else [x[:3] + ("A" if x[-1] == "B" else "B") for x in order]
        row["generation_runs"] = {v: label + v.lower() for v in ("D0", "D1", "D2") if v == "D0" or "pilot" in row["review"]}
        row.pop("disposition")
    manifest = {"batch_id": BATCH, "time_beijing": stamp(), "seed": SEED, "revision": data["revision"],
                "source_public_review": ref(work / REVIEW), "inputs": data["assets"], "counts": data["counts"],
                "draw": draw, "tasks": picks}
    path = put(work / MANIFEST, manifest, frozen=True)
    put(work / "evidence/freeze.json", {"batch_id": BATCH, "manifest_sha256": digest(path)}, frozen=True)
    held = [r for r in data["tasks"] if r["holdout"]]
    csv_file(work / "evidence/holdout.csv", COLUMNS, held)
    discover(work)
    lines = ["# B2 新增任务筛选", "",
             f"固定数据修订 {data['revision']}。抽样种子 {SEED}。从锁定的源文片段和公开说明审核表抽样。",
             "五类各预先纳入一项具备配对退化区域的任务，其余按种子洗牌。抽样拒绝已入选的 Family 或完全相同的文档内容。",
             "第一批十项全部排除。后续测试保留整组 Family 及同哈希文档的所有任务。筛选表记录其余范围和原因。",
             "", "| 知识类型 | 任务 | Family | 源文依赖 |", "|---|---|---|---|"]
    for t in picks:
        lines.append(f"| {STRATA[t['stratum']]} | {t['task_id']} | {t['family_id']} | {t['review']['why']} |")
    lines += ["", f"冻结 SHA256 {digest(path)}。共 {len(used_docs)} 份不同字节文档、{len(used_families)} 个 Family。",
              "档案中的容器运行证据属于既有批次。B2 执行能力还需独立验收。域文档中的源流转片段按发布源文处理，目标任务的评分文件未用于入选与锚点选择。"]
    md(work / "02_新增20任务筛选依据与分层结果.md", "\n".join(lines), frozen=True)
    return manifest
