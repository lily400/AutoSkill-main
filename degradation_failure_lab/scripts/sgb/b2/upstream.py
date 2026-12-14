"""B2 source variants, official Anything2Skill staging and authorized generation."""
import json
import os
import re
import sys
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from common import (LAB, MANIFEST, RUN_RECOVERY, active_run_id, checked, digest, frozen_batch, md, put, read,
                    ref, require, stamp, within, write)

sys.path.insert(0, str(LAB / "src"))
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))
from degradation_lab.family import FamilyRegistry
from degradation_lab.io import inventory, resolve_upstream, upstream_inventory
from degradation_lab.layout import generation_path
from degradation_lab.runner import ExperimentRunner

BASE_CONFIG = LAB / "configs/sgb/b1/clean/r07/generation_config.direct.json"
UPSTREAM = LAB.parent / "AutoSkill-main"
REQUESTS = 600
OBSERVED_TOKENS = 2_400_000
MAX_OUTPUT = 16_384
PROVIDER_CONTEXT = 1_000_000
RATES = {"input": 0.30, "output": 1.20}
# The original budget checks usage before a call. Account for a final full-sized response.
MODEL_USD_CEILING = (OBSERVED_TOKENS * RATES["output"] + PROVIDER_CONTEXT * RATES["input"]
                     + MAX_OUTPUT * RATES["output"]) / 1_000_000
CONTRACT = "evidence/b2_generation_contract.v4.json"
GRANT = "authorizations/generation.json"
CONDITIONS = {"D0": "clean", "D1": "d1", "D2": "d2"}


def native_case(task):
    return "case" + task["case_id"].removeprefix("caseb") + "_b2"


def run_dir(work, task, version):
    return generation_path(work, native_case(task), CONDITIONS[version], active_run_id(work, task, version))


def source_text(data):
    return data.decode("utf-8-sig").replace("\r\n", "\n")


def text_metrics(data):
    text = source_text(data)
    # An explicitly uncalibrated estimate for offline comparisons, with a separate byte measure.
    approximate = re.findall(r"[\u3400-\u9fff]|[A-Za-z0-9_]+|[^\w\s]", text)
    tokens = sum(max(1, (len(piece) + 3) // 4) for piece in approximate)
    return {"chars": len(text), "bytes": len(data), "lines": len(text.splitlines()), "tokens_proxy": tokens}


def variant(data, mode, span):
    text = source_text(data)
    lines = text.splitlines(keepends=True)
    start, stop = span[0] - 1, span[1]
    require(0 <= start < stop <= len(lines), "Variant span outside frozen document")
    before = lines[start:stop]
    if mode == "heading":
        after = [re.sub(r"^#{1,6} ", "", row, count=1) for row in before]
        require(all(a != b for a, b in zip(before, after)), "Expected a Markdown heading")
        change = {"units": len(after), "markdown_characters_removed": sum(map(len, before)) - sum(map(len, after))}
    elif mode == "table":
        require(len(before) >= 3 and all(row.strip().startswith("|") for row in before), "Expected table rows")
        require(re.fullmatch(r"[\s|:\-]+", before[1]), "Expected a Markdown separator row")
        cells = [[v.strip() for v in row.strip().strip("|").split("|")] for row in before]
        require(len({len(row) for row in cells}) == 1, "Misaligned original table")
        after = [" ".join(v for v in row if v) + "\n" if i != 1 else "\n" for i, row in enumerate(cells)]
        require(all(after[i].split() == " ".join(row).split() for i, row in enumerate(cells) if i != 1),
                "Table cell content changed")
        change = {"units": len(after), "columns": len(cells[0]), "separator_rows": 1,
                  "nonempty_cells_preserved": sum(bool(cell) for i, row in enumerate(cells) if i != 1 for cell in row)}
    elif mode == "paragraph":
        require(len(before) == 1 and not before[0].strip() and 0 < start < len(lines) - 1
                and lines[start-1].strip() and lines[stop].strip(), "Expected a paragraph boundary")
        start -= 1
        before = lines[start:stop]
        after = [before[0].rstrip("\n") + " "]
        change = {"units": 1, "paragraph_breaks_removed": 1}
    else:
        raise ValueError(f"Unknown operator {mode}")
    modified = "".join(lines[:start] + after + lines[stop:])
    require(modified != text, "No structural change")
    if mode == "paragraph":
        require(text.split() == modified.split(), "Paragraph texts changed")
    # Preserve the original newline convention outside the treatment.
    encoded_text = modified.replace("\n", "\r\n") if data.count(b"\r\n") == data.count(b"\n") else modified
    output = encoded_text.encode("utf-8")
    if data.startswith(b"\xef\xbb\xbf"):
        output = b"\xef\xbb\xbf" + output
    return output, change


def construct(work, task):
    source = next(s for s in task["sources"] if s["source_id"] == task["review"]["source_id"])
    path = Path(source["file"])
    data = path.read_bytes()
    require(digest(path) == source["sha256"], "Source changed before degradation")
    pilot = task["review"]["pilot"]
    records = {"D0": {"file": ref(path), "metrics": text_metrics(data)}}
    for version in ("D1", "D2"):
        span = pilot[version.lower()]
        changed, structure = variant(data, pilot["operator"], span)
        target = work / "data/condition_inputs" / native_case(task) / version / path.name
        write(target, changed, frozen=True)
        records[version] = {"file": ref(target), "metrics": text_metrics(changed), "lines": span,
                            "structure": structure, "recoverability": "SURFACE_TEXT_PRESERVED_SEMANTIC_REVIEW_REQUIRED"}
    require(records["D1"]["structure"]["units"] == records["D2"]["structure"]["units"], "Treatment strength mismatch")
    require(len({r["file"]["sha256"] for r in records.values()}) == 3, "Duplicate document variants")
    return {"task_id": task["task_id"], "case_id": task["case_id"], "source_id": source["source_id"],
            "operator": pilot["operator"], "relevant": pilot["relevant"], "control": pilot["control"],
            "versions": records}


def degradation(work):
    tasks = frozen_batch(work)["tasks"]
    samples = [construct(work, task) for task in tasks if "pilot" in task["review"]]
    put(work / "evidence/degradation_manifest.json", {"cohort": ref(work / MANIFEST), "samples": samples}, frozen=True)
    lines = ["# B2 文档退化先导实验", "",
             "冻结于任何 B2 生成、评分之前。D0 使用原始字节。D1 和 D2 使用同一格式操作，仅目标区域不同。",
             "同一任务的六个条件分别冻结。D0 Skill 与同一预登记 D0 生成共享来源。D1、D2 分别独立生成。六条件各一次探索性 Trial，配对 A/B 复用仅限完全一致的预登记条件。",
             "DirectDoc 在同样的任务、工具权限和请求上限下使用完整版本文档。原始发布方提供的原文示例保留。超上下文预算时暂缓整项六条件，直到共同并预登记新的处理方案。",
             "Token 代理值按文本形态计算，用于结构比较。正式输入以模型或锁定 tokenizer 计量。",
             "", "| 任务 | 操作 | D1 相关位置 | D2 对照位置 | 字符 D0/D1/D2 | Token 代理 D0/D1/D2 |", "|---|---|---|---|---:|---:|"]
    for sample in samples:
        v = sample["versions"]
        counts = lambda key: "/".join(str(v[k]["metrics"][key]) for k in CONDITIONS)
        lines.append(f"| {sample['task_id']} | {sample['operator']} | L{v['D1']['lines']} {sample['relevant']} | "
                     f"L{v['D2']['lines']} {sample['control']} | {counts('chars')} | {counts('tokens_proxy')} |")
    lines += ["", "已核验正文、单元格内容或词序保留。表格两组均扁平化同样数目的行和一个分隔行，列数不同。"
              "语义可恢复性、实际切分强度、模型上下文、各组输入曝光及运行均另有验收。"]
    md(work / "13_文档退化实验设计与样本清单.md", "\n".join(lines), frozen=True)
    return samples


def prepare(work):
    batch = frozen_batch(work)
    families = FamilyRegistry(LAB)
    require(resolve_upstream(LAB) == UPSTREAM, "Unexpected Anything2Skill checkout")
    samples = {r["task_id"]: r for r in degradation(work)}
    put(work / "configs/environment.json", {"upstream_path": str(UPSTREAM)}, frozen=True)
    source_manifests = {}
    for task in batch["tasks"]:
        for item in task["sources"]:
            p = Path(item["file"])
            origin = within(LAB, item["manifest"])
            require(digest(origin) == item["manifest_sha256"] and digest(p) == item["sha256"], "Source input drift")
            write(within(work, item["path"]), p.read_bytes(), frozen=True)
            write(within(work, item["manifest"]), origin.read_bytes(), frozen=True)
            source_manifests[item["source_id"]] = item["manifest"]
    put(work / "data/catalog.json", {"schema_version": 1, "datasets": [{
        "dataset_id": "skillgenbench", "description": "B2 frozen source-only subset",
        "source_manifests": sorted(source_manifests.values())}]}, frozen=True)

    for path in (LAB / "src/degradation_lab").glob("*.py"):
        write(work / "src/degradation_lab" / path.name, path.read_bytes(), frozen=True)
    configs = {}
    for task in batch["tasks"]:
        case_id = native_case(task)
        base = work / "cases" / case_id
        local = base / "runtime"
        resolution = families.resolve(task["sources"], task_key=task["task_key"])
        require(resolution["primary_family_id"] == task["family_id"], f"Family mismatch {case_id}")
        cfg = read(BASE_CONFIG)
        cfg.update(max_http_calls=REQUESTS, max_observed_total_tokens=OBSERVED_TOKENS)
        pipeline = cfg["pipeline"]
        for prop in ("family_name", "profile_id", "skill_taxonomy_path"):
            pipeline.pop(prop, None)
        pipeline.update(domain_type=task["collection"].removeprefix("clbench_"), max_documents=len(task["sources"]))
        cfg["configuration_note"] = "B2 source-only, frozen instructions and verifier inaccessible to extract_from_doc."
        if not local.exists():
            families.runtime(cfg, resolution, local)
        config_path = local / "generation_config.json"
        config = read(config_path)
        verdict = families.check_runtime(config, resolution, base=families.upstream()(domain_type=pipeline["domain_type"]))
        require(config["pipeline"].get("extract_retries") == cfg["pipeline"]["extract_retries"] and
                config["llm"] == cfg["llm"] and config["llm"].get("transport_retries", 0) == 0, "Provider config drift")
        configs[case_id] = {"generation_config": ref(config_path), "taxonomy": ref(local / "taxonomy.yaml"),
                            "family_id": task["family_id"], "profile_id": config["pipeline"]["profile_id"],
                            "validation": verdict}
        put(base / "case.json", {"schema_version": 1, "case_id": case_id, "dataset_id": "skillgenbench",
                                "title": "B2 source-only " + case_id, "source_ids": [s["source_id"] for s in task["sources"]],
                                "generation_config": config_path.relative_to(work).as_posix(), "pipeline_overrides": {}}, frozen=True)
        put(base / "rules.json", {"schema_version": 1, "case_id": case_id, "classification": "CUSTOM_TEST_DATA",
                                "provenance": {}, "rules": [{"rule_id": "source-provenance", "text": "Source snapshot check.",
                                    "source_evidence": [{"source_id": s["source_id"], "lines": [1]} for s in task["sources"]],
                                    "rule_type": "source_integrity", "annotation_status": "pending"}]}, frozen=True)
        conditions = []
        for version in task["generation_runs"]:
            condition = CONDITIONS[version]
            index = base / "inputs" / (condition + ".json")
            inputs = []
            for i, s in enumerate(task["sources"], 1):
                source = work / s["path"]
                if version != "D0" and s["source_id"] == task["review"]["source_id"]:
                    source = checked(samples[task["task_id"]]["versions"][version]["file"])
                inputs.append({"input_id": f"input{i:03}", "source_id": s["source_id"], "source_sha256": s["sha256"],
                               "path": source.relative_to(work).as_posix(), "sha256": digest(source)})
            put(index, {"schema_version": 1, "case_id": case_id, "condition_id": condition, "inputs": inputs}, frozen=True)
            conditions.append({"condition_id": condition, "kind": "clean" if version == "D0" else "degraded",
                               "input_manifest": index.relative_to(work).as_posix(),
                               "operator": None if version == "D0" else task["review"]["pilot"]["operator"], "parameters": {}})
        put(base / "conditions.json", {"schema_version": 1, "case_id": case_id, "conditions": conditions}, frozen=True)
    return prepare_runs(work, batch, configs)


def prepare_runs(work, batch, configs):
    runner = ExperimentRunner(work)
    require(str(UPSTREAM) in sys.path, "Official loader import not initialized")
    from AutoSkill4Doc.document.file_loader import load_file_units
    from AutoSkill4Doc.ingest import parse_sections_from_text
    from degradation_lab.artifacts import resolve_run
    rows = {}
    for task in batch["tasks"]:
        case_id = native_case(task)
        for version in task["generation_runs"]:
            target = run_dir(work, task, version)
            run_id = target.name
            if not target.exists():
                runner.prepare(case_id, CONDITIONS[version], run_id)
            else:
                require(resolve_run(work, run_id)[1] == target, "A partial preparation needs manual inspection")
            wrapper = target / "wrapper_snapshot/degradation_lab"
            for path in (LAB / "src/degradation_lab").glob("*.py"):
                write(wrapper / path.name, path.read_bytes(), frozen=True)
            wrapper_index = put(target / "wrapper_b2_verified.json",
                                {p.name: digest(p) for p in sorted(wrapper.glob("*.py"))}, frozen=True)
            files = read(target / "input_manifest.json")["inputs"]
            units, _ = load_file_units(str(target / "inputs"), max_files=len(files))
            require(len(units) == len(files) and all(u["text"].strip() for u in units), f"Official loader skipped documents: {run_id}")
            by_path = {Path(u["source_file"]).resolve(): u for u in units}
            metrics = []
            for s in files:
                p = within(target, s["path"])
                require(digest(p) == s["sha256"] and p in by_path, f"Input bytes or loader identity mismatch {p}")
                unit = by_path[p]
                parsed_text = unit["text"]
                expected = source_text(p.read_bytes())
                require(parsed_text.strip().lstrip("\ufeff") == expected.strip(), f"Official parser transformed source {p}")
                sections = parse_sections_from_text(parsed_text, default_title=unit.get("title", ""))
                metrics.append({"source_id": s["source_id"], "file": ref(p), "sections_rule_only": len(sections),
                                **text_metrics(p.read_bytes())})
            plan = {"batch_id": batch["batch_id"], "case_id": case_id, "run_id": run_id, "version": version,
                    "task_id": task["task_id"], "fresh_bank": True, "input_manifest": ref(target / "input_manifest.json"),
                    "input_files": metrics, "config": ref(target / "config.json"),
                    "profile": configs[case_id], "code_inventory": ref(target / "upstream_before.json"),
                    "wrapper_inventory": ref(wrapper_index),
                    "library_check": "OFFICIAL_FILE_LOADER_AND_RULE_ONLY_SECTION_PARSE"}
            if not (target / "bank_build.json").exists():
                put(target / "bank_build.json", plan, frozen=True)
            put(target / "bank_build.v2.json", plan, frozen=True)
            rows[run_id] = plan
    contract = {
        "batch_id": batch["batch_id"], "cohort": ref(work / MANIFEST), "b1_reference_config": ref(BASE_CONFIG),
        "purpose": "CLEAN AND PRESPECIFIED DEGRADED SOURCE-ONLY GENERATION",
        "provider": "deepseek-flash", "endpoint": "https://api.deepseek.com/v1/chat/completions",
        "data_scope": ["frozen source document content", "official Anything2Skill prompts",
                       "classified domain and Family labels", "within-run derived intermediate text"],
        "requests_per_run": REQUESTS, "observed_total_tokens_per_run": OBSERVED_TOKENS,
        "completion_cap_per_request": MAX_OUTPUT, "per_run_modeled_usd_ceiling": MODEL_USD_CEILING,
        "transport_retries": 0, "official_extract_retries": 1,
        "stages": {"clean": len(batch["tasks"]), "degraded": len(rows) - len(batch["tasks"])},
        "code": {p.name: ref(p) for p in (Path(__file__), Path(__file__).with_name("common.py"))}, "runs": rows,
    }
    contract["pricing_confirmation"] = "NO_PRICE_GATE_ACTUAL_BILLING_IF_AVAILABLE"
    if (work / RUN_RECOVERY).is_file():
        contract["pretransport_recovery"] = ref(work / RUN_RECOVERY)
    put(work / CONTRACT, contract, frozen=True)
    return contract


def grant(work, phase, contract_file):
    path = work / ("authorizations/generation.json" if phase in ("clean", "degraded") else "authorizations/downstream.json")
    require(path.is_file(), f"NOT_RUN: signed authorization missing for {phase}")
    permission = read(path)
    require(permission["status"] == "HUMAN_APPROVED" and phase in permission["phases"] and
            permission["contract_sha256"] == digest(contract_file), "Authorization phase or contract differs")
    proof = checked(permission["user_message"]).read_text(encoding="utf-8-sig")
    require(permission["contract_sha256"] in proof and phase in proof, "Authorization proof does not bind the phase and contract")
    return permission


def prewire(target, contract, send, client, *, payload, stream):
    number = len(list((target / "wire").glob("*.json"))) + 1
    require(number <= contract["requests_per_run"], "B2 request budget exhausted")
    require(not stream and client._build_url() == contract["endpoint"] and
            payload.get("model") == contract["provider"] and
            0 < payload.get("max_tokens", 0) <= contract["completion_cap_per_request"], "B2 model, route or output limit changed")
    reservation = target / "wire" / f"{number:04}.json"
    put(reservation, {"state": "RESERVED", "time": stamp(),
                      "endpoint": contract["endpoint"], "model": payload["model"]}, frozen=True)
    raw = send(client, payload=payload, stream=stream)
    result = json.loads(raw)
    usage = result.get("usage", {})
    reasons = [c.get("finish_reason") for c in result.get("choices", [])]
    put(target / "wire-usage" / reservation.name, {"usage": usage, "model": result.get("model"),
        "finish_reasons": reasons, "time": stamp()}, frozen=True)
    require(result.get("model") == contract["provider"], "B2 returned model identity changed")
    require(type(usage.get("total_tokens")) is int and usage["total_tokens"] > 0, "B2 accounting unavailable")
    return raw


def validate_prepared(target, plan):
    for item in plan["input_files"]:
        checked(item["file"])
    for item in (plan["config"], plan["input_manifest"], plan["profile"]["taxonomy"],
                 plan["profile"]["generation_config"], plan["code_inventory"], plan["wrapper_inventory"]):
        checked(item)
    require(inventory(target / "inputs") == {Path(s["file"]["path"]).relative_to(target / "inputs").as_posix():
                                            s["file"]["sha256"] for s in plan["input_files"]}, "Extra generation file")
    require(read(target / "upstream_before.json") == upstream_inventory(UPSTREAM) and
            read(checked(plan["wrapper_inventory"])) == {p.name: digest(p) for p in (LAB / "src/degradation_lab").glob("*.py")} and
            read(checked(plan["wrapper_inventory"])) == {p.name: digest(p) for p in (target / "wrapper_snapshot/degradation_lab").glob("*.py")},
            "Generation code changed")
    require(Path(read(target / "environment.json")["upstream_path"]).resolve() == UPSTREAM, "Different upstream checkout")


def controller_sources(work, expected):
    """Archive live controller bytes; the existing grant binds the unchanged experiment scope."""
    recorded = {}
    for name, old in expected.items():
        path = Path(old["path"])
        require(path == Path(__file__).with_name(name), "Generation controller path changed")
        archived = work / "evidence/generation_controllers" / old["sha256"] / name
        require(digest(path) == old["sha256"] or
                (archived.is_file() and digest(archived) == old["sha256"]), "Original controller evidence changed")
        data = path.read_bytes()
        snap = work / "evidence/generation_controllers" / digest(path) / name
        write(snap, data, frozen=True)
        recorded[name] = ref(snap)
    return recorded


class GenerationEvidenceError(ValueError):
    """A completed run has insufficient evidence for the task's original bank."""


def freeze(work, task, version):
    from degradation_lab.artifacts import export_run
    from downstream_eval.integration import skill_install
    from downstream_eval.integration.skill_freeze import freeze_generation
    target = run_dir(work, task, version)
    run_id = target.name
    output = work / "banks" / run_id / "A"
    export = work / "evidence/stages" / run_id
    if not (export / "verification.json").exists():
        export_run(work, run_id, export)
    verified = read(export / "verification.json")
    must = ("original_source_hashes", "input_hashes", "saved_artifact_hashes", "canonical_program_skills",
            "registered_spec_consistency", "final_bodies_preserved")
    integrity_errors = [key for key in must if not verified["checks"].get(key)]
    if integrity_errors:
        raise GenerationEvidenceError(f"Original bank cannot be verified: {', '.join(integrity_errors)}")
    # Incomplete intermediate provenance belongs in the study results. A verified
    # final bank and its source provenance can still be sealed for semantic review.
    calls = read(target / "model_calls.json")
    truncated = [c["number"] for c in calls if "length" in c.get("finish_reasons", [])]
    if not (output / "skill_freeze.json").exists():
        output.parent.mkdir(parents=True, exist_ok=True)
        parser = skill_install.official_probe_class(LAB)
        with TemporaryDirectory(prefix=".freeze-", dir=output.parent) as temp:
            staging = Path(temp)
            with patch.object(skill_install, "official_probe_class", return_value=parser):
                freeze_generation(work, run_id, staging, case_id=native_case(task), condition=CONDITIONS[version])
            for name in inventory(staging):
                if name != "skill_freeze.json":
                    write(output / name, (staging / name).read_bytes(), frozen=True)
            write(output / "skill_freeze.json", (staging / "skill_freeze.json").read_bytes(), frozen=True)
    seal = {"run_id": run_id, "generation": ref(target / "artifact_manifest.json"),
            "verification": ref(export / "verification.json"), "files": inventory(output),
            "truncated_model_calls": truncated}
    put(output.parent / "original_seal.json", seal, frozen=True)
    return seal


def generate(work, phase, *, cases=None):
    contract_file = work / CONTRACT
    contract = read(contract_file)
    gt = grant(work, phase, contract_file)
    recovery = contract.get("pretransport_recovery")
    require(bool(recovery) == (work / RUN_RECOVERY).is_file(), "Unexpected generation recovery map")
    if recovery:
        require(checked(recovery) == work / RUN_RECOVERY, "Generation recovery mapping moved")
    require(checked(contract["cohort"]) == work / MANIFEST, "Cohort moved")
    controllers = controller_sources(work, contract["code"])
    versions = ("D0",) if phase == "clean" else ("D1", "D2")
    selected = [(t, v) for t in frozen_batch(work)["tasks"] for v in versions if v in t["generation_runs"]]
    require(gt["max_requests"][phase] == len(selected) * contract["requests_per_run"] and
            gt["cohort_sha256"] == digest(work / MANIFEST), "Explicit B2 scope and request ceiling required")
    if cases is not None:
        case_ids = set(cases)
        require(case_ids and case_ids <= {t["case_id"] for t, _ in selected}, "Generation subset is outside the approved phase")
        selected = [(task, v) for task, v in selected if task["case_id"] in case_ids]
    require(os.environ.get("DEEPSEEK_API_KEY"), "Configured DeepSeek credential absent")
    from degradation_lab.adapter import execute
    if str(UPSTREAM) not in sys.path:
        sys.path.insert(0, str(UPSTREAM))
    from degradation_lab.provider_adapter import ConfiguredOpenAIChatLLM
    send = ConfiguredOpenAIChatLLM._post_json
    output = {}
    for task, version in selected:
        target = run_dir(work, task, version)
        state = read(target / "status.json")["state"]
        if state == "COMPLETED":
            output[target.name] = collect_generation(work, task, version, target)
            continue
        if state == "FAILED" and no_generated_skills(target):
            output[target.name] = {"status": "NO_GENERATED_SKILLS", "run": str(target)}
            continue
        if state == "RUNNING":
            output[target.name] = {"status": "STARTED_AWAITING_EVIDENCE", "run": str(target)}
            continue
        if state == "FAILED":
            issue = network_outcome(target)
            if issue:
                output[target.name] = record_network_outcome(work, target, issue)
                continue
        require(state == "PREPARED" and not (target / "wire").exists() and not (target / "authorization.json").exists(),
                f"Previous attempt requires reconciliation: {target.name}")
        validate_prepared(target, contract["runs"][target.name])
        require(not any((target / "SkillBank").iterdir()), "Source-local SkillBank was populated before authorization")
        def guard(client, *, payload, stream):
            return prewire(target, contract, send, client, payload=payload, stream=stream)
        console = work / "logs/generation" / (target.name + ".log")
        console.parent.mkdir(parents=True, exist_ok=True)
        # An exclusive log claim precedes activation and any paid call.
        with console.open("x", encoding="utf-8") as log, \
                redirect_stdout(log), patch.object(ConfiguredOpenAIChatLLM, "_post_json", guard):
            put(target / "authorization.json", {"phase": phase, "request": ref(contract_file), "proof": gt["user_message"],
                "run_id": target.name, "controller": controllers, "opened_at": stamp(), "controller_pid": os.getpid()}, frozen=True)
            status = execute(target)
        if status != 0:
            issue = network_outcome(target)
            if issue:
                output[target.name] = record_network_outcome(work, target, issue)
                continue
            require(no_generated_skills(target), f"Generation halted, inspect {target.name}")
            output[target.name] = {"status": "NO_GENERATED_SKILLS", "run": str(target)}
            continue
        output[target.name] = collect_generation(work, task, version, target)
    return output


def network_outcome(target):
    calls_path = target / "model_calls.json"
    if not calls_path.is_file():
        return None
    calls = read(calls_path)
    if not calls:
        return None
    last = calls[-1]
    kinds = {"TimeoutError", "ConnectionResetError", "RemoteDisconnected"}
    gateway_timeout = (last.get("error") or "").startswith("OpenAI-compatible HTTP 522:")
    transport_interrupted = bool({last.get("exception_type"), last.get("reason_type")} & kinds)
    if last["success"] or not (transport_interrupted or gateway_timeout):
        return None
    number = last["number"]
    reservation = target / "wire" / f"{number:04d}.json"
    response = target / "wire-usage" / reservation.name
    if not reservation.is_file() or response.is_file():
        return None
    issue = {"attempt": number, "exception_type": last["exception_type"],
             "error": last.get("error"), "reservation": ref(reservation),
             "event": ref(target / "http" / f"{number:03d}" / "event.json")}
    if gateway_timeout:
        issue["gateway_http_status"] = 522
    return issue


def record_network_outcome(work, target, issue):
    result = {"status": "NETWORK_RESPONSE_UNKNOWN", "retry_permitted": False, "run": str(target),
              "artifact_manifest": ref(target / "artifact_manifest.json"), **issue}
    put(work / "evidence/generation_issues" / (target.name + ".json"), result, frozen=True)
    return result


def no_generated_skills(target):
    result_file = target / "official_result.json"
    if not result_file.is_file():
        return False
    result = read(result_file)
    execution = read(target / "execution.json")
    return (result.get("status") == "completed" and not result.get("errors")
            and result.get("total_skill_specs") == 0
            and execution["http_attempts"] == execution["http_successes"]
            == len(list((target / "wire-usage").glob("*.json"))))


def collect_generation(work, task, version, target):
    try:
        return freeze(work, task, version)
    except GenerationEvidenceError as error:
        outcome = {"status": "INCOMPLETE_GENERATION_EVIDENCE", "error": str(error),
                   "source_run": str(target), "artifact_manifest": ref(target / "artifact_manifest.json")}
        put(work / "evidence/generation_issues" / (target.name + ".json"), outcome, frozen=True)
        return outcome
