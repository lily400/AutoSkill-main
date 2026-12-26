"""B2 native executor configuration and sealed control-container invocation."""
import os
from pathlib import Path, PureWindowsPath
import subprocess

from common import LAB, MANIFEST, checked, digest, frozen_batch, put, read, ref, require, within, write

REVIEW_RUN = LAB / "runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-timeout90-replication"
REVIEW_RECEIPT = Path(r"D:\ASdoc\2026-12-10_Reviews联合修复90秒真实AB重跑与诊断\evidence\stage_receipt.json")
TOKEN_CACHE = Path(r"D:\ASdoc\2026-12-09_第一轮归档与多缺陷联合修复\data\tokenizer")
STACK = "sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec"
SCORER = "sha256:b1c9205374a4ac830bef05b2715185845097c3457ab5f216d437381735c9c1c9"
SCOPE = "evidence/downstream_preregistration.v2.json"
BATCH_SCOPE = "authorizations/b2_batch_scope.json"
ENDPOINT = "https://api.zhizengzeng.com/v1/chat/completions"


def stage_runtime(work, profile):
    files = {}
    for prefix in ("src/degradation_lab", "downstream_eval"):
        root = LAB / prefix
        for p in root.rglob("*.py"):
            rel = p.relative_to(LAB)
            if any(segment in ("tasks", "gold", "__pycache__") for segment in rel.parts):
                continue
            files[rel.as_posix()] = p
    helper = "downstream_eval/tasks/sgb/code_doc/scrapy-task-024/scorer/preflight.py"
    network = "downstream_eval/integration/network-none.yaml"
    fixture_root = "downstream_eval/tasks/git_restore_explicit_source_both_v1"
    fixture = tuple(f"{fixture_root}/{name}" for name in ("fixture.py", "oracle.py"))
    files.update({x: LAB / x for x in (helper, network, *fixture)})
    overlays = read(REVIEW_RECEIPT)["readonly_runtime_overlays"]
    for destination, entry in overlays.items():
        require(entry["read_only"], "Historical overlay was not read-only")
        files[destination] = checked(entry["source"])
    locked = {}
    for rel, src in files.items():
        write(work / rel, src.read_bytes(), frozen=True)
        locked[rel] = digest(src)
    sdk = REVIEW_RUN / "policies/sdk_identity.json"
    locked["evidence/native_sdk.json"] = digest(write(work / "evidence/native_sdk.json", sdk.read_bytes(), frozen=True))
    for item in sorted(TOKEN_CACHE.iterdir()):
        if item.is_file():
            target = write(work / "data/tokenizer" / item.name, item.read_bytes(), frozen=True)
            locked[target.relative_to(work).as_posix()] = digest(target)
    require(any(k.startswith("data/tokenizer/") for k in locked), "B1 tokenizer cache missing")
    runtime = {"control_image": STACK, "agent_image": profile["frozen_agent_image_id"], "oracle_image": SCORER,
               "files": locked, "verified_basis": str(REVIEW_RECEIPT)}
    put(work / "evidence/runtime_overlay.v2.json", runtime, frozen=True)
    return runtime


def prepare(work, protocol_config=None):
    batch = frozen_batch(work)
    previous = read(REVIEW_RUN / "profile.json")
    runtime = stage_runtime(work, previous)
    protocol_spec = read(LAB / protocol_config) if protocol_config else None
    model_cfg = dict(protocol_spec["model"]) if protocol_spec else dict(previous["model"])
    endpoint = model_cfg.pop("endpoint", ENDPOINT) if protocol_spec else ENDPOINT
    expected_response_model = model_cfg.pop("expected_response_model", "gpt-5.4-mini-2026-03-17") if protocol_spec else "gpt-5.4-mini-2026-03-17"
    budget_cfg = dict(protocol_spec["budget"]) if protocol_spec else dict(previous["budget"])
    repeats_per_arm = int(protocol_spec.get("repeats_per_arm", 3)) if protocol_spec else 3
    pin = read(LAB / "configs/datasets/sgb.json")
    upstream_root = LAB / pin["snapshot"]
    snapshot = upstream_root / "snapshot_manifest.json"
    require(digest(snapshot) == pin["snapshot_manifest_sha256"], "Pinned SGB asset inventory changed")
    file_index = read(snapshot)["files"]
    oracle_locks = {}
    for task in batch["tasks"]:
        tests = Path(task["official_task_path"]).relative_to(upstream_root).as_posix() + "/tests/"
        oracle_locks[task["task_id"]] = {name: file_index[tests + name] for name in ("eval.py", "testcases.json", "test.sh")
                                         if tests + name in file_index}
    put(work / "evidence/oracle_asset_hashes.json", oracle_locks, frozen=True)
    expected_cases = {}
    for task in batch["tasks"]:
        tid = task["task_id"]
        location = work / "tasks/public" / tid
        instruction = checked(task["instruction"])
        staged = write(location / "instruction.md", instruction.read_bytes(), frozen=True)
        prior = Path(task["official_task_path"]) / "task.toml"
        expected_cases[tid] = {
            "official_descriptor": ref(prior), "public_instruction": staged.relative_to(work).as_posix(),
            "public_instruction_sha256": digest(staged), "adapter": task["adapter"],
            "oracle_baseline": "REQUIRES_POST_FREEZE_SEALED_VALIDATION",
            "paired_trial_order": task["paired_order"], "expected_trials": 6,
            "raw_inputs_are_not_mounted": True,
        }
    harbor = LAB / ".external/harbor-full/src/harbor"
    require(harbor.is_dir(), "Editable Harbor source missing")
    put(work / "evidence/harbor_source.json",
        {p.relative_to(harbor).as_posix(): digest(p) for p in sorted(harbor.rglob("*"))
         if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}, frozen=True)
    stub = {
        "batch_id": batch["batch_id"], "cohort_sha256": digest(work / MANIFEST),
        "profile_sha256": digest(REVIEW_RUN / "profile.json"),
        "runtime_overlay_sha256": digest(work / "evidence/runtime_overlay.v2.json"),
        "model": model_cfg, "expected_response_model": expected_response_model, "endpoint": endpoint,
        "budget": budget_cfg, "repeats_per_arm": repeats_per_arm,
        "control_image": runtime["control_image"], "agent_image": runtime["agent_image"],
        "oracle_image": runtime["oracle_image"], "tasks": expected_cases,
        **({"protocol_config": protocol_config} if protocol_config else {}),
        "data_scope": {"allow": ["frozen public instruction", "common native prompt", "single assigned Skill package or DirectDoc version",
                                  "same Trial history and terminal results", "generated code owned by the same Trial"],
                       "deny": ["credentials in body", "Oracle contents and expected results", "peer arm", "historical trajectories"]},
        "directdoc": {"repeats_per_condition": 1, "treatments": ["D0", "D1", "D2"],
                      "paths": ["DirectDoc", "Anything2Skill"], "scope": "full bytes, no truncation",
                      "reserve": "real token count in the frozen native encoder plus prompt overhead"},
        "status": "PREREGISTERED_NOT_AUTHORIZED",
    }
    put(work / SCOPE, stub, frozen=True)
    return stub


def authorized_release(work, index):
    """Verify a program-compiled queue against the user's existing batch authorization."""
    plan = read(work / SCOPE)
    grant_file = work / BATCH_SCOPE
    grant = read(grant_file)
    batch = frozen_batch(work)
    cohort_hash = digest(work / MANIFEST)
    prereg_hash = digest(work / SCOPE)
    proof = work / "authorizations" / PureWindowsPath(grant["consent"]["path"]).name
    require(grant["status"] == "HUMAN_APPROVED" and grant["same_configured_accounts"] is True
            and grant["batch_id"] == index["batch_id"] == plan["batch_id"] == batch["batch_id"]
            and grant["cohort_sha256"] == plan["cohort_sha256"] == cohort_hash
            and grant["preregistration_sha256"] == index["preregistration_sha256"] == prereg_hash
            and digest(proof) == grant["consent"]["sha256"], "B2 consent, cohort or preregistration changed")
    budget = plan["budget"]
    expected_endpoint = plan.get("endpoint", ENDPOINT)
    max_requests = budget.get("max_requests")
    require(bool(expected_endpoint) and type(max_requests) is int and 1 <= max_requests <= 20
            and grant["retry_limit"] == budget["num_retries"] == 0, "B2 endpoint or retry budget changed")
    tasks = {t["task_id"]: t for t in batch["tasks"]}
    seen, totals = set(), {"ab": 0, "pilot": 0}
    for release in index["releases"]:
        tid, kind = release["task_id"], release["kind"]
        require(tid in tasks and kind in ("ab", "baseline", "d0", "d1", "d2"), "Unknown B2 release")
        task = tasks[tid]
        pilot = kind.startswith("d")
        ident = (tid, kind if pilot else "main")
        expected_name = task["case_id"].removeprefix("case") + "-" + kind
        position = f"downstream_runs/{tid}/{expected_name}/skill_use_contract.json"
        require(ident not in seen and release["path"] == position
                and (not pilot or kind.upper() in task["generation_runs"] and "pilot" in task["review"]),
                "Duplicate or out-of-scope B2 release")
        seen.add(ident)
        path = within(work, position)
        require(digest(path) == release["sha256"], "Compiled downstream inputs changed")
        trial_plan = read(path)
        repeat = 2 if pilot else (6 if kind == "ab" else 3)
        require(trial_plan["task_id"] == tid and trial_plan["kind"] == kind
                and trial_plan["version"] == (kind.upper() if pilot else "D0")
                and trial_plan["budget"] == budget and len(trial_plan["order"]) == repeat
                and trial_plan["global_http_limit"] == release["requests"] == repeat * budget["max_requests"]
                and trial_plan["data_scope"] == plan["data_scope"], "Compiled Trial scope or caps changed")
        totals["pilot" if pilot else "ab"] += release["requests"]
    max_ab_cap = grant.get("max_ab_requests", 720)
    max_pilot_cap = grant.get("max_pilot_requests", 180)
    require(type(max_ab_cap) is int and type(max_pilot_cap) is int
            and totals["ab"] <= max_ab_cap
            and totals["pilot"] <= max_pilot_cap
            and sum(totals.values()) == index["total_requests"], "Compiled release exceeds authorized B2 request caps")
    return grant_file, proof


def docker_path(path):
    path = Path(path).resolve()
    if os.name != "nt":
        return path.as_posix()
    require(path.drive.upper() == "D:", "The B2 controller uses its approved D-drive mounts")
    return "/run/desktop/mnt/host/d/" + path.as_posix()[3:]


def command(work, action, *parameters):
    plan = read(work / SCOPE)
    path = docker_path(work)
    code = docker_path(Path(__file__).resolve().parent)
    sgb = docker_path(LAB / ".external/skillgenbench/5a8bd61d")
    harbor = docker_path(LAB / ".external/harbor-full/src")
    # Only a trusted controller has the Docker socket. Agent and candidate mounts are separately checked.
    args = ["docker", "run", "--rm", "--pull", "never", "--network", "bridge" if action == "launch" else "none",
            "--security-opt", "no-new-privileges=true", "--label", f"autoskill.batch={plan['batch_id']}",
            "--mount", "type=volume,source=harbor-p0-venv-2de4605-py313,target=/opt/harbor-venv,readonly",
            "--mount", "type=bind,source=/run/host-services/docker.proxy.sock,target=/var/run/docker.sock,readonly",
            "--mount", f"type=bind,source={path},target={path}",
            "--mount", f"type=bind,source={code},target={code},readonly",
            "--mount", f"type=bind,source={harbor},target={harbor},readonly",
            "--mount", f"type=bind,source={sgb},target=/opt/sgb-pinned,readonly",
            "--env", f"PYTHONPATH={path}:{path}/src",
            "--env", f"TIKTOKEN_CACHE_DIR={path}/data/tokenizer", "--env", "LITELLM_LOCAL_MODEL_COST_MAP=True",
            "--env", "LITELLM_TELEMETRY=False", "--env", "OTEL_SDK_DISABLED=true",
            "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "LITELLM_LOG=ERROR"]
    normal = [code + "/native_b2.py", path, action, *parameters]
    python = "/opt/harbor-venv/bin/python"
    if action == "launch":
        relay = ("import os,sys; k=sys.stdin.readline().strip(); assert k; "
                 "os.environ['ZHIZENGZENG_API_KEY']=k; os.environ['B2_ALLOW_PAID']='1'; "
                 "os.execv(sys.executable,[sys.executable,'-B',*sys.argv[1:]])")
        args.insert(2, "-i")
        return [*args, STACK, python, "-B", "-c", relay, *normal]
    return [*args, STACK, python, "-B", *normal]


def run_native(work, action, *parameters):
    args = command(work, action, *parameters)
    if action == "launch":
        key = os.environ.get("ZHIZENGZENG_API_KEY")
        require(key, "Run under the existing Invoke-ProjectCredential.ps1 -Action wrapper")
        result = subprocess.run(args, input=(key + "\n").encode("ascii"))
    else:
        result = subprocess.run(args, stdin=subprocess.DEVNULL)
    require(result.returncode == 0, f"B2 native {action} controller stopped with exit {result.returncode}")
