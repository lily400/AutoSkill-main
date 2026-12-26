"""Run inside the B2-only Linux controller with the verified Skill-use-v1 overlay."""
from datetime import datetime, timezone
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path, PureWindowsPath
import subprocess
import sys
from contextlib import ExitStack
from unittest.mock import patch

from common import MANIFEST, active_run_id, digest, frozen_batch, put, read, require, within, write
from downstream import ENDPOINT, SCOPE, authorized_release
import beautifulsoup_oracle
import file_oracle
import pydantic_oracle

from degradation_lab.io import inventory
from downstream_eval.integration.request_budget import BudgetStop, Ledger
from downstream_eval.integration.skill_use import normalize, strict_json
from downstream_eval.scoring.results import completion_state
from downstream_eval.sgb import controlled_provision, runner, skill_use
from downstream_eval.sgb.corrected_skill.contract import metadata
from downstream_eval.sgb.corrected_skill.readonly import overlay
from downstream_eval.sgb.scrapy024 import body_exposure
from downstream_eval.sgb.task_adapters.audited import fla
from downstream_eval.sgb.task_adapters.audited.common import native_trial
from harbor.models.trial.config import TrialConfig

PUBLIC_NOTE = (
    "The working directory is /workspace. Use the public task specification and the assigned context. "
    "Write the final submission to /workspace/agent_output.py. The verifier runs separately after submission."
)
SOURCE = Path("/opt/sgb-pinned")
SUFFIX = {"D0": "clean", "D1": "d1", "D2": "d2"}
CODE_SCORERS = set(file_oracle.FILE_TASKS) | {pydantic_oracle.TASK_ID, beautifulsoup_oracle.TASK_ID}


def ordered(path, obj):
    return write(path, (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode(), frozen=True)


def proof_check(work):
    lock = read(work / "evidence/runtime_overlay.v2.json")
    for name, expected in lock["files"].items():
        require(digest(within(work, name)) == expected, f"Changed native overlay: {name}")
    sdk = read(work / "evidence/native_sdk.json")
    for pkg, expected in sdk["dependencies"].items():
        dist = importlib.metadata.distribution(pkg)
        require(dist.version == expected["version"], f"SDK version changed: {pkg}")
        for filename in ("METADATA", "RECORD"):
            require(dist.read_text(filename) is not None and digest(Path(dist._path) / filename) == expected[filename],
                    f"SDK distribution changed: {pkg}")
    for p, expected in sdk["files"].items():
        require(digest(Path(p)) == expected, f"SDK source differs: {p}")
    import harbor
    source = Path(next(iter(harbor.__path__)))
    for p, expected in read(work / "evidence/harbor_source.json").items():
        require(digest(within(source, p)) == expected, f"Harbor source differs: {p}")
    return lock


def source_release(task):
    original = PureWindowsPath(task["official_task_path"])
    offset = original.parts.index("skill_evaluation")
    return SOURCE.joinpath(*original.parts[offset:])


def records(work, task, version):
    run_id = active_run_id(work, task, version)
    case = "case" + task["case_id"].removeprefix("caseb") + "_b2"
    run = work / "runs" / case / SUFFIX[version] / run_id
    a = work / "banks" / run_id / "A"
    seal = a.parent / "original_seal.json"
    require(seal.is_file(), "Original SkillBank is absent")
    info = read(seal)
    require(info["run_id"] == run_id and digest(run / "artifact_manifest.json") == info["generation"]["sha256"] and
            inventory(a) == info["files"], "A generation or bank changed")
    require(read(run / "status.json")["state"] == "COMPLETED" and read(run / "invocation.json")["real_generation"] is True,
            "An admitted official generation is required")
    require(read(run / "authorization.json")["run_id"] == run_id, "Source generation authorization differs")
    staged_inputs = read(run / "input_manifest.json")["inputs"]
    require({item["source_id"] for item in staged_inputs} == {s["source_id"] for s in task["sources"]},
            "Source input list differs")
    for item in staged_inputs:
        require(digest(within(run, item["path"])) == item["sha256"], "Source snapshot changed after generation")
    return run, a, seal


def oracle_assets(work, task, prerequisite, *, evidence_required=True):
    """Only called after the original and, where applicable, repaired bank are sealed."""
    tid = task["task_id"]
    admission = work / "verification" / (tid + ".json")
    if evidence_required and not admission.is_file():
        return None
    spec = read(admission) if admission.is_file() else {}
    if evidence_required:
        require(spec.get("independent_review") is True and spec.get("answer_leakage") == "PASS"
                and spec.get("positive_and_negative_oracle") == "PASS"
                and spec.get("prerequisite_sha256") == digest(prerequisite)
                and spec.get("reviewer") and spec.get("coverage"), "Review and Oracle calibration must bind the finalized treatment")
        for item in spec["evidence"]:
            require(digest(within(work, item["path"])) == item["sha256"], "Review evidence changed")
    original = source_release(task)
    bundle_path = original / "tests/testcases.json"
    expected = read(work / "evidence/oracle_asset_hashes.json")[tid]
    raw = {name: (original / "tests" / name).read_bytes() for name in expected}
    current = {name: sha256(data).hexdigest() for name, data in raw.items()}
    require(current == expected and "eval.py" in current, "Pinned Oracle bytes changed")
    if evidence_required:
        standard = f"verification/{tid}-calibration/receipt.json"
        calibration = within(work, spec.get("calibration_path", standard))
        baseline = read(calibration)
        require(spec["oracle_sha256"] == current and spec["calibration_sha256"] == digest(calibration)
                and baseline["status"] == "PASS" and baseline["prerequisite_sha256"] == digest(prerequisite)
                and baseline["oracle_files"] == current, "Calibration or Oracle hash not bound by review")
    target = work / "tasks/scoring" / tid
    if tid == pydantic_oracle.TASK_ID:
        adapter = Path(pydantic_oracle.__file__)
        target = target.with_name(tid + "-" + digest(adapter)[:10])
    for name, data in raw.items():
        write(target / "oracle" / name, data, frozen=True)
    files = {"oracle/" + k: v for k, v in current.items()}
    score_image = read(work / SCOPE)["oracle_image"]
    if tid in file_oracle.FILE_TASKS:
        score_image = read(work / "evidence/b2_code_scorer_runtime.json")["scorer_image_id"]
        published_files = read(SOURCE / "snapshot_manifest.json")["files"]
        for name in file_oracle.FILE_TASKS[tid][1]:
            public = original / "context/input" / name
            data = public.read_bytes()
            expected_hash = published_files[public.relative_to(SOURCE).as_posix()]
            require(sha256(data).hexdigest() == expected_hash, f"Published input changed: {name}")
            write(target / "input" / name, data, frozen=True)
            files[f"input/{name}"] = expected_hash
        adapter = Path(file_oracle.__file__)
        worker = target / "runtime/file_oracle.py"
        if not worker.is_file():
            write(worker, adapter.read_bytes(), frozen=True)
        files["runtime/file_oracle.py"] = digest(worker)
    if tid == beautifulsoup_oracle.TASK_ID:
        adapter = Path(beautifulsoup_oracle.__file__)
        score_image = read(work / "evidence/b2_code_scorer_runtime.json")["scorer_image_id"]
        write(target / "runtime/beautifulsoup_oracle.py", adapter.read_bytes(), frozen=True)
        files["runtime/beautifulsoup_oracle.py"] = digest(adapter)
    if tid == pydantic_oracle.TASK_ID:
        adapter = Path(pydantic_oracle.__file__)
        score_image = pydantic_oracle.IMAGE
        write(target / "runtime/pydantic_oracle.py", adapter.read_bytes(), frozen=True)
        files["runtime/pydantic_oracle.py"] = digest(adapter)
    put(target / "source_manifest.json", {"files": files}, frozen=True)
    put(target / "runtime.lock.json", {"scorer_image_id": score_image}, frozen=True)
    if tid in file_oracle.FILE_TASKS:
        return target, 3, ""
    if tid == pydantic_oracle.TASK_ID:
        return target, pydantic_oracle.COUNT, ""
    if tid == beautifulsoup_oracle.TASK_ID:
        return target, beautifulsoup_oracle.COUNT, ""
    bundle = read(bundle_path)
    require(bundle.get("test_cases") and all("input" in f for f in bundle["test_cases"]), "Unsupported released JSON bundle")
    keys = [json.dumps(case["input"], sort_keys=True) for case in bundle["test_cases"]]
    require(len(keys) == len(set(keys)), "Duplicate inputs require a distinct observation adapter")
    return target, len(keys), bundle.get("setup_code", "")


def public_task(work, task, prereg):
    tid = task["task_id"]
    root = work / "tasks/public" / tid
    att = prereg["tasks"][tid]
    require(digest(root / "instruction.md") == att["public_instruction_sha256"], "Public task changed")
    require(digest(source_release(task) / "task.toml") == att["official_descriptor"]["sha256"], "Original task descriptor changed")
    runtime = f'''schema_version = "1.4"
artifacts = [{{source = "/workspace/agent_output.py", destination = "workspace/agent_output.py"}}]

[metadata]
task_id = "{tid}"
task_version = 1

[agent]
timeout_sec = 300

[environment]
docker_image = "{prereg['agent_image']}"
build_timeout_sec = 600
cpus = 1
memory_mb = 256
workdir = "/workspace"
network_mode = "no-network"

[verifier]
environment_mode = "separate"
timeout_sec = 60

[verifier.environment]
network_mode = "no-network"
workdir = "/oracle"
'''
    write(root / "task.toml", runtime.encode(), frozen=True)
    write(root / "runtime-note.md", (PUBLIC_NOTE + "\n").encode(), frozen=True)
    return root


def skill_scope(work, run_id, banks, instruction, model, limit, token_counter):
    """Use the whole bank when it fits. Otherwise retain shared source-reviewed Skills."""
    arms = {mode: treatment / "skills" for mode, treatment in banks.items() if treatment is not None}
    require(arms, "An original Skill arm is required")
    folders = set(p.name for p in next(iter(arms.values())).iterdir())
    require(folders and all({p.name for p in root.iterdir()} == folders for root in arms.values()),
            "Skill identity sets differ before context selection")
    bodies = {mode: {sid: "\n".join(path.read_text(encoding="utf-8") for path in sorted((root / sid).rglob("*"))
                                    if path.is_file()) for sid in folders}
              for mode, root in arms.items()}

    def fits(chosen):
        return all(token_counter(model=model, text=instruction + "\n".join(values[sid] for sid in sorted(chosen))) + 2048 < limit
                   for values in bodies.values())

    if fits(folders):
        return folders, "full"
    reviewed = read(work / "evidence/semantic_audit.json")["judgments"]
    ordered = dict.fromkeys(sid for judgment in reviewed if judgment["run_id"] == run_id
                            for sid in judgment["stages"]["final"].get("ids", []) if sid in folders)
    edited = set()
    if "ImprovedSkill" in arms:
        repair = read(arms["ImprovedSkill"].parent / "repair_seal.json")
        edited = {patch["skill_id"] for patch in repair["patches"]}
    require(edited <= folders and fits(edited), "Joint-repair Skills exceed the shared context cap")
    chosen = set(edited)
    for sid in ordered:
        if fits(chosen | {sid}):
            chosen.add(sid)
    require(chosen, "No source-reviewed Skill package fits the context cap")
    return chosen, "same_source_reviewed_subset"


def project(work, output, task, condition, scope, plan, oracle, treatments, generation, *,
            pair_seeds=None, selection_mode=None):
    """Materialize existing runner configuration and the exact hashes used by the ledger."""
    from litellm import token_counter

    tid = task["task_id"]
    path = public_task(work, task, plan)
    run, a, original_seal = generation
    variant = read(run / "bank_build.v2.json")["version"]
    ad_file = work / "verification" / (tid + ".json")
    output.mkdir(parents=True, exist_ok=True)
    budget = plan["budget"]
    order = list(condition)
    prefix = task["case_id"].removeprefix("case") + "-" + scope.lower() + "-"
    cfg = runner.ExecutionConfig(tid, path, output.name, run.name,
        f"{skill_use.PROTOCOL}/{tid}/{output.name}", skill_use.AGENT, prefix,
        condition, tuple(c for c in set(condition.values()) if c != "NoSkill"), ())
    origin = [original_seal, run / "authorization.json", run / "artifact_manifest.json", ad_file]
    origin += [r / "repair_seal.json" for r in treatments.values() if r and r.name == "B"]
    origin += [p for p in (work / "evidence/oracle_asset_hashes.json", work / "evidence/harbor_source.json",
               work / "verification" / (tid + "-calibration") / "receipt.json") if p.is_file()]
    origins = {p.relative_to(work).as_posix(): digest(p) for p in origin}
    fixed = read(work / "evidence/runtime_overlay.v2.json")["files"]
    frozen = dict(fixed)
    if scope == "cd":
        require(set(pair_seeds or {}) == set(condition) and set(treatments) == {"OriginalSkill", "ImprovedSkill"},
                "C/D full-bank seeds or treatment set")
    max_requests = budget["max_requests"]
    profile = {
        "experiment_id": output.name, "task_id": tid, "generator_run_id": run.name, "conditions": condition,
        "arms": sorted(set(condition.values())), "trial_order": order, "model": plan["model"], "budget": budget,
        "price_usd_per_million_tokens": {"input": 0.75, "cached_input": 0.075, "output": 4.50},
        "frozen_agent_image_id": plan["agent_image"], "approval_environment_variable": "B2_ALLOW_PAID",
        "protocol_id": skill_use.PROTOCOL,
        "supply_mode": skill_use.PROTOCOL if scope == "cd" else controlled_provision.MODE,
        "hard_http_budget": {"database": str(output / "budget.sqlite3"), "order": order, "per_arm_limit": max_requests,
                             "global_limit": max_requests * len(order)},
        **({"protocol_config": plan["protocol_config"]} if plan.get("protocol_config") else {}),
    }
    instruction = (path / "instruction.md").read_text(encoding="utf-8")
    if scope == "cd":
        selected = {p.name for p in (treatments["OriginalSkill"] / "skills").iterdir()}
        require(selected and selected == {p.name for p in (treatments["ImprovedSkill"] / "skills").iterdir()},
                "C/D bank identities differ")
        skill_context = "full_bank_autonomous"
    else:
        selected, skill_context = skill_scope(work, run.name, treatments, instruction, plan["model"]["name"],
                                              budget["max_input_tokens_per_request"], token_counter)
    ordered(output / "profile.json", profile)
    trials, schemas, docs = {}, {}, {}
    for label, mode in condition.items():
        stage = output / "staged" / mode
        stage.mkdir(parents=True, exist_ok=True)
        treatment = treatments[mode]
        if treatment is not None:
            for rel in inventory(treatment / "skills"):
                if Path(rel).parts[0] in selected:
                    write(stage / rel, (treatment / "skills" / rel).read_bytes(), frozen=True)
        files = inventory(stage)
        hashes = {"files": files}
        if mode == "NoSkill":
            for item in read(run / "input_manifest.json")["inputs"]:
                source = within(run, item["path"])
                rel = source.relative_to(work).as_posix()
                docs[rel] = item["sha256"]
            hashes["documents"] = docs
        if scope == "cd":
            from cd_transport import bank_metadata
            stage_metadata = bank_metadata(stage)
        else:
            stage_metadata = metadata(stage)
        if scope == "cd":
            raw_context = json.dumps(stage_metadata, ensure_ascii=False) + max(
                ((stage / p).read_text(encoding="utf-8") for p in files), key=len)
        else:
            raw_context = "\n".join((stage / p).read_text(encoding="utf-8") for p in files)
        if mode == "NoSkill":
            raw_context = "\n".join(within(work, p).read_text(encoding="utf-8") for p in docs)
        estimate = token_counter(model=plan["model"]["name"], text=raw_context + instruction)
        require(estimate + 2048 < budget["max_input_tokens_per_request"], f"Full context exceeds conservative preflight: {tid}/{scope}")
        snap = sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()
        manifest_path = output / "manifests" / (label + ".json")
        mount_path = output / "mounts" / (label + ".json")
        ordered(manifest_path, {"arm": label, "generator_run_id": run.name, "snapshot_id": snap, "generation_version": variant,
                               "staged_root": str(stage), "metadata": stage_metadata, "files": files, "dependencies": {}})
        ordered(mount_path, overlay(stage))
        raw = runner.trial_config(output, label, "paid", cfg)
        if scope == "cd":
            raw["agent"]["kwargs"]["llm_call_kwargs"]["seed"] = pair_seeds[label]
        raw["extra_instruction_paths"] = [str(path / "runtime-note.md")]
        raw["environment"]["extra_docker_compose"] = [str(work / "downstream_eval/integration/network-none.yaml")]
        value = TrialConfig.model_validate(skill_use.configure_trial(raw, stage, mount_path)).model_dump(mode="json", exclude_none=True)
        config_path = output / "configs" / (label + ".json")
        ordered(config_path, value)
        schemas[label] = value
        trials[label] = {"trial_id": value["trial_name"], "snapshot_id": snap,
                         "manifest_path": manifest_path.relative_to(work).as_posix(),
                         "config_path": config_path.relative_to(work).as_posix(),
                         "readonly_overlay": mount_path.relative_to(work).as_posix(),
                         "context_tokens_preflight": estimate,
                         "origin": {"run_id": run.name, "evidence": origins}}
        if scope == "cd":
            trials[label]["pair_seed"] = pair_seeds[label]
        for item in [manifest_path, mount_path, config_path, *(stage / p for p in files)]:
            frozen[item.relative_to(work).as_posix()] = digest(item)
    if len(set(condition.values())) == 2 and scope in ("ab", "cd"):
        left = set(inventory(output / "staged/OriginalSkill"))
        right = set(inventory(output / "staged/ImprovedSkill"))
        require(left == right and left, "A/B supplied files differ in scope")
    for p in (path, oracle[0]):
        frozen.update({(p / name).relative_to(work).as_posix(): h for name, h in inventory(p).items()})
    frozen.update(origins)
    frozen.update(docs)
    frozen.update({output.joinpath("profile.json").relative_to(work).as_posix(): digest(output / "profile.json"),
                   SCOPE: digest(work / SCOPE), MANIFEST: digest(work / MANIFEST)})
    document = {
        "protocol_id": skill_use.PROTOCOL, "experiment_id": output.name, "task_id": tid, "kind": scope, "version": variant,
        "trial_prefix": prefix, "generator_run_id": run.name, "task_path": path.relative_to(work).as_posix(),
        "conditions": condition, "order": order, "trials": trials, "budget": budget,
        "global_http_limit": budget["max_requests"] * len(order), "supply_mode": profile["supply_mode"],
        "provided_skill_ids": sorted(selected) if scope == "cd" else sorted(metadata(output / "staged/OriginalSkill")),
        "directdoc": docs, "oracle_path": oracle[0].relative_to(work).as_posix(), "expected_cases": oracle[1],
        "code_sha256": digest(Path(__file__)), "inputs": frozen, "data_scope": plan["data_scope"],
        "skill_context": skill_context,
        **({"protocol_config": plan["protocol_config"]} if plan.get("protocol_config") else {}),
        **({"expected_response_model": plan["expected_response_model"]} if plan.get("expected_response_model") else {}),
        **({"endpoint": plan["endpoint"]} if plan.get("endpoint") else {}),
    }
    if selection_mode is not None:
        from structured_selection import SELECTION_MODE
        require(scope == "cd" and selection_mode == SELECTION_MODE, "unapproved selection mode")
        document["selection_mode"] = selection_mode
    for path in (output / "staged" / c for c in set(condition.values())):
        require(not path.is_symlink(), "Readonly mount escape")
    skill_use.validate_configs(work, profile, schemas, document)
    return ordered(output / "skill_use_contract.json", document)


def compile_batch(work, task_id=None):
    plan = read(work / SCOPE)
    batch = frozen_batch(work)
    status = read(work / "09_联合修复知识清单与版本差异.json")
    qualifications = {x["task_id"]: x for x in status["task_status"]}
    coverage = read(work / "evidence/semantic_audit.json")["coverage"]
    releases, pending = [], {}
    for task in batch["tasks"]:
        tid = task["task_id"]
        if task_id and tid != task_id:
            continue
        row = qualifications[tid]
        group = row["qualification"]
        if task["adapter"] == "CODE_DOC_BRIDGE" and tid not in CODE_SCORERS:
            pending[tid] = "CODE_DOC_BRIDGE_REQUIRES_TASK_OBSERVATIONS"
            continue
        if group not in ("A", "B", "D"):
            pending[tid] = group
            continue
        try:
            gen = records(work, task, "D0")
            _, a, original_seal = gen
            b = a.parent / "B"
            repair_seal = b / "repair_seal.json"
            if group == "A":
                require(repair_seal.is_file(), "Joint repair must freeze before scorer admission")
                locked = read(repair_seal)
                require({"skills/" + p: h for p, h in inventory(b / "skills").items()} == locked["B_skill_files"]
                        and locked["A"]["sha256"] == digest(original_seal), "Repaired or original files changed")
            gate = repair_seal if group == "A" else original_seal
            oracle = oracle_assets(work, task, gate)
            require(oracle is not None, "Independent Oracle and leakage review pending")
            if group == "A":
                schedule = {label: "OriginalSkill" if label.endswith("A") else "ImprovedSkill" for label in task["paired_order"]}
                treatments = {"OriginalSkill": a, "ImprovedSkill": b}
                scope = "ab"
            else:
                schedule = {f"A{j:02}": "OriginalSkill" for j in range(1, 4)}
                treatments = {"OriginalSkill": a}
                scope = "baseline"
            pairs = [(scope, gen, schedule, treatments)]
            pilot = list(task["generation_runs"]) == ["D0", "D1", "D2"]
            if pilot:
                labels = ["DirectDoc", "Anything2Skill"] if task["paired_order"][0].endswith("A") else ["Anything2Skill", "DirectDoc"]
                for v in task["generation_runs"]:
                    if coverage[tid][v] != "REVIEWED":
                        continue
                    other = records(work, task, v)
                    treatments = {"OriginalSkill": other[1], "NoSkill": None}
                    pairs.append((v.lower(), other, {k: "NoSkill" if k == "DirectDoc" else "OriginalSkill" for k in labels}, treatments))
            for scope, origin, schedule, supply in pairs:
                output = work / "downstream_runs" / tid / (task["case_id"].removeprefix("case") + "-" + scope)
                path = output / "skill_use_contract.json"
                try:
                    if path.is_file():
                        old = read(path)
                        require(old["conditions"] == schedule and old["generator_run_id"] == origin[0].name
                                and all(digest(within(work, name)) == h for name, h in old["inputs"].items()),
                                "Previously compiled experiment inputs changed")
                    else:
                        path = project(work, output, task, schedule, scope, plan, oracle, supply, origin)
                    releases.append({"task_id": tid, "kind": scope, "path": path.relative_to(work).as_posix(),
                                     "sha256": digest(path), "requests": plan["budget"]["max_requests"] * len(schedule)})
                except (FileNotFoundError, ValueError, BudgetStop) as exc:
                    pending[f"{tid}/{scope}"] = str(exc)
        except (FileNotFoundError, ValueError, BudgetStop) as exc:
            pending[tid] = str(exc)
    index = {"batch_id": batch["batch_id"], "preregistration_sha256": digest(work / SCOPE),
             "releases": releases, "pending": pending, "total_requests": sum(x["requests"] for x in releases)}
    fingerprint = sha256(json.dumps(index, sort_keys=True).encode()).hexdigest()[:12]
    return put(work / "evidence" / f"downstream_release_{fingerprint}.json", index, frozen=True)


def scope_guard(plan, output, label, work):
    expected_model = plan.get("expected_response_model") or "gpt-5.4-mini-2026-03-17"
    if plan["kind"] == "cd":
        from cd_transport import guard_for_cd
        return guard_for_cd(plan["trials"][label]["pair_seed"], plan["budget"], plan["task_path"], work,
                            selection_mode=plan.get("selection_mode"), expected_model=expected_model)
    public = normalize((within(work, plan["task_path"]) / "instruction.md").read_text(encoding="utf-8")).strip()
    note = PUBLIC_NOTE
    direct = label == "DirectDoc"
    sources = []
    if direct:
        for i, (path, expected) in enumerate(plan["directdoc"].items(), 1):
            p = within(work, path)
            require(digest(p) == expected, "DirectDoc source changed")
            sources.append(f'<provided-document number="{i}">\n{normalize(p.read_text(encoding="utf-8"))}\n</provided-document>')

    class B2Guard(controlled_provision.ProvisionGuard):
        def instruction(self):
            if direct:
                self.context = "The complete reference documents below have been supplied for this task."
                self.index = ""
                self.state = "OBSERVED"
                self.emit("directdoc_provision", document_hashes=list(plan["directdoc"].values()))
                return self.context + "\n\n" + "\n".join(sources)
            return super().instruction()

        def before_wire(self, payload, raw):
            allowed = {"model", "temperature", "reasoning_effort", "max_completion_tokens", "stream", "messages"}
            if (not set(payload) <= allowed or payload.get("model") != expected_model
                    or payload.get("max_completion_tokens") != plan["budget"]["max_completion_tokens_per_request"]
                    or payload.get("temperature") != 0 or payload.get("reasoning_effort") != "none"):
                self.stop("B2_MODEL_OR_REQUEST_SHAPE")
            messages = payload.get("messages")
            if not messages or any(set(m) != {"role", "content"} or not isinstance(m["content"], str) for m in messages):
                self.stop("B2_REQUEST_SHAPE")
            if not self.request_number and (len(messages) != 1 or messages[0]["role"] != "user"):
                self.stop("B2_FIRST_REQUEST_HISTORY")
            texts = [normalize(m["content"]) for m in messages]
            combined = "\n".join(texts)
            approved = sources if direct else [x["frame"] for x in self.observations.values()]
            if (not approved or any(sum(t.count(frame) for t in texts) != 1 for frame in approved)
                    or combined.count("<provided-document " if direct else "<provided-skill ") != len(approved)):
                self.stop("B2_MISSING_OR_FOREIGN_TREATMENT")
            masked = combined
            for frame in approved:
                masked = masked.replace(frame, "<B2-approved-context>")
            if not all(s in masked for s in (public, note)):
                self.stop("B2_PUBLIC_CONTEXT_CHANGED")
            terms = (str(work), self.identity["trial_id"], self.identity["snapshot_id"], "ZHIZENGZENG_API_KEY",
                     "Authorization: Bearer", "testcases.json", "/var/run/docker.sock", "B2_ALLOW_PAID")
            key = os.environ.get("ZHIZENGZENG_API_KEY")
            if any(s in masked for s in terms) or (key and key in combined):
                self.stop("B2_PRIVATE_SCOPE")
            seen = getattr(self, "_b2_history", [])
            assistant = [m["content"] for m in messages if m["role"] == "assistant"]
            if assistant != seen:
                self.stop("B2_CROSS_TRIAL_OR_CHANGED_HISTORY")
            super().before_wire(payload, raw)
            self.emit("b2_approved_scope", trial_kind=plan["kind"], document_count=len(sources), frames=len(approved))

        def after_wire(self, status, raw):
            if 200 <= status < 300 and strict_json(raw).get("model") != expected_model:
                self.stop("B2_INCORRECT_MODEL_RESPONSE")
            super().after_wire(status, raw)
            self._b2_history = getattr(self, "_b2_history", []) + [self.wire_content]

    return B2Guard


def launch_batch(work, index_file=None, *, task_id=None):
    from downstream_eval.integration import skill_usage, skill_use_agent
    require(os.environ.get("B2_ALLOW_PAID") == "1" and os.environ.get("ZHIZENGZENG_API_KEY"),
            "Existing secure credential wrapper and approved paid mode required")
    index_file = within(work, index_file) if index_file else compile_batch(work, task_id=task_id)
    index = read(index_file)
    grant, proof = authorized_release(work, index)
    if not index["releases"]:
        print(f"No eligible B2 releases yet. Qualification details: {index_file}")
        return
    ready = []
    for release in index["releases"]:
        path = within(work, release["path"])
        plan = read(path)
        out = path.parent
        require(digest(path) == release["sha256"], "Compiled native contract changed")
        require(all(digest(within(work, p)) == h for p, h in plan["inputs"].items()), "Frozen downstream input changed")
        if (out / "completion_receipt.json").is_file():
            terminal = read(out / "completion_receipt.json")
            require(terminal["contract_sha256"] == release["sha256"] and terminal["halt"] is None
                    and terminal["result_sha256"] == digest(out / "batch_results.json"), "Prior completion changed")
            continue
        if (out / "task_stop.json").is_file():
            stop = read(out / "task_stop.json")
            require(stop["category"] == "SCORING_INFRASTRUCTURE" and stop["contract_sha256"] == release["sha256"]
                    and stop["ledger_sha256"] == digest(out / "budget.sqlite3"), "Recorded task stop changed")
            print(f"Skipping previously isolated scoring failure: {out.name}")
            continue
        if any((out / p).exists() for p in ("batch.started", "budget.sqlite3", "authorization.json", "trials")):
            print(f"Skipping active or uncertain prior experiment: {out}")
            continue
        if release["kind"] in ("ab", "baseline"):
            other = "baseline" if release["kind"] == "ab" else "ab"
            sibling = out.with_name(out.name.rsplit("-", 1)[0] + "-" + other)
            if any((sibling / p).exists() for p in ("batch.started", "budget.sqlite3", "authorization.json", "trials")):
                print(f"Skipping {out.name}: the alternate main scope already reserved this task's budget")
                continue
        ready.append((path, plan))
    controller_sources = {}
    for name in ("native_b2.py", "downstream.py", "common.py"):
        path = Path(__file__).with_name(name)
        snapshot = work / "evidence/native_controllers" / digest(path) / name
        write(snapshot, path.read_bytes(), frozen=True)
        controller_sources[snapshot.relative_to(work).as_posix()] = digest(snapshot)
    isolated_tasks = set()
    for contract, plan in ready:
        out = contract.parent
        if plan["task_id"] in isolated_tasks:
            continue
        profile = read(out / "profile.json")
        cfg = runner.ExecutionConfig(plan["task_id"], within(work, plan["task_path"]), out.name,
            plan["generator_run_id"], f"{skill_use.PROTOCOL}/{plan['task_id']}/{out.name}", skill_use.AGENT,
            plan["trial_prefix"], plan["conditions"], tuple(c for c in set(plan["conditions"].values()) if c != "NoSkill"), ())
        exact = skill_use.approval_request(contract)
        native_proof = ordered(out / "HUMAN_APPROVED.json", dict(exact, status="HUMAN_APPROVED"))
        grant_file = ordered(out / "authorization.json", dict(exact, status="AUTHORIZED", approval_evidence={
            "path": native_proof.relative_to(work).as_posix(), "sha256": digest(native_proof)}))
        inputs = dict(plan["inputs"], **controller_sources)
        inputs.update({p.relative_to(work).as_posix(): digest(p) for p in (contract, native_proof, grant_file, index_file, grant, proof)})
        ordered(out / "execution_manifest.json", inputs)
        ledger_policy = {
            "scope": cfg.budget_scope, "order": plan["order"], "budget": plan["budget"],
            "per_trial_limit": plan["budget"]["max_requests"],
            "global_limit": plan["global_http_limit"], "trials": {k: r["trial_id"] for k, r in plan["trials"].items()},
            "files": {str(within(work, p)): h for p, h in inputs.items()},
        }
        if plan.get("endpoint"):
            ledger_policy["endpoint"] = plan["endpoint"]
        if plan.get("expected_response_model"):
            ledger_policy["expected_response_model"] = plan["expected_response_model"]
        ledger = Ledger.create(out / "budget.sqlite3", ledger_policy)
        labels = {r["trial_id"]: key for key, r in plan["trials"].items()}

        def origin(root, value, tid, public_path):
            require(root == work and tid == plan["task_id"] and public_path == cfg.task_path
                    and value == next(iter(plan["trials"].values()))["origin"], "B2 origin binding")
            files = {str(within(root, p)): h for p, h in value["evidence"].items()}
            require(all(digest(p) == h for p, h in files.items()), "Generation/repair seal changed")
            return files

        async def run_trial(config):
            label = labels[config.trial_name]
            with ExitStack() as stack:
                stack.enter_context(patch.object(skill_use_agent, "SkillUseGuard", scope_guard(plan, out, label, work)))
                if plan["kind"] != "cd":
                    stack.enter_context(patch.object(skill_use_agent.SkillUseTerminus2, "_build_skills_section",
                                                     controlled_provision.validate_installation_without_index))
                trial, native = await native_trial(config)
            state = completion_state(native, plan["budget"]["max_requests"])
            exception = native.get("exception_info") or {}
            timed_out = exception.get("exception_type", exception.get("type")) == "AgentTimeoutError"
            require(not ledger.snapshot()["halt"] and (timed_out or not exception and
                    state["status"] in ("confirmed", "turn_limit_unconfirmed")),
                    "Native Trial failed its completion protocol")
            return trial, native

        oracle = within(work, plan["oracle_path"])
        def score(trial, output):
            candidate, binding = trial._scrapy041_export
            if candidate is None:
                require(binding in ("submission_missing", "invalid_submission"), "Unknown native submission origin")
                return {"infra_ok": True, "task_success": False, "status": "UNSCORED",
                        "failure_category": binding, "task_result": {}}
            result = score_candidate(candidate, output / "score", binding, oracle, plan["task_id"], plan["expected_cases"])
            if result.get("failure_category") == "candidate_timeout":
                return dict(result, infra_ok=True, status="UNSCORED")
            require(result["infra_ok"] and result["candidate_binding_verified"], "Original Oracle/transmission infrastructure failed")
            return dict(result, status="SCORED")

        original_usage = skill_usage.save_skill_usage

        def auxiliary(fn, fallback, *args):
            try:
                return fn(*args)
            except (OSError, ValueError, KeyError) as error:
                print(f"{out.name}: auxiliary report {fn.__name__} failed ({type(error).__name__})", file=sys.stderr)
                return fallback

        def usage(*args):
            return auxiliary(original_usage, {"status": "AUXILIARY_FAILED", "counts": {}, "behavioral_use": "UNKNOWN"}, *args)

        def exposure(*args):
            return auxiliary(body_exposure, {"status": "AUXILIARY_FAILED"}, *args)

        with patch.object(skill_use, "verify_origin", origin), patch.object(skill_usage, "save_skill_usage", usage):
            result = skill_use.execute(work, out, cfg, run_trial=run_trial, grade=score,
                                       exposure=exposure, task_success=lambda v: v["task_success"])
        state = ledger.snapshot()
        if result != 0 or state["halt"] or not all(r["state"] == "DONE" for r in state["arms"]):
            stopped = out / "batch_stop.json"
            cause = read(stopped) if stopped.is_file() else {}
            if (state["halt"] == "TRIAL_STOP_CONDITION" and cause.get("failed_stage") == "independent_oracle"
                    and all(a["state"] == "RESPONDED" and 200 <= (a["http_status"] or 0) < 300 for a in state["attempts"])):
                ordered(out / "task_stop.json", {"category": "SCORING_INFRASTRUCTURE",
                        "contract_sha256": digest(contract), "ledger_sha256": digest(out / "budget.sqlite3"),
                        "reason": cause.get("error_type"), "evidence": digest(stopped)})
                isolated_tasks.add(plan["task_id"])
                print(f"{out.name}: isolated a scoring failure with resolved request outcomes")
                continue
            raise RuntimeError(f"B2 stopped at {out.name}, inspect the existing ledger without retrying")
        ordered(out / "completion_receipt.json", {"contract_sha256": digest(contract),
                "result_sha256": digest(out / "batch_results.json"), "halt": state["halt"],
                "model_attempts": state["global_reserved_attempts"], "completed_at": datetime.now(timezone.utc).isoformat()})


def offline_smoke(work):
    from uuid import uuid4
    plan = read(work / SCOPE)
    root = work / "logs/native_smoke" / uuid4().hex[:10]
    task = root / "fixture"
    data = {"setup_code": "", "test_cases": [{"input": {"x": 2}, "expected": 4},
                                             {"input": {"x": 3}, "expected": 6}]}
    write(task / "oracle/eval.py", b"""import json
from pathlib import Path
import pytest

def load_bundle():
    return json.loads(Path(__file__).with_name('testcases.json').read_text())

def run_case(bundle, case):
    raise AssertionError('Expected independently produced observation')

@pytest.mark.parametrize('case', load_bundle()['test_cases'], ids=['two', 'three'])
def test_released_case(case):
    assert run_case(load_bundle(), case) == case['expected']
""")
    put(task / "oracle/testcases.json", data)
    put(task / "source_manifest.json", {"files": {"oracle/" + k: v for k, v in inventory(task / "oracle").items()}})
    put(task / "runtime.lock.json", {"scorer_image_id": plan["oracle_image"]})
    results = {}
    for name, source in {"positive": b"def solve(arg):\n    return arg['x'] * 2\n",
                         "negative": b"def solve(arg):\n    return arg['x'] + 2\n"}.items():
        candidate = write(root / name / "agent_output.py", source)
        result = fla.score(candidate, root / name / "score", expected_sha256=digest(candidate),
                           task=task, task_id="b2-synthetic", expected_tests=2, setup_code="")
        require(result["infra_ok"] and result["candidate_binding_verified"], f"Offline split Oracle failed: {root}")
        results[name] = result["task_result"]
    require(results["positive"]["passed"] == 2 and results["negative"]["failed"] == 1, "Oracle control sensitivity")

    write(root / "instruction.md", b"Implement the synthetic fixture.")
    guard_plan = {"task_path": root.relative_to(work).as_posix(), "kind": "ab", "budget": plan["budget"]}
    events = []
    skill = b"---\nname: Demo\n---\nFixture-only syntax.\n"
    h = sha256(skill).hexdigest()
    args = {"experiment_id": "B2-fixture", "trial_id": "b2-test-A", "snapshot_id": h}
    guard = scope_guard(guard_plan, root, "P01A", work)(args, {"uuid/SKILL.md": skill}, {"uuid": {}},
            {"uuid/SKILL.md": h}, event=lambda name, **d: events.append(d), authorize=lambda: None)
    context = guard.instruction()
    message = f"Implement the synthetic fixture.\n{PUBLIC_NOTE}\n{context}"
    payload = {"model": "gpt-5.4-mini-2026-03-17", "temperature": 0, "reasoning_effort": "none",
               "max_completion_tokens": 4096, "messages": [{"role": "user", "content": message}]}
    guard.before_wire(payload, json.dumps(payload).encode())
    response = {"model": payload["model"], "choices": [{"finish_reason": "stop", "message": {"role":"assistant",
        "content": json.dumps({"analysis":"", "plan":"", "commands":[], "task_complete": True})}}]}
    guard.after_wire(200, json.dumps(response).encode())
    require(guard.records["uuid"]["delivery_status"] == "FULL_DELIVERED", "Scope guard did not bind full exposure")
    guard.before_tools([])
    payload["messages"].append({"role":"assistant", "content":"foreign reply"})
    try:
        guard.before_wire(payload, json.dumps(payload).encode())
    except BudgetStop:
        require(events[-1]["reason"] == "B2_CROSS_TRIAL_OR_CHANGED_HISTORY", "Wrong refusal on foreign Trial history")
    else:
        raise ValueError("Scope guard allowed foreign history")

    doc_path = write(root / "d1.md", b"# Public fixture source\n")
    doc_plan = {**guard_plan, "kind": "d1", "directdoc": {doc_path.relative_to(work).as_posix(): digest(doc_path)}}
    direct = scope_guard(doc_plan, root, "DirectDoc", work)(args, {}, {}, {},
                  event=lambda name, **d: None, authorize=lambda: None)
    payload["messages"] = [{"role":"user", "content": f"Implement the synthetic fixture.\n{PUBLIC_NOTE}\n{direct.instruction()}"}]
    direct.before_wire(payload, json.dumps(payload).encode())
    direct.after_wire(200, json.dumps(response).encode())
    require(direct.state == "ACTION_READY", "DirectDoc full-frame gate did not pass")
    # Exercise the real TrialConfig compiler with only synthetic treatment assets.
    task_row = next(t for t in frozen_batch(work)["tasks"] if t["adapter"] == "JSON_BRIDGE")
    tid = task_row["task_id"]
    fixture_work = root / "contracts"
    public_name = f"tasks/public/{tid}/instruction.md"
    write(fixture_work / public_name, (work / public_name).read_bytes())
    for rel in (MANIFEST, SCOPE, "configs/sgb/clean_pair_protocol.json", "downstream_eval/integration/network-none.yaml"):
        write(fixture_work / rel, (work / rel).read_bytes())
    put(fixture_work / "evidence/runtime_overlay.v2.json", {"files": {}})
    put(fixture_work / "verification" / (tid + ".json"), {"fixture": True})
    seal = put(fixture_work / "fixture_original.json", {"fixture": True})
    mock_run = fixture_work / "run"
    put(mock_run / "bank_build.v2.json", {"version":"D0"})
    put(mock_run / "authorization.json", {"fixture": True})
    put(mock_run / "artifact_manifest.json", {"fixture": True})
    document = write(mock_run / "inputs/frozen.md", b"# Fixture only\n")
    put(mock_run / "input_manifest.json", {"inputs":[{"path":"inputs/frozen.md","sha256":digest(document)}]})
    mock_bank, mock_repair = fixture_work / "A", fixture_work / "B"
    for bank, value in ((mock_bank, "original"), (mock_repair, "repaired")):
        write(bank / "skills/uuid/SKILL.md", f'---\nname: "Demo"\ndescription: "Fixture."\n---\n{value}\n'.encode())
    put(mock_repair / "repair_seal.json", {"fixture": True})
    fixture_generation = (mock_run, mock_bank, seal)
    mock_oracle = fixture_work / "no_real_oracle_files"
    mock_oracle.mkdir()
    paired = project(fixture_work, fixture_work / "result-ab", task_row,
        {"P01A":"OriginalSkill","P01B":"ImprovedSkill"}, "ab", plan, (mock_oracle, 2, ""),
        {"OriginalSkill":mock_bank,"ImprovedSkill":mock_repair}, fixture_generation)
    direct_contract = project(fixture_work, fixture_work / "result-d0", task_row,
        {"DirectDoc":"NoSkill","Anything2Skill":"OriginalSkill"}, "d0", plan, (mock_oracle, 2, ""),
        {"OriginalSkill":mock_bank,"NoSkill":None}, fixture_generation)
    require(read(paired)["order"] == ["P01A", "P01B"] and len(read(direct_contract)["directdoc"]) == 1,
            "Frozen native Trial configuration mismatch")
    path = put(root / "receipt.json", {"semantic_evidence": False, "model_requests": 0, "network": "none",
        "scoring_controls": results, "raw_wire_fixtures": ["full Skill", "foreign history rejected", "full DirectDoc"],
        "native_protocol": skill_use.PROTOCOL, "native_installation": "SDK hash, package checks, AB and DirectDoc TrialConfig serialization",
        "task_runtime_ready": False}, frozen=True)
    print(path)


def score_candidate(candidate, output, binding, oracle, tid, count):
    if tid in file_oracle.FILE_TASKS:
        return file_oracle.score(candidate, output, expected_sha256=binding, task=oracle, task_id=tid)
    if tid == pydantic_oracle.TASK_ID:
        return pydantic_oracle.score(candidate, output, expected_sha256=binding, task=oracle)
    if tid == beautifulsoup_oracle.TASK_ID:
        return file_oracle.score(candidate, output, expected_sha256=binding, task=oracle, task_id=tid,
                                 adapter="beautifulsoup_oracle", expected_count=count)
    cases = read(oracle / "oracle/testcases.json")
    return fla.score(candidate, output, expected_sha256=binding, task=oracle, task_id=tid,
                     expected_tests=count, setup_code=cases.get("setup_code", ""))


def json_reference_controls(work, tid, oracle):
    import ast

    bundle_file = oracle / "oracle/testcases.json"
    bundle = read(bundle_file)
    reference = bundle.get("solution_code")
    require(reference and bundle.get("function_name") == "solve", "This Oracle requires explicit local controls")
    require(any(isinstance(node, ast.FunctionDef) and node.name == "solve" for node in ast.parse(reference).body),
            "Published control must expose solve(input_data)")
    outputs = [case["expected_output"] for case in bundle["test_cases"]]
    objects = [set(value) for value in outputs if isinstance(value, dict)]
    common_fields = sorted(set.intersection(*objects)) if objects else []
    if common_fields and len(objects) == len(outputs):
        mutation_field = common_fields[0]
        mutant = reference.rstrip() + f"""
    
_reference_solve = solve

def solve(input_data):
    result = dict(_reference_solve(input_data))
    result[{mutation_field!r}] = {{"invalid_control": True}}
    return result
"""
    else:
        mutation_field = "first_value"
        mutant = reference.rstrip() + """

_reference_solve = solve

def solve(input_data):
    result = _reference_solve(input_data)
    marker = {"invalid_control": True}
    if isinstance(result, dict):
        result = dict(result)
        result[next(iter(result), "invalid_control")] = marker
        return result
    if isinstance(result, list):
        return [marker, *result[1:]]
    return marker
"""
    location = work / "verification/controls" / tid
    positive = write(location / "positive.py", (reference.rstrip() + "\n").encode(), frozen=True)
    negative = write(location / "negative.py", mutant.encode(), frozen=True)
    put(location / "reference.json", {"bundle_sha256": digest(bundle_file), "positive_sha256": digest(positive),
        "negative_sha256": digest(negative), "mutation_field": mutation_field}, frozen=True)
    return [file.relative_to(work).as_posix() for file in (positive, negative)]


def calibrate(work, task_id, positive=None, negative=None):
    """Run post-freeze controls, leaving coverage and leakage review independent."""
    task = next(x for x in frozen_batch(work)["tasks"] if x["task_id"] == task_id)
    require(task["adapter"] == "JSON_BRIDGE" or task_id in CODE_SCORERS,
            "Task-specific observation adapter required")
    qualification = next(r for r in read(work / "09_联合修复知识清单与版本差异.json")["task_status"] if r["task_id"] == task_id)
    require(qualification["qualification"] in ("A", "B", "D"), "Semantic eligibility not established")
    _, a, seal = records(work, task, "D0")
    if qualification["qualification"] == "A":
        seal = a.parent / "B/repair_seal.json"
    require(seal.is_file(), "Treatments must be frozen before opening scorer resources")
    oracle, count, _ = oracle_assets(work, task, seal, evidence_required=False)
    base = work / "verification" / (task_id + "-calibration")
    proof = base
    version = 1
    while proof.exists():
        existing = proof / "receipt.json"
        if existing.is_file() and read(existing)["status"] == "PASS":
            print(existing)
            return
        version += 1
        proof = base.with_name(f"{base.name}-{version:02d}")
    if positive is None and negative is None:
        require(task["adapter"] == "JSON_BRIDGE", "This adapter requires explicit local controls")
        positive, negative = json_reference_controls(work, task_id, oracle)
    require(positive and negative, "Supply both explicit controls or use the published JSON reference")
    output = {}
    for name, candidate in (("positive", within(work, positive)), ("negative", within(work, negative))):
        value = score_candidate(candidate, proof / name, digest(candidate), oracle, task_id, count)
        output[name] = value
    passed = (all(v["infra_ok"] and v["candidate_binding_verified"] for v in output.values())
              and output["positive"]["task_success"] and output["negative"]["task_result"]["failed"] > 0)
    receipt = put(proof / "receipt.json", {"status": "PASS" if passed else "FAIL",
        "prerequisite_sha256": digest(seal), "oracle_files": inventory(oracle / "oracle"),
        "model_requests": 0, "controls": output}, frozen=True)
    print(receipt)
    require(passed, "Post-freeze scorer control did not pass")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    operation = sys.argv[2]
    proof_check(root)
    if operation == "smoke":
        offline_smoke(root)
    elif operation == "compile":
        print(compile_batch(root))
    elif operation == "calibrate":
        calibrate(root, *sys.argv[3:])
    elif operation == "launch":
        if sys.argv[3:4] == ["--task"]:
            require(len(sys.argv) == 5, "One task identifier required")
            launch_batch(root, task_id=sys.argv[4])
        else:
            launch_batch(root, *sys.argv[3:])
    else:
        raise ValueError(f"Unknown B2 native action: {operation}")
