"""Use the native SkillUse admission, Harbor Trial, durable meter and unchanged scorers."""
from contextlib import closing, contextmanager, nullcontext
from datetime import datetime, timezone
import importlib
import importlib.metadata
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import httpx

from degradation_lab.io import inside, inventory
from downstream_eval.integration.request_budget import BudgetStop, Ledger, MeteredTransport
from downstream_eval.integration.skill_use import SkillUseTransport
from downstream_eval.scoring.results import completion_state
from downstream_eval.sgb import offline_validation as offline, runner, skill_use
from downstream_eval.sgb.controlled_provision import validate_installation_without_index
from downstream_eval.sgb.corrected_skill.readonly import overlay
from downstream_eval.sgb.corrected_skill.scoring_deadline import cleanup_worker_containers, terminate_worker
from downstream_eval.sgb.corrected_skill.scoring_worker import tag_executor
from downstream_eval.sgb.pilot import adapter_for, load_binding
from downstream_eval.sgb.scrapy024 import body_exposure
from downstream_eval.sgb.task_adapters.scrapy041.adapter import native_trial
from harbor.models.trial.config import TrialConfig

from joint_batch import digest, grant_for, read, require, write

DRIVE = Path("/run/desktop/mnt/host/d")
ENDPOINT = "https://api.zhizengzeng.com/v1/chat/completions"
MODEL = "gpt-5.4-mini-2026-03-17"
STACK = "sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec"
BUDGET = dict(max_requests=6, max_input_tokens_per_request=32768, max_input_tokens_total=196608,
              max_completion_tokens_per_request=4096, request_timeout_sec=90, agent_timeout_sec=300,
              setup_timeout_sec=90, verifier_timeout_sec=60, num_retries=0)
WIRE = dict(model=MODEL, max_completion_tokens=4096, temperature=0, reasoning_effort="none")
STOPS = ["hash_drift", "model_identity_missing_or_wrong", "failed_or_unknown_http", "budget_or_token_limit",
         "truncation", "protocol_failure", "cross_trial_state", "data_scope_violation", "unscorable_original_oracle"]


def now():
    return datetime.now(timezone.utc).isoformat()


def native(path):
    p = str(path).replace("\\", "/")
    return DRIVE / p[3:] if p.startswith("D:/") else Path(p)


def frozen(record):
    p = native(record["path"])
    require(digest(p) == record["sha256"], f"Changed pinned asset: {p}")
    return p


def artifact(path):
    return {"path":str(path), "sha256":digest(path), "bytes":path.stat().st_size}


def local_only():
    require(set(os.listdir("/sys/class/net"))=={"lo"} and
            not any(os.environ.get(k) for k in ("SGB_AUDIT_ALLOW_PAID","ZHIZENGZENG_API_KEY","OPENAI_API_KEY")),
            "Offline controller requires network none and no real credential")


def verify_sdk(doc):
    for package, spec in doc["dependencies"].items():
        record = importlib.metadata.distribution(package)
        require(record.version == spec["version"], f"SDK version changed: {package}")
        for name in ("METADATA","RECORD"):
            require(digest(Path(record._path)/name)==spec[name], f"SDK dependency lock changed: {package}")
    for p, sha in doc["files"].items():
        require(digest(p)==sha, f"SDK/Natively installed file changed: {p}")


def image_available(image):
    result = subprocess.run(["docker","image","inspect",image,"--format","{{.Id}}"],
                            capture_output=True, text=True, timeout=15)
    return result.returncode == 0 and result.stdout.strip() == image


def origin_and_bank(root, row, cfg, verified_gates=None):
    from degradation_lab.skillbank import SkillBank
    manager = SkillBank(root)
    registered, = [r for r in manager.rows("task_bindings.v1.jsonl") if r["binding_id"]==row["origin"]["binding_id"]]
    require(registered["task_key"]==cfg["task_key"] and not registered["accept_legacy"] and
            all(registered[k]==v for k,v in row["origin"].items()), "Frozen source binding changed")
    paths = {}
    for rec in registered["sources"]:
        for key, key_hash in (("path","sha256"),("manifest","manifest_sha256")):
            file = inside(root,rec[key])
            require(digest(file)==rec[key_hash], f"Source evidence changed: {file}")
            paths[str(file)] = rec[key_hash]
    case=registered["generator_case_id"]
    run=registered["generator_run_id"]
    case_file=root/"cases/sgb"/case/"case.json"
    generation=root/"runs/gen/sgb"/case/registered["condition_id"]/run
    copy=generation/"case.json"
    source_gate=inside(root,read(case_file)["execution_gate"])
    run_gate=inside(root,read(copy)["execution_gate"])
    evidence=read(source_gate)
    gate=read(run_gate)
    grant=gate["requested_generation"]
    invocation=read(generation/"invocation.json")
    result=read(generation/"official_result.json")
    require(evidence["status"]==gate["status"]=="PASS" and
            skill_use.source_identity(evidence,cfg,case) and skill_use.source_identity(gate,cfg,case) and
            gate["authorization_contract"]=="exact-generation-v1" and grant["authorization_status"]=="AUTHORIZED" and
            grant["run_id"]==invocation["run_id"]==run and invocation["real_generation"] is True and
            invocation["execution_kind"]=="official" and result["status"]=="completed" and not result["errors"],
            "Archived source or generation admission is incomplete")
    gated=[case_file, copy, source_gate, run_gate, generation/"invocation.json", generation/"official_result.json",
           root/"data/manifests/sgb/b1/task_bindings.v1.jsonl",root/"data/manifests/sgb/b1/bank_registry.v1.jsonl"]
    gates={str(p):digest(p) for p in gated}
    snaprow,=[r for r in manager.rows("bank_registry.v1.jsonl") if r["snapshot_id"]==registered["snapshot_id"]]
    snap_path=inside(root,snaprow["manifest_path"])
    require(digest(snap_path)==snaprow["manifest_sha256"],"Snapshot hash changed")
    original=read(snap_path)
    require(original["snapshot_id"]==registered["snapshot_id"] and original["payload"]["state"]=="FROZEN",
            "Original snapshot identity changed")
    paths[str(snap_path)]=digest(snap_path)
    snapshot=original["payload"]
    base = root/snapshot["frozen_root"]
    manifest = base/"skills_manifest.json"
    require(digest(manifest)==snapshot["files"]["skills_manifest.json"], "Original package manifest differs")
    originals = read(manifest)["packages"]
    chosen = {}
    for arm in "AB":
        chosen[arm] = {rel:frozen(ref) for rel,ref in row["skills"][arm].items()}
    ids = {rel.split("/")[0] for rel in chosen["A"]}
    for sid in ids:
        rel = f"{sid}/SKILL.md"
        require(originals[sid]["files"]=={"SKILL.md":digest(chosen["A"][rel])}==snapshot["packages"][sid]["files"],
                "A bytes differ from the original registered bank")
    paths[str(manifest)] = digest(manifest)
    bound={**paths,**gates}
    require(verified_gates is None or bound==verified_gates, "Source admission evidence differs from Mock")
    return chosen,{sid:originals[sid]["metadata"] for sid in sorted(ids)},bound


def execution(root, out, plan, task):
    return runner.ExecutionConfig(plan["task_id"],task,plan["experiment_id"],plan["generator_run_id"],
        f"{skill_use.PROTOCOL}/{plan['task_id']}/{plan['experiment_id']}",skill_use.AGENT,plan["trial_prefix"],
        plan["conditions"],("OriginalSkill","ImprovedSkill"),())


def expect_score(score, row):
    checks = score.get("task_result") or {}
    require(score.get("status")=="SCORED" and score.get("infra_ok") is True and
            score.get("candidate_binding_verified") is True and score.get("oracle_sha256")==row["oracle"]["sha256"] and
            checks.get("tests")==row["formal_count"] and checks.get("passed",-1)+checks.get("failed",-1)==row["formal_count"] and
            checks.get("errors")==checks.get("skipped")==0, "Original Oracle not scorable")
    return score


def score_worker(root, task_id, candidate, candidate_hash, output, token):
    require(re.fullmatch(r"[0-9a-f]{32}",token) is not None and digest(candidate)==candidate_hash,
            "Scorer candidate or subprocess identity changed")
    cfg = load_binding(root,task_id)
    module = importlib.import_module(cfg["adapter"])
    # Each adapter keeps its own released observations and assertions.
    scorer = importlib.import_module("downstream_eval.sgb.task_adapters.audited.fla") \
        if cfg["adapter"].endswith(".json_task") else \
        importlib.import_module("downstream_eval.sgb.task_adapters.scrapy041.scoring") \
        if task_id=="scrapy-task-041" else module
    factory = scorer.docker_executor

    def tagged(*args,**kwargs):
        return tag_executor(factory(*args,**kwargs),token)

    if task_id=="scrapy-task-041":
        target = patch.object(module,"score",scorer.score)
    else:
        target = nullcontext()
    with patch.object(scorer,"docker_executor",tagged), target:
        trial = SimpleNamespace(_scrapy041_export=(candidate,candidate_hash))
        score = adapter_for(root,cfg).grade_export(trial,output)
    write(output/"worker_result.json",score)


def grade(root, row, trial, out):
    out.mkdir(parents=True,exist_ok=False)
    candidate, h = trial._scrapy041_export
    require(candidate is not None and digest(candidate)==h, "Unbound candidate export")
    token = uuid4().hex
    deadline = time.monotonic() + BUDGET["verifier_timeout_sec"]
    child = None
    try:
        command = [sys.executable,"-B",str(Path(__file__).resolve()),"Score",str(root),row["task_id"],
                   str(candidate),h,str(out),token]
        # The scorer does not need paid permission or credentials.
        env = {k:v for k,v in os.environ.items() if k not in
               {"ZHIZENGZENG_API_KEY","OPENAI_API_KEY","SGB_AUDIT_ALLOW_PAID","P1_BUDGET_LEASE"}}
        with (out/"worker.stdout.txt").open("xb") as stdout, (out/"worker.stderr.txt").open("xb") as stderr:
            child = subprocess.Popen(command,stdout=stdout,stderr=stderr,env=env,start_new_session=True)
            child.wait(timeout=max(0,deadline-time.monotonic()))
        require(child.returncode==0, "Original Oracle worker failed")
        score = read(out/"worker_result.json")
    finally:
        if child is not None:
            terminate_worker(child)
            clean = cleanup_worker_containers(token)
            write(out/"scorer_cleanup.json",clean)
            require(clean["status"]=="PASS", "Unconfirmed scorer container cleanup")
    require(time.monotonic()<deadline, "60-second end-to-end Oracle deadline exceeded")
    score["status"] = "SCORED" if score.get("infra_ok") is True else "UNSCORED"
    write(out/"deadline_result.json",score)
    return expect_score(score,row)


CARRIED_STATE = "CARRIED_NOT_SENT"


def carried_attempt(recovery):
    if recovery is None:
        return None
    parent = frozen(recovery["ledger"])
    evidence = read(frozen(recovery["diagnosis"]))
    require(evidence["diagnosis"] == "OUTBOUND_JOURNAL_PRE_NETWORK_ATTRIBUTE_MISMATCH" and
            evidence["replay"]["inner_transport_called"] is False and
            evidence["live_observer"]["first_failure"]["last_successful_io_stage"] is None,
            "Recovery does not prove that the reserved request stayed local")
    with closing(sqlite3.connect(parent.as_uri()+"?mode=ro",uri=True)) as db:
        db.row_factory=sqlite3.Row
        attempt, = [dict(x) for x in db.execute("SELECT * FROM attempts")]
        stopped, = db.execute("SELECT state FROM arms WHERE arm=?",(attempt["arm"],)).fetchone()
        complete, = db.execute("SELECT count(*) FROM arms WHERE state IN ('DONE','RUNNING')").fetchone()
    require(attempt["arm"]==recovery["arm"] and attempt["n"]==recovery["reservation"] and
            attempt["state"]=="UNKNOWN" and attempt["http_status"] is None and attempt["input_tokens"] is None
            and attempt["output_tokens"] is None and stopped=="STOPPED" and complete==0,
            "Recovery is limited to the verified pre-send failure; no completed Trial may be replayed")
    return {**attempt,"state":CARRIED_STATE,"error_type":"PREVIOUS_LOCAL_FAILURE_BUDGET_DEBIT"}


def pristine(ledger, plan):
    state=ledger.snapshot()
    carry=carried_attempt(plan.get("recovery"))
    expected=[carry] if carry else []
    require(state["attempts"]==expected and not state["halt"] and
            [(a["arm"],a["state"]) for a in state["arms"]]==[(k,"NEW") for k in plan["order"]],
            "Ledger must contain only its verified inherited debit and new Trials")
    return len(expected)


def freeze(root, out, row, evidence_path, settings, guard_file, sdk_file):
    local_only()
    evidence = read(evidence_path)
    require(evidence["status"] in ("PASS_NATIVE_ZERO_MODEL","REUSED_MATCHING_NATIVE_EVIDENCE") and
            evidence["real_requests"]==0 and evidence["task_id"]==row["task_id"]
            and evidence["oracle_sha256"]==row["oracle"]["sha256"], "No task-specific native zero-model pass")
    profile_ref = row["task_config"]
    cfg = load_binding(root,row["task_id"])
    require(read(frozen(profile_ref))==cfg, "Pinned task configuration differs")
    task = root/cfg["task_path"]
    adapter_for(root,cfg).verify_assets()
    runtime = read(task/"runtime.lock.json")
    require(all(image_available(runtime[k]) for k in ("agent_image_id","scorer_image_id")), "Missing pinned image")
    verify_sdk(read(sdk_file))
    chosen,metadata,gates = origin_and_bank(root,row,cfg,evidence['origin_evidence'])
    require(evidence["skill_hashes"]=={a:{k:digest(v) for k,v in chosen[a].items()} for a in "AB"},
            "Staged arms were not offline-verified")
    public = {frozen(v).name:artifact(frozen(v)) for v in row["public"]}
    require(evidence["public_hashes"]=={k:v["sha256"] for k,v in public.items()} and
            evidence["guard_sha256"]==digest(guard_file), "Native evidence public inputs or guard changed")
    require(evidence["runtime"]=={k:runtime[k] for k in ("agent_image_id","scorer_image_id")} and
            evidence["sdk_sha256"]==digest(sdk_file), "Native evidence runtime changed")
    fixed = read(root/"configs/sgb/clean_pair_protocol.json")
    model = fixed["model"]
    require(fixed["budget"]==BUDGET and model["base_url"]+"/chat/completions"==ENDPOINT
            and model["name"]=="openai/"+MODEL and settings["wire_parameters"]==WIRE, "Research overlay changed")
    order = row["order"]
    require(len(order)==len(set(order))==6 and all(set(k for k in order if k[:3]==f"P{i:02d}")==
            {f"P{i:02d}A", f"P{i:02d}B"} for i in (1,2,3)), "Wrong paired design")
    require(out.is_dir() and not any(out.iterdir()), "Native freeze requires a new empty run directory")
    cfg_files = out/"runtime"
    cfg_files.mkdir()
    for source in (guard_file, sdk_file, evidence_path, Path(__file__).resolve(),
                   Path(__file__).with_name("joint_batch.py"), Path(__file__).with_name("Invoke-JointBatchNative.ps1")):
        with (cfg_files/source.name).open("xb") as dst:
            dst.write(source.read_bytes())
    scope_profile = dict(task_id=row["task_id"], order=order, skills={a:{k:artifact(v) for k,v in chosen[a].items()} for a in "AB"},
                         public=public, first_mask_sha256=evidence["first_mask_sha256"])
    scope = {"candidate_endpoint":ENDPOINT,"sdk_model":model["name"],"wire_parameters":WIRE,"budget":BUDGET,
             "task_profiles":{row["task_id"]:scope_profile},"allowed":[
                 "Current arm directed full Skill text","instruction.md and runtime-note.md",
                 "Frozen native execution prompt/tools and necessary same-Trial tool outputs and code"],
             "excluded":["source corpus","full SkillBank","private Oracle and test data","other Trial history",
                         "ledger, contract and authorization records","credentials and secrets"],
             "credentials_transport":"HTTP Authorization header only","automatic_fallback":False,
             "model_identity":"raw response.model must match on every HTTP","cache":"STATE_ISOLATED_PROVIDER_CACHE_UNVERIFIED"}
    scope_file = out/"policies/request_data_scope.json"
    write(scope_file,scope)
    conditions = {k:("OriginalSkill" if k[-1]=="A" else "ImprovedSkill") for k in order}
    pref = "joint-"+row["experiment_id"].removeprefix("csp-")+"-"
    profile = dict(protocol_id=skill_use.PROTOCOL,experiment_id=out.name,task_id=row["task_id"],model=model,
                   budget=BUDGET,conditions=conditions,arms=list(dict.fromkeys(conditions.values())),
                   trial_order=order,approval_environment_variable="SGB_AUDIT_ALLOW_PAID",
                   price_usd_per_million_tokens=None,frozen_agent_image_id=runtime["agent_image_id"],
                   supply_mode="controlled-skill-provision-v1",hard_http_budget=dict(
                       database=str(out/"budget.sqlite3"),global_limit=36,per_arm_limit=6,order=order))
    write(out/"profile.json",profile)
    for arm in "AB":
        stage = out/"staged"/("OriginalSkill" if arm=="A" else "ImprovedSkill")
        for rel,path in chosen[arm].items():
            dest = stage/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as stream:
                stream.write(path.read_bytes())
    plan = dict(status="FROZEN_WAITING_HUMAN_AUTHORIZATION",live_ready=True,task_specific_guard_required=True,
                protocol_id=skill_use.PROTOCOL,experiment_id=out.name,task_id=row["task_id"],budget=BUDGET,
                global_http_limit=36,order=order,conditions=conditions,generator_run_id=row["origin"]["generator_run_id"],
                trial_prefix=pref,model=model,trials={},documented_provider_endpoint=ENDPOINT,
                expected_raw_response_model_id=MODEL,task_specific_scope={"path":scope_file.relative_to(root).as_posix(),
                    "sha256":digest(scope_file)},request_data_scope=artifact(scope_file),
                task_specific_guard_sha256=digest(guard_file),oracle_sha256=row["oracle"]["sha256"],
                formal_count=row["formal_count"],runtime=runtime,controller_image=STACK,
                routing_assurance="RESPONSE_IDENTITY_CHECK_ONLY",cache_assurance=scope["cache"],
                pricing_risk_status="REQUIRES_FRESH_ACCOUNT_RISK_ACCEPTANCE",monetary_hard_cap=None,
                stop_conditions=STOPS,automatic_retries=0,study_kind=row["treatment_label"])
    cfg_obj=execution(root,out,plan,task)
    configs={}
    for label in order:
        stage = out/"staged"/conditions[label]
        manifest, mount, config = [out/k/(label+".json") for k in ("manifests","mounts","configs")]
        hashes=inventory(stage)
        require(hashes == evidence["skill_hashes"][label[-1]], "Staged Skill hashes differ")
        sid=offline.snapshot(label,hashes,metadata)
        write(manifest,dict(arm=label,staged_root=str(stage),snapshot_id=sid,files=hashes,metadata=metadata,
                            generator_run_id=plan["generator_run_id"],dependencies={}))
        write(mount,overlay(stage))
        raw=skill_use.configure_trial(runner.trial_config(out,label,"paid",cfg_obj),stage,mount)
        raw["extra_instruction_paths"]=[str(task/"runtime-note.md")]
        raw["agent"]["resume_trajectory"]=False
        configs[label]=TrialConfig.model_validate(raw).model_dump(mode="json",exclude_none=True)
        write(config,configs[label])
        plan["trials"][label]={"trial_id":raw["trial_name"],"origin":row["origin"],"snapshot_id":sid,
                              "manifest_path":manifest.relative_to(root).as_posix(),
                              "config_path":config.relative_to(root).as_posix(),
                              "readonly_overlay":mount.relative_to(root).as_posix()}
    skill_use.validate_configs(root,profile,configs,plan)
    write(out/"budget_policy.json",{"scope":cfg_obj.budget_scope,"order":order,"budget":BUDGET,
          "global_limit":36,"per_trial_limit":6,"ledger_path":"budget.sqlite3",
          "trials":{k:v["trial_id"] for k,v in plan["trials"].items()},"transfer_allowed":False})
    required = offline.runtime_files(root,task) + [Path(p) for p in gates]
    required += [frozen(profile_ref), frozen(row["oracle"]), root/"downstream_eval/configs/runner.lock.json",
                 root/"scripts/Invoke-ProjectCredential.ps1",
                 root/"downstream_eval/integration/ZhizengzengCredential.ps1"]
    required += [root/p for p in cfg.get("freeze_files",[])]
    for folder in ("task_adapters/audited","task_adapters/scrapy041","corrected_skill"):
        required += list((root/"downstream_eval/sgb"/folder).glob("*.py"))
    required += [root/"downstream_eval/scoring/results.py", root/"downstream_eval/sgb/controlled_provision.py",
                 root/"downstream_eval/sgb/scrapy024.py",root/"downstream_eval/integration/skill_usage.py"]
    recovery=row.get("recovery")
    if recovery:
        carry=carried_attempt(recovery)
        require(carry["arm"]==order[0],"Only the known first Trial is eligible for this recovery")
        plan["recovery"]={"ledger":artifact(frozen(recovery["ledger"])),
                          "diagnosis":artifact(frozen(recovery["diagnosis"])),
                          "arm":carry["arm"],"reservation":carry["n"]}
        required += [frozen(recovery["ledger"])]
        local_diagnosis=out/"runtime/recovery_diagnosis.json"
        with local_diagnosis.open("xb") as stream:
            stream.write(frozen(recovery["diagnosis"]).read_bytes())
        plan["recovery"]["diagnosis"]=artifact(local_diagnosis)
    required += [out/name for name in inventory(out)]
    inputs = {p.relative_to(root).as_posix():digest(p) for p in required}
    manifest=out/"frozen_input_manifest.json"
    write(manifest,{"experiment_id":out.name,"hashes":inputs})
    plan["inputs"]={**inputs,manifest.relative_to(root).as_posix():digest(manifest)}
    contract=out/"skill_use_contract.json"
    write(contract,plan)
    write(out/"authorization_request.json",{"status":"WAITING_HUMAN_AUTHORIZATION","approved":False,
            "task_id":row["task_id"],"experiment_id":out.name,"contract_sha256":digest(contract),
            "request_scope_sha256":digest(scope_file),"scope":scope["allowed"],"excluded":scope["excluded"],
            "destination":ENDPOINT,"model":MODEL,"order":order,"trial_count":6,"max_requests":36,
            "per_trial":6,"automatic_retries":0,"budget":BUDGET,"stops":STOPS,
            "requested_decision":"Accept account pricing unknown/no money cap and response-model-only routing, or leave pending"})


def verify_live(root,out,consent,contract_sha,app_sha,consent_sha):
    contract=out/"skill_use_contract.json"
    app_file=out/"authorization_request.json"
    require(digest(contract)==contract_sha and digest(app_file)==app_sha and digest(consent)==consent_sha,
            "Pinned contract, application or approval changed")
    plan=read(contract)
    require(out==root/"runs/eval/sgb"/plan["task_id"]/plan["experiment_id"] and
            plan["status"]=="FROZEN_WAITING_HUMAN_AUTHORIZATION" and plan["live_ready"] is True and
            plan["task_specific_guard_required"] is True and plan["budget"]==BUDGET
            and plan["global_http_limit"]==36 and plan["automatic_retries"]==0
            and plan["documented_provider_endpoint"]==ENDPOINT and plan["expected_raw_response_model_id"]==MODEL,
            "Contract is not the canonical ready experiment")
    app, user=read(app_file),grant_for(read(consent),out.name)
    scope_path=inside(root,plan["task_specific_scope"]["path"])
    require(app["contract_sha256"]==user["contract_sha256"]==contract_sha and
            app["experiment_id"]==user["experiment_id"]==out.name and app["task_id"]==user["task_id"]==plan["task_id"]
            and app["request_scope_sha256"]==user["request_scope_sha256"]==digest(scope_path)
            and user["authorization_request_sha256"]==app_sha and user["status"]=="HUMAN_APPROVED"
            and user["gateway_account_risk_accepted"] is True and user["max_requests"]==36
            and user["max_requests_per_trial"]==6 and user["automatic_retries"]==0, "Explicit current grant missing")
    raw=frozen(user["authorization_message"]).read_text(encoding="utf-8-sig")
    require(all(v in raw for v in (out.name,contract_sha,app_sha)), "Exact human authorization text absent")
    for path,h in plan["inputs"].items():
        require(digest(inside(root,path))==h, f"Frozen execution input drift: {path}")
    require(Path(__file__).resolve()==out/"runtime/joint_batch_native.py", "Unexpected controller location")
    verify_sdk(read(out/"runtime/sdk_identity.json"))
    from downstream_eval.integration.harbor_adapter import verify_sources
    verify_sources(root)
    config=load_binding(root,plan["task_id"])
    task=root/config["task_path"]
    adapter_for(root,config).verify_assets()
    require(all(image_available(plan["runtime"][k]) for k in ("agent_image_id","scorer_image_id")),
            "Native image drift")
    profile=read(out/"profile.json")
    configs={k:read(inside(root,r["config_path"])) for k,r in plan["trials"].items()}
    skill_use.validate_configs(root,profile,configs,plan)
    cfg=execution(root,out,plan,task)
    runner.execution_profile(out,cfg)
    return plan,cfg,profile,scope_path


def activate(root,out,plan,cfg,profile,consent,app_sha):
    local_only()
    for name in ("execution_manifest.json","authorization.json","budget.sqlite3","batch.started","trials","outcomes"):
        require(not (out/name).exists(), f"Experiment already entered: {name}")
    exact=skill_use.approval_request(out/"skill_use_contract.json")
    proof=out/"HUMAN_APPROVED.json"
    write(proof,{**exact,"status":"HUMAN_APPROVED"})
    actual=out/"human_approval_evidence.json"
    with actual.open("xb") as stream:
        stream.write(consent.read_bytes())
    grant=out/"authorization.json"
    write(grant,dict(exact,status="AUTHORIZED",approval_evidence={"path":proof.relative_to(root).as_posix(),
                                                                 "sha256":digest(proof)}))
    assets={**plan["inputs"]}
    for p in (proof,grant,actual,out/"skill_use_contract.json",out/"authorization_request.json"):
        assets[p.relative_to(root).as_posix()]=digest(p)
    write(out/"execution_manifest.json",assets)
    budget=read(out/"budget_policy.json")
    ledger=Ledger.create(out/"budget.sqlite3",{"scope":budget["scope"],"order":budget["order"],"budget":BUDGET,
          "per_trial_limit":6,"global_limit":36,"trials":budget["trials"],
          "files":{str(inside(root,p)):h for p,h in assets.items()}})
    runner.verify_frozen(root,out)
    runner.verify_ledger(root,out,cfg,profile)
    carry=carried_attempt(plan.get("recovery"))
    if carry:
        with ledger.transaction() as db:
            db.execute("""INSERT INTO attempts
                (n,arm,state,created,input_estimate,http_status,input_tokens,cached_tokens,output_tokens,error_type)
                VALUES (:n,:arm,:state,:created,:input_estimate,:http_status,:input_tokens,:cached_tokens,:output_tokens,:error_type)""",carry)
    carried=pristine(ledger,plan)
    write(out/"activation_receipt.json",{"status":"ACTIVATED_ZERO_REQUESTS","real_requests":0,"carried_requests":carried,
         "contract_sha256":exact["contract_sha256"],"authorization_request_sha256":app_sha,
         "grant_sha256":digest(actual),"execution_manifest_sha256":digest(out/"execution_manifest.json"),
         "ledger_sha256_before_launch":digest(out/"budget.sqlite3"),"created_utc":now()})


class WireFailure(Exception):
    def __init__(self, category, phase, message):
        super().__init__(message)
        self.category, self.phase = category, phase


class WireJournal:
    def __init__(self,meter,inner,area):
        self.meter,self.inner,self.area=meter,inner,area

    def fail(self,category,phase,message):
        error=WireFailure(category,phase,message)
        self.meter.wire_failure=error
        m=self.meter
        try:
            write(self.area/m.trial/f"{m.last_number:03d}.failure.json",
                  {"category":category,"phase":phase,"reason":message})
        except OSError:
            pass
        return error

    async def handle_async_request(self,request):
        m=self.meter
        guard=m.guard
        raw=await request.aread()
        from hashlib import sha256
        h=sha256(raw).hexdigest()
        if (m.last_number is None or guard.state!="IN_FLIGHT" or guard.payload_hash!=h or
                guard.request_id!=m.request_id or guard.identity["trial_id"]!=m.trial or
                str(request.url)!=ENDPOINT or request.method!="POST"):
            raise self.fail("DATA_INTEGRITY","before_dispatch","Current request failed the wire digest or identity binding")
        secret=(guard.secret or os.environ.get("ZHIZENGZENG_API_KEY") or "").encode()
        authorization=request.headers.get("authorization", "").encode()
        if not secret or secret in raw or authorization!=b"Bearer "+secret:
            raise self.fail("DATA_INTEGRITY","before_dispatch","Missing or misplaced model credential")
        folder=self.area/m.trial/f"{m.last_number:03d}"
        try:
            folder.mkdir(parents=True,exist_ok=False)
            with (folder/"request.json").open("xb") as stream:
                stream.write(raw)
            write(folder/"dispatch.json",{"request_id":m.request_id,"attempt":m.last_number,"trial_id":m.trial,
                 "label":m.arm,"body_sha256":h,"endpoint":ENDPOINT,"estimated_input_tokens":m.input_estimate,
                 "http_headers_persisted":False,"utc":now()})
        except OSError as error:
            raise self.fail("CRITICAL_ARCHIVE","before_dispatch","Could not persist the approved request") from error
        try:
            response=await self.inner.handle_async_request(request)
        except httpx.TransportError as error:
            raise self.fail("NETWORK_UNCERTAIN","transport",type(error).__name__) from error
        try:
            write(folder/"headers_received.json",{"http_status":response.status_code,"utc":now()})
        except OSError as error:
            raise self.fail("CRITICAL_ARCHIVE","response_headers","Could not persist response identity/status") from error
        original=response.aread

        async def capture():
            try:
                body=await original()
            except httpx.TransportError as error:
                raise self.fail("NETWORK_UNCERTAIN","response_body",type(error).__name__) from error
            if secret in body:
                raise self.fail("DATA_INTEGRITY","response_body","Credential reflected in server reply")
            target=folder/"response.json"
            try:
                if not target.exists():
                    with target.open("xb") as dst:
                        dst.write(body)
            except OSError as error:
                raise self.fail("CRITICAL_ARCHIVE","response_body","Could not persist raw response") from error
            return body

        response.aread=capture
        return response

    async def aclose(self):
        await self.inner.aclose()


@contextmanager
def wire_journal(area):
    original_init=MeteredTransport.__init__
    original_send=SkillUseTransport.handle_async_request

    def install(meter,*args,**kwargs):
        original_init(meter,*args,**kwargs)
        require(type(meter) is SkillUseTransport and meter.offline is None,"Model transport not exclusively admitted")
        meter.inner=WireJournal(meter,meter.inner,area)

    async def send(meter,request):
        meter.wire_failure=None
        try:
            return await original_send(meter,request)
        except BudgetStop as stopped:
            # Keep the original durable debit and no-retry guard while exposing the specific I/O or integrity failure.
            if meter.wire_failure is not None:
                raise meter.wire_failure from stopped
            recorded=meter.first_failure or {}
            if recorded.get("stage")=="http_transport":
                error=WireFailure("SHARED_PROGRAM_ERROR","transport",recorded.get("exception_type","Unknown program failure"))
                raise error from stopped
            cause=stopped.__context__
            if isinstance(cause,BudgetStop) and any(k in str(cause) for k in
                    ("Global HTTP limit","Arm HTTP limit","Persistent input Token budget")):
                raise WireFailure("BUDGET_EXHAUSTED","before_dispatch",str(cause)) from stopped
            raise

    with patch.object(MeteredTransport,"__init__",install), \
         patch.object(SkillUseTransport,"handle_async_request",send):
        yield


def optional_observation(callback, fallback, warnings):
    def collect(*args,**kwargs):
        try:
            return callback(*args,**kwargs)
        except (OSError,ValueError,KeyError) as error:
            warnings.append({"function":callback.__name__,"error":type(error).__name__})
            return fallback.copy()
    return collect


def classify_stop(out, state, failure):
    if failure:
        return failure
    # Prefer guard event reasons to the historical BudgetStop umbrella.
    active=next((a for a in state["arms"] if a["state"]=="STOPPED"),None)
    if active:
        failures=sorted((out/"wire"/active["trial"]).glob("*.failure.json"))
        if failures:
            return {**read(failures[-1]),"scope":"batch"}
        observer=out/"trials"/active["trial"]/"p1-observer"/"p1-skill-use.jsonl"
        if observer.is_file():
            for line in reversed(observer.read_bytes().splitlines()):
                try:
                    event=json.loads(line)
                except ValueError:
                    continue
                if event.get("stage")=="blocked":
                    reason=event.get("reason","")
                    if any(k in reason for k in ("MODEL","FOREIGN","PRIVATE","SCOPE","HASH","WRONG_ARM")):
                        return {"category":"DATA_INTEGRITY","scope":"batch","reason":reason}
                    if "TOKEN" in reason or "BUDGET" in reason and reason!="TRANSPORT_OR_BUDGET_REJECTED":
                        return {"category":"BUDGET_EXHAUSTED","scope":"task","reason":reason}
                    break
    if any(a["state"] in ("UNKNOWN","RESERVED") for a in state["attempts"]):
        return {"category":"REQUEST_UNCERTAIN","scope":"batch","reason":state["halt"]}
    stopped=out/"batch_stop.json"
    if stopped.is_file():
        info=read(stopped)
        if info["failed_stage"]=="independent_oracle":
            return {"category":"SCORING_ERROR","scope":"task","reason":info["error_type"]}
        if info["failure_kind"]=="budget_exhausted":
            return {"category":"BUDGET_EXHAUSTED","scope":"task","reason":info["error_type"]}
    return {"category":"EXECUTOR_OR_PROTOCOL_ERROR","scope":"batch","reason":state["halt"]}


def launch(root,out,plan,cfg,profile,scope_path,contract_sha,app_sha,consent_sha):
    from paired_wire_guard import binding, native_hooks
    from downstream_eval.integration import skill_use_agent
    require(os.environ.get("SGB_AUDIT_ALLOW_PAID")=="1" and os.environ.get("ZHIZENGZENG_API_KEY"),
            "Use the configured DPAPI credential wrapper")
    require(not any((out/p).exists() for p in ("batch.started","wire","trials","outcomes","launch_receipt.json")),
            "Prior experiment attempt exists")
    receipt=read(out/"activation_receipt.json")
    require(receipt["contract_sha256"]==contract_sha and receipt["authorization_request_sha256"]==app_sha and
            receipt["ledger_sha256_before_launch"]==digest(out/"budget.sqlite3") and
            receipt["execution_manifest_sha256"]==digest(out/"execution_manifest.json") and
            digest(out/"human_approval_evidence.json")==receipt["grant_sha256"]==consent_sha,
            "Activation identity changed")
    runner.verify_frozen(root,out)
    runner.verify_ledger(root,out,cfg,profile)
    ledger=Ledger(out/"budget.sqlite3")
    carried=pristine(ledger,plan)
    failure={}
    warnings=[]
    scoped_settings=read(scope_path)
    scoped=scoped_settings["task_profiles"][plan["task_id"]]
    by_id={v["trial_id"]:k for k,v in plan["trials"].items()}
    private=[out.name,*by_id,*[v["snapshot_id"] for v in plan["trials"].values()]]

    async def invoke(config):
        label=by_id[config.trial_name]
        identity={"experiment_id":out.name,"trial_id":config.trial_name,
                  "snapshot_id":plan["trials"][label]["snapshot_id"]}
        require(digest(out/"skill_use_contract.json")==contract_sha,"Contract drift during run")
        bound=binding(config,scoped_settings,scoped,scope_path,digest_expected,label,identity,private)
        try:
            with patch.object(skill_use_agent.SkillUseTerminus2,"_build_skills_section",
                              validate_installation_without_index),native_hooks(bound):
                trial,result=await native_trial(config)
        except WireFailure as error:
            failure.update(category=error.category,scope="task" if error.category=="BUDGET_EXHAUSTED" else "batch",
                           phase=error.phase,reason=str(error))
            raise
        state=ledger.snapshot()
        attempts=[x for x in state["attempts"] if x["arm"]==label and x["state"]!=CARRIED_STATE]
        save_path=out/"outcomes"/label/"native_candidates_state.json"
        write(save_path,{"native":result,"candidate_export":str(trial._scrapy041_export[0])})
        require(not state["halt"] and not result.get("exception_info") and
                completion_state(result,6)["status"]=="confirmed" and 0<len(attempts)<=6,
                "Native agent stopped or could not complete the protocol")
        for x in attempts:
            box=out/"wire"/config.trial_name/f"{x['n']:03d}"
            require(x["state"]=="RESPONDED" and x["http_status"]==200 and
                    read(box/"response.json")["model"]==MODEL and
                    digest(box/"request.json")==read(box/"dispatch.json")["body_sha256"], "Native wire evidence incomplete")
        return trial,result

    score_row={"task_id":plan["task_id"],"oracle":{"sha256":plan["oracle_sha256"]},"formal_count":plan["formal_count"]}
    digest_expected=plan["task_specific_scope"]["sha256"]
    write(out/"launch_receipt.json",{"status":"NATIVE_LAUNCH_ENTERED","contract_sha256":contract_sha,
         "order":plan["order"],"endpoint":ENDPOINT,"model":MODEL,"utc":now()})
    code=2
    verify_origin=skill_use.verify_origin
    saved={}
    canonical=plan["trials"][plan["order"][0]]["origin"]

    def origin_once(project,origin,task_id,task_path):
        require((project,origin,task_id,Path(task_path).resolve())==(root,canonical,plan["task_id"],cfg.task_path),
                "Wrong Trial origin evidence")
        if not saved:
            saved.update(verify_origin(project,origin,task_id,task_path))
        require(all(digest(p)==h for p,h in saved.items()),"Origin evidence drift during execution")
        return saved.copy()

    from downstream_eval.integration import skill_usage
    usage=optional_observation(skill_usage.save_skill_usage,
        {"status":"AUXILIARY_FAILED","counts":{},"behavioral_use":"UNKNOWN"},warnings)
    exposure=optional_observation(body_exposure,{"model_body_exposed_ids":[]},warnings)
    try:
        with patch.object(skill_use,"verify_origin",origin_once), \
             patch.object(skill_usage,"save_skill_usage",usage),wire_journal(out/"wire"):
            code=skill_use.execute(root,out,cfg,run_trial=invoke,grade=lambda trial,dest:grade(root,score_row,trial,dest),
                                   exposure=exposure,task_success=lambda result:result["task_success"])
    finally:
        state=ledger.snapshot()
        result=out/"batch_results.json"
        good=code==0 and not state["halt"] and all(a["state"]=="DONE" for a in state["arms"])
        if not good and not state["halt"]:
            ledger.fail(None,"JOINT_BATCH_STOP")
            state=ledger.snapshot()
        write(out/"launch_completion_receipt.json",{"status":"COMPLETED" if good else "STOPPED",
              "experiment_id":out.name,"order":plan["order"],"contract_sha256":contract_sha,
              "batch_results_sha256":digest(result) if result.is_file() else None,
              "http_attempts":state["global_reserved_attempts"],"carried_requests":carried,
              "new_requests":state["global_reserved_attempts"]-carried,"halt":state["halt"],
              "failure":None if good else classify_stop(out,state,failure),"auxiliary_warnings":warnings,"utc":now(),
              "trial_states":[{"label":a["arm"],"state":a["state"]} for a in state["arms"]]})
    return 0 if good else 2


def main():
    action,root,*args=sys.argv[1:]
    root=Path(root).resolve()
    if action=="Score":
        task,candidate,h,out,token=args
        score_worker(root,task,Path(candidate),h,Path(out),token)
        return 0
    if action=="Freeze":
        cohort,name,evidence,guard,sdk,policy=args
        row=read(cohort)["tasks"][name]
        out=runner.experiment_output(root,row["task_id"],row["experiment_id"])
        freeze(root,out,row,Path(evidence),read(policy),Path(guard),Path(sdk))
        return 0
    location,user,ch,ah,gh=args
    out,consent=Path(location).resolve(),Path(user).resolve()
    plan,cfg,profile,scope=verify_live(root,out,consent,ch,ah,gh)
    if action=="Activate":
        activate(root,out,plan,cfg,profile,consent,ah)
        return 0
    require(action=="Launch","Unknown native action")
    return launch(root,out,plan,cfg,profile,scope,ch,ah,gh)


if __name__=="__main__":
    sys.exit(main())
