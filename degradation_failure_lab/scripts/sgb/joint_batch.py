"""Serial, contract-bound SGB joint-repair batch entry."""
import argparse
from hashlib import sha256
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
import subprocess
import shutil


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked(record):
    path = Path(record["path"])
    require(digest(path) == record["sha256"], f"Changed freeze: {path}")
    return path


def release_contract(row):
    path = checked(row["release"]["contract"])
    app_file = checked(row["release"]["application"])
    contract, application = read(path), read(app_file)
    require(contract["status"] == "FROZEN_WAITING_HUMAN_AUTHORIZATION" and contract["live_ready"] is True,
            "Review-only contract")
    require(row["task_id"] == contract["task_id"] == application["task_id"] and
            row["experiment_id"] == contract["experiment_id"] == application["experiment_id"] == path.parent.name and
            application["contract_sha256"] == row["release"]["contract"]["sha256"] and
            application["approved"] is False and contract["order"] == row["order"],
            "Application does not bind the frozen experiment")
    require(contract["global_http_limit"] == 36 and contract["budget"]["max_requests"] == 6 and
            contract["budget"]["num_retries"] == 0 and len(set(row["order"])) == 6, "Budget/order changed")
    local_root = Path(__file__).resolve().parents[2]
    runtime = row["release"]["overlay_files"]
    for rel, expected in contract["inputs"].items():
        p = checked(runtime[rel]) if rel in runtime else (local_root / rel).resolve()
        require(p.is_relative_to(local_root) or rel in runtime, f"Input path escapes project: {rel}")
        require(digest(p) == expected, f"Changed execution asset: {p}")
    for record in row["release"]["host_dependencies"]:
        checked(record)
    return path.parent, contract


def grant_for(document, experiment_id):
    if "task_grants" in document:
        selected=document["task_grants"].get(experiment_id)
        require(selected is not None,"This run has no authorization in the batch approval")
        return {**selected,"status":document["status"],
                "gateway_account_risk_accepted":document["gateway_account_risk_accepted"],
                "authorization_message":document["authorization_message"]}
    return document


def approval(row, policy_dir):
    path = policy_dir if policy_dir.suffix.lower()==".json" else policy_dir/(row["experiment_id"]+".json")
    if not path.is_file():
        return None
    grant = grant_for(read(path),row["experiment_id"])
    release = row["release"]
    app = read(checked(release["application"]))
    expected = {"status":"HUMAN_APPROVED","task_id":row["task_id"],"experiment_id":row["experiment_id"],
                "contract_sha256":release["contract"]["sha256"],
                "authorization_request_sha256":release["application"]["sha256"],
                "request_scope_sha256":app["request_scope_sha256"],
                "max_requests":36,"max_requests_per_trial":6,"automatic_retries":0,
                "gateway_account_risk_accepted":True}
    require(all(grant.get(k) == v for k,v in expected.items()), f"Invalid independent authorization: {path}")
    evidence = checked(grant["authorization_message"])
    text = evidence.read_text(encoding="utf-8-sig")
    for exact in (expected["experiment_id"], expected["contract_sha256"], expected["authorization_request_sha256"]):
        require(exact in text, f"Human authorization text does not bind {expected['experiment_id']}")
    return path


def terminal(out, contract):
    started = out / "batch.started"
    receipt = out / "launch_completion_receipt.json"
    if not started.exists() and not receipt.exists():
        return False
    require(started.is_file() and receipt.is_file(), f"Prior partial or uncertain run: {out}")
    result = read(receipt)
    require(result["status"] == "COMPLETED" and result["experiment_id"] == contract["experiment_id"] and
            result["contract_sha256"] == digest(out / "skill_use_contract.json") and
            result["order"] == contract["order"] and not result["halt"], f"Prior run stopped: {out}")
    require(digest(out / "batch_results.json") == result["batch_results_sha256"], "Prior result hash drift")
    data = read(out / "batch_results.json")
    require([x["label"] for x in data["results"]] == contract["order"] and
            all(x["infra_ok"] and x["oracle"]["status"]=="SCORED" for x in data["results"]),
            "Each completed Trial must have formal scoring")
    require(0 < result["http_attempts"] <= 36, "Invalid terminal accounting")
    with sqlite3.connect((out / "budget.sqlite3").as_uri() + "?mode=ro",
                         uri=True) as ledger:
        states = list(ledger.execute("SELECT arm,state FROM arms ORDER BY rowid"))
        attempts, = ledger.execute("SELECT count(*) FROM attempts").fetchone()
    require(states == [(label, "DONE") for label in contract["order"]] and
            attempts == result["http_attempts"], "Terminal ledger and receipt disagree")
    return True


def assess(plan, grants, *, check):
    require(plan["schema"] in ("joint-batch-plan-v1","joint-batch-plan-v2"),"Unsupported batch configuration")
    order = plan["sequence"]
    require(len(set(order)) == len(order) and set(order) <= set(plan["tasks"]), "Duplicate or missing task")
    experiment_ids = [plan["tasks"][n]["experiment_id"] for n in order]
    require(len(set(experiment_ids)) == len(order), "Each experiment requires a separate identity and ledger")
    results, ready = {}, []
    for name in order:
        row = plan["tasks"][name]
        try:
            a,b=(row["skills"][arm] for arm in "AB")
            public,oracle=row["public"],row["oracle"]
            if not (isinstance(a,dict) and isinstance(b,dict) and isinstance(public,list)
                    and isinstance(oracle,dict) and set(a)==set(b) and a):
                raise TypeError("Unequal or malformed directed Skill and task file list")
        except (KeyError,TypeError) as error:
            results[name]={"status":"TASK_CONFIG_INVALID","reason":str(error)}
            continue
        if check:
            try:
                for item in [*a.values(),*b.values(),*public,oracle]:
                    checked(item)
            except FileNotFoundError as error:
                results[name]={"status":"TASK_FILE_MISSING","reason":str(error.filename)}
                continue
        if "release" not in row:
            for item in row["public"]+[row["oracle"]]:
                if check:
                    checked(item)
            results[name] = {"status":row["status"], "reason":row.get("reason")}
            continue
        if not check:
            results[name] = {"status":"FROZEN", "experiment_id":row["experiment_id"]}
            continue
        try:
            out, contract = release_contract(row)
        except FileNotFoundError as error:
            directory=Path(row["release"]["contract"]["path"]).parent
            task_files=[Path(v["path"]) for v in row["public"]+[row["oracle"]]]
            missing=Path(error.filename).resolve() if error.filename else None
            require(missing is not None and (missing.is_relative_to(directory) or missing in task_files),
                    f"Required shared file is unavailable: {missing}")
            results[name]={"status":"TASK_FILE_MISSING","reason":str(missing)}
            continue
        receipt=out/"launch_completion_receipt.json"
        if receipt.is_file() and read(receipt)["status"]=="STOPPED":
            recorded=read(receipt)
            require(recorded["contract_sha256"]==row["release"]["contract"]["sha256"],"Stopped receipt identity changed")
            failure=recorded.get("failure") or {"category":"PRIOR_STOP","scope":"batch"}
            results[name]={"status":"STOPPED_SKIP","failure":failure}
            require(failure["scope"]=="task",f"Prior shared/uncertain stop requires reconciliation: {out}")
            continue
        if terminal(out,contract):
            results[name]={"status":"COMPLETED_SKIP","experiment_id":row["experiment_id"]}
            continue
        grant=approval(row,grants)
        if grant is None:
            results[name]={"status":"WAITING_HUMAN_AUTHORIZATION","experiment_id":row["experiment_id"]}
            continue
        activation=out/"activation_receipt.json"
        if activation.is_file():
            proof=read(activation)
            require(proof["ledger_sha256_before_launch"]==digest(out/"budget.sqlite3") and
                    proof["grant_sha256"]==digest(grant) and
                    not any((out/p).exists() for p in ("launch_receipt.json","trials","outcomes","wire")),
                    f"Activation has already entered execution or changed: {out}")
            results[name]={"status":"READY_TO_LAUNCH","experiment_id":row["experiment_id"]}
        else:
            require(not (out/"budget.sqlite3").exists(),f"Incomplete activation found: {out}")
            results[name]={"status":"AUTHORIZED_READY","experiment_id":row["experiment_id"]}
        ready.append((name,grant))
    return results, ready


def run(plan_file, plan, grants, output):
    results, ready = assess(plan, grants, check=True)
    if not ready:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return
    from joint_batch_report import report
    stamp = datetime.now(timezone(timedelta(hours=8))).strftime("%Y%m%d-%H%M%S-%f")
    target = (output or plan_file.parent/("results_after_"+stamp)).resolve()
    require(not target.exists(), "Batch report path must be fresh")
    launch_script = checked(plan["native_launcher"])
    shell=shutil.which("pwsh")
    require(shell,"PowerShell 7 is required for the credential relay and Windows argument handling")
    lock = Path(plan.get("execution_lock", plan_file.parent/"joint-batch.lock"))
    with lock.open("x", encoding="utf-8") as stream:
        stream.write("Batch is in progress or needs reconciliation after interruption.\n")
    try:
        for name, grant in ready:
            row = plan["tasks"][name]
            args = [shell,"-NoProfile","-NonInteractive","-File",str(launch_script),"-Plan",str(plan_file),"-Task",name,
                    "-Grant",str(grant),"-ContractSha",row["release"]["contract"]["sha256"],
                    "-ApplicationSha",row["release"]["application"]["sha256"],"-GrantSha",digest(grant)]
            out=Path(row["release"]["contract"]["path"]).parent
            phases=("Launch",) if (out/"activation_receipt.json").is_file() else ("Activate","Launch")
            try:
                for phase in phases:
                    subprocess.run(args+["-Phase",phase],check=True)
            except subprocess.CalledProcessError:
                receipt=out/"launch_completion_receipt.json"
                failure=(read(receipt).get("failure") if receipt.is_file() else None)
                results[name]={"status":"STOPPED","failure":failure}
                if failure and failure["scope"]=="task":
                    continue
                raise
            out,contract=release_contract(row)
            require(terminal(out,contract),f"Run has no valid terminal evidence: {name}")
            results[name]={"status":"COMPLETED","experiment_id":row["experiment_id"]}
    finally:
        lock.unlink()
        try:
            report(plan,target,results)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as error:
            # Official outcomes have already been written by the native scorer.
            results["report"]={"status":"REPORT_INCOMPLETE","error":str(error)}
            print(json.dumps(results,ensure_ascii=False,indent=2),flush=True)
    print(json.dumps({"tasks":results,"report":str(target)},ensure_ascii=False,indent=2))


def configuration(path):
    plan=read(path)
    if plan.get("schema")!="joint-batch-plan-v2":
        return plan
    limits=plan["limits"]
    require(plan["repeats_per_arm"]==3 and limits["per_trial"]==6 and limits["requests"]==36 and
            limits["retries"]==0 and limits["batch_requests"]==len(plan["sequence"])*limits["requests"],
            "Configured trial or budget envelope changed")
    require(sum(plan["tasks"][n].get("carried_requests",0) for n in plan["sequence"])==limits["carried_requests"] and
            limits["new_requests"]+limits["carried_requests"]==limits["batch_requests"],
            "Cumulative budget does not account for prior reservations")
    approval_file=Path(plan["batch_approval"])
    if approval_file.is_file():
        evidence=read(approval_file)
        require(evidence["batch_id"]==plan["batch_id"] and evidence["configuration_sha256"]==digest(path) and
                evidence["status"]=="HUMAN_APPROVED","Batch approval does not match the active configuration")
    return plan


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan","check","run","resume","report"))
    parser.add_argument("--config", type=Path, default=Path("experiment_config.json"))
    parser.add_argument("--grants", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    path = args.config.resolve(strict=True)
    plan=configuration(path)
    grants=(args.grants or path.parent/"authorizations").resolve()
    if plan["schema"]=="joint-batch-plan-v2":
        require(args.grants is None,"Use the single approval bound by the batch configuration")
        grants=Path(plan["batch_approval"])
    if args.action in ("run","resume"):
        preferred=Path(plan["results_directory"]) if plan.get("results_directory") else None
        run(path,plan,grants,args.output or (preferred if preferred and not preferred.exists() else None))
    elif args.action == "report":
        from joint_batch_report import report
        require(args.output is not None, "A fresh --output path is required")
        report(plan, args.output.resolve())
    else:
        results, _ = assess(plan, grants, check=args.action=="check")
        print(json.dumps({"counts":plan["totals"],"queue":results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
