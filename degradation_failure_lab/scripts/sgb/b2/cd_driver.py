"""Compile, validate and launch the hash-bound B2 C/D full-bank scope."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

from common import MANIFEST, digest, read, require, within
import native_b2 as native


def checked_scope(work):
    scope = read(work / "evidence/cd_scope.json")
    tasks = scope["tasks"]
    require(len(tasks) == 7 and len({x["task_id"] for x in tasks}) == 7
            and sum(x["subject_count"] for x in tasks) == 275
            and sum(x["changed_count"] for x in tasks) == 85
            and scope["trials"] == 42 and scope["http_cap"] == 252 and scope["retry_limit"] == 0,
            "C/D release size or budget differs")
    for row in tasks:
        pairs = row["paired_seeds"]
        require(len(row["order"]) == len(pairs) == 6 and set(row["order"]) == set(pairs)
                and all(pairs[f"P0{n}C"] == pairs[f"P0{n}D"] for n in (1, 2, 3)), "C/D paired seed/order")
        for arm, files in row["banks"].items():
            package = work / "cd_banks" / row["case"] / arm
            require({(package / p).relative_to(work).as_posix(): h for p, h in native.inventory(package).items()}
                    == files and len(files) == row["subject_count"], "full C/D source bank changed")
        require(set(row["banks"]) == {"C", "D"}, "both treatment banks required")
    return scope


def compile_all(work, scope):
    plan = native.read(work / native.SCOPE)
    cohort = {x["task_id"]:x for x in read(work / MANIFEST)["tasks"]}
    releases = []
    for row in scope["tasks"]:
        case, tid = row["case"], row["task_id"]
        output = work / "downstream_runs" / tid / (case + "-cd")
        source = work / "cd_banks" / case
        conditions = {label: "OriginalSkill" if label.endswith("C") else "ImprovedSkill" for label in row["order"]}
        seal = within(work, row["original_seal_path"])
        contract = native.project(work, output, cohort[tid], conditions, "cd", plan,
            (within(work, row["oracle_path"]), row["oracle_expected_case_count"], ""),
            {"OriginalSkill":source / "C", "ImprovedSkill":source / "D"},
            (within(work, row["case_run"]), seal.parent / "A", seal),
            pair_seeds=row["paired_seeds"], selection_mode=scope.get("selection_mode"))
        val = read(contract)
        require(val["task_path"] == row["task_path"] and val["oracle_path"] == row["oracle_path"]
                and val["global_http_limit"] == 36 and val["order"] == row["order"]
                and len(val["provided_skill_ids"]) == row["subject_count"], "C/D compiled scope differs")
        for label, trial in val["trials"].items():
            arm = label[-1]
            m = read(within(work, trial["manifest_path"]))
            prefix = f"cd_banks/{case}/{arm}/skills/"
            require(m["files"] == {p.removeprefix(prefix):h for p,h in row["banks"][arm].items()},
                    "C/D staged package differs from frozen arm")
        releases.append(dict(task_id=tid, kind="cd", path=contract.relative_to(work).as_posix(),
                             sha256=digest(contract), requests=36))
        print(case,"compiled","trials",len(val["order"]),"skills per arm",len(val["provided_skill_ids"]),flush=True)
    return native.ordered(work / "evidence/cd_releases.json", dict(
        batch_id=scope["batch_id"], releases=releases, pending={}, total_requests=252,
        scope_sha256=digest(work / "evidence/cd_scope.json")))


def launch(work, scope, case):
    index_path = work / "evidence/cd_releases.json"
    release = read(index_path)
    approval_path = work / "authorizations/cd_user_approval.json"
    approval = read(approval_path)
    gate = work / "evidence/cd_offline_acceptance.json"
    acceptance = read(gate)
    require(approval == {"status":"HUMAN_APPROVED", "quoted_instruction":"那就修改了启动啊",
        "batch_id":scope["batch_id"], "release_sha256":digest(index_path),
        "acceptance_sha256":digest(gate), "trial_count":42, "max_requests":252, "retry_limit":0}
        and acceptance["status"] == "PASS" and acceptance["release_sha256"] == digest(index_path)
        and acceptance["real_model_requests"] == 0 and len(acceptance["cases"]) == 7,
        "C/D authorization and native offline preflight must bind this exact release")
    require(release["scope_sha256"] == digest(work / "evidence/cd_scope.json")
            and release["batch_id"] == scope["batch_id"] and len(release["releases"]) == 7
            and sum(x["requests"] for x in release["releases"]) == 252,
            "C/D approval references a different release or cap")
    task = next(x for x in scope["tasks"] if x["case"] == case)
    selected = next(x for x in release["releases"] if x["task_id"] == task["task_id"])
    require(selected["kind"] == "cd" and selected["requests"] == 36, "C/D task budget differs")
    require(digest(within(work, selected["path"])) == selected["sha256"], "C/D contract changed")
    one = native.ordered(work / f"evidence/cd_launch_{case}.json", dict(
        batch_id=scope["batch_id"], releases=[selected], pending={}, total_requests=36,
        full_release_sha256=digest(index_path), acceptance_sha256=digest(gate)))
    out = within(work, selected["path"]).parent
    require(not any((out/p).exists() for p in ("trials","budget.sqlite3","batch.started","authorization.json")),
            "C/D prior run state already exists")
    with (out/"cd_launch.started").open("x") as stream:
        stream.write(selected["sha256"]+"\n")
    def approved(root, index):
        require(root == work and index == read(one) and index["full_release_sha256"] == digest(index_path)
                and digest(gate) == approval["acceptance_sha256"], "C/D launch scope changed")
        return approval_path, gate
    with patch.object(native, "authorized_release", approved):
        native.launch_batch(work, one.relative_to(work).as_posix())
    require(any((out / p).is_file() for p in ("completion_receipt.json","task_stop.json")),
            "C/D did not reach a terminal receipt")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    experiment = checked_scope(root)
    native.proof_check(root)
    if sys.argv[2] == "compile":
        compile_all(root, experiment)
    elif sys.argv[2] == "launch":
        launch(root, experiment, sys.argv[3])
    else:
        raise ValueError("unknown C/D action")

