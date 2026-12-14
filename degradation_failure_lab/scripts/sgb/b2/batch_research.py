"""B2 command line. Offline work is the default; paid releases require exact grants."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

from common import BATCH, CHECKPOINT, MANIFEST, WORK, checked, digest, frozen_batch, md, read, require, serial

START = Path(__file__).resolve()
OUTPUTS = (
    "00_B2研究进度总览.md", "01_SGB全部候选任务清单.csv", "02_新增20任务筛选依据与分层结果.md",
    MANIFEST, "04_上游Anything2Skill批量生成结果.csv", "05_全部知识单元与源文证据映射.csv",
    "06_知识完整性与知识关系审计报告.md", "07_各阶段知识损失统计.csv",
    "08_联合修复资格判定表.csv", "09_联合修复知识清单与版本差异.json",
    "10_批量下游真实实验结果.csv", "11_逐测试用例配对结果.csv", "12_全部任务失败归因矩阵.csv",
    "13_文档退化实验设计与样本清单.md", "14_DirectDoc与Skill六组对照结果.csv",
    "15_全部实验预算与实际费用统计.csv", "16_B2二十任务综合研究报告.md",
    "17_B2后续自动化方法设计建议.md", CHECKPOINT, "19_B2全部实验执行命令.md",
)


def commands(work):
    from upstream import CONTRACT
    from downstream import SCOPE
    p, tree = str(START), str(work)
    lines = [
        "# B2 执行命令", "",
        "在 PowerShell 中使用绝对路径。以下命令以当前冻结工作区为参数。无真实授权时可完整运行离线阶段。", "",
        "~~~powershell",
        f"$b2Entry = '{p}'", f"$b2Work = '{tree}'",
        "& 'D:/anoconda1/python.exe' -B $b2Entry run-all --work $b2Work",
        "& 'D:/anoconda1/python.exe' -B $b2Entry status --work $b2Work",
        "& 'D:/anoconda1/python.exe' -B $b2Entry validate --work $b2Work",
        "& 'D:/anoconda1/python.exe' -B $b2Entry smoke --work $b2Work",
        "& 'D:/anoconda1/python.exe' -B $b2Entry compile-downstream --work $b2Work",
        "~~~", "",
        "可独立调用 discover、select、prepare、degradation、audit、repair、attribution、report。"
        "已冻结或成功的阶段根据 SHA256 与完成凭证复用。若发现已启动但未收尾的付费目录，重新进入前需要对照原日志和账本裁决。", "",
        "## 真实生成", "",
        f"合同 {tree}/{CONTRACT}，SHA256 {digest(work / CONTRACT)}。"
        "程序读取既有授权和冻结的任务、请求与 Token 上限，并记录执行源码。"
        "两个阶段分别使用 clean、degraded，均沿用 DeepSeek 直接接口。未提供的实际费用记为 UNKNOWN。", "",
        "~~~powershell",
        "& 'D:/anoconda1/python.exe' -B $b2Entry generate --work $b2Work --phase clean",
        "& 'D:/anoconda1/python.exe' -B $b2Entry generate --work $b2Work --phase degraded",
        "& 'D:/anoconda1/python.exe' -B $b2Entry resume --work $b2Work --phase clean",
        "~~~", "",
        "## 语义、修复与评分", "",
        "生成后运行 audit。分析者在 reviews/<run_id>.json 提交 reviewer、original_seal_sha256、"
        "stage_files_sha256 和 judgments。各 knowledge_id 的 stages 填 source、window、support、draft、spec、registration、final。"
        "每层需要状态、理由和可核实的实体 ids。缺失项登记已核查范围。",
        "联合修复文件 repairs/<run_id>.json 提交 reviewer、source_only、original_seal_sha256、patches、exclusions。"
        "每个 patch 包含原有 skill_id、knowledge_id、原文哈希与行号、before、after 和理由。修复程序逐字绑定正文范围与文件身份。",
        "原始/联合修复冻结后，使用本地独立正负控制执行 calibrate --task TASK --positive RELATIVE.py --negative RELATIVE.py。"
        "按原版评分入口验证正负样本。随后提交 verification/<task_id>.json，绑定原文与 Skill 封存证据、"
        "覆盖裁决和防泄漏审核、评分器字节、校准回执。代码库任务仍需要具体的对象或路径观察接口。",
        f"下游预登记 {tree}/{SCOPE}。compile-downstream 会输出按当前评审状态生成的冻结合同汇总。"
        "程序依据 authorizations/b2_batch_scope.json 的既有授权核对合格队列、预算及数据范围。", "",
        "~~~powershell",
        "& 'D:/anoconda1/python.exe' -B $b2Entry repair --work $b2Work",
        "& 'D:/anoconda1/python.exe' -B $b2Entry compile-downstream --work $b2Work",
        "& 'D:/AS/AutoSkill-main/degradation_failure_lab/scripts/Invoke-ProjectCredential.ps1' -Action {",
        "    & 'D:/anoconda1/python.exe' -B $b2Entry evaluate --work $b2Work",
        "}",
        "~~~", "",
        "evaluate 自动编译并复用合格实验。可用 --release 指定已有汇总。"
        "在凭据包装器下可用 run-all --execute-authorized 接续已授权阶段。"
        "真实执行后可在 attribution/<task_id>.json 登记失败证据。",
    ]
    md(work / OUTPUTS[-1], "\n".join(lines))


def verify(work):
    from upstream import CONTRACT, validate_prepared
    from downstream import SCOPE
    from review import catalogue, body_repair
    from results import classify_pair

    batch = frozen_batch(work)
    for path in OUTPUTS:
        p = work / path
        require(p.is_file() and p.stat().st_size > 5, f"Missing B2 deliverable: {path}")
    rows = batch["tasks"]
    require(len({t["task_id"] for t in rows}) == len(rows) == len({t["family_id"] for t in rows}), "Duplicate task or Family")
    require(not any(t["b1_duplicate"] or t["holdout"] for t in rows), "Excluded task in cohort")
    require(len({t["source_bundle_id"] for t in rows}) == len(rows), "Repeated source bundle in cohort")
    require(sum("pilot" in row["review"] for row in rows)==5, "Five planned degradation samples required")
    plan = read(work / CONTRACT)
    dataset = read(work / "evidence/inventory.json")
    with (work / OUTPUTS[1]).open(encoding="utf-8-sig", newline="") as handle:
        index = list(csv.DictReader(handle))
    require(len(index) == dataset["counts"]["tasks"] and sum(x["disposition"] == "SELECTED" for x in index) == len(rows),
            "CSV and frozen task index disagree")
    for name, item in plan["code"].items():
        current = Path(item["path"])
        original = work / "evidence/generation_controllers" / item["sha256"] / name
        checked(item if digest(current) == item["sha256"] else {**item, "path": str(original)})
    for item in plan["runs"].values():
        validate_prepared(Path(item["config"]["path"]).parent, item)
    degraded = read(work / "evidence/degradation_manifest.json")["samples"]
    for sample in degraded:
        sha = {digest(checked(value["file"])) for value in sample["versions"].values()}
        require(len(sha)==3, "Degradation sample hashes drifted")
    for name, source in read(work / "evidence/runtime_overlay.v2.json")["files"].items():
        require(digest(work / name) == source, f"Downstream runtime source changed: {name}")
    count = sum(map(len, catalogue(work).values()))
    require(count and read(work / SCOPE)["cohort_sha256"] == digest(work / MANIFEST), "Missing semantic catalogue or downstream scope")
    raw = b"---\nname: \"example\"\n---\nFirst rule.\nSecond rule.\n"
    fixed = body_repair(raw, [("First rule.", "First condition restored.")])
    require(fixed == raw.replace(b"First rule.", b"First condition restored."), "Body-only repair control")
    require(classify_pair("FAIL", "PASS") == "FAIL_TO_PASS" and
            classify_pair(None, "PASS") == "UNKNOWN_UNPAIRED", "Scoring classification control")
    for path in START.parent.glob("*.py"):
        compile(path.read_bytes(), str(path), "exec")
    return {"status": "PASS", "batch_id": batch["batch_id"], "candidate_rows": len(index),
            "by_stratum": dict(Counter(t["stratum"] for t in rows)), "source_units": count,
            "prepared_runs": len(plan["runs"]), "degradation_arms": len(degraded)*6,
            "deliverables": len(OUTPUTS), "model_requests": "NONE_FROM_VALIDATION"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("discover", "select", "prepare", "degradation", "audit", "repair", "generate",
        "resume", "calibrate", "compile-downstream", "evaluate", "attribution", "report", "status", "validate", "run-all", "smoke"))
    parser.add_argument("--work", type=Path, default=WORK)
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--phase", choices=("clean", "degraded"), default="clean")
    parser.add_argument("--execute-authorized", action="store_true")
    parser.add_argument("--release")
    parser.add_argument("--task")
    parser.add_argument("--positive")
    parser.add_argument("--negative")
    args = parser.parse_args()
    require(args.work.is_absolute(), "Use an explicit absolute B2 work path")
    work = args.work.resolve()
    if args.action == "status":
        result = read(work / CHECKPOINT) if (work / CHECKPOINT).is_file() else {
            "batch_id": BATCH, "frozen_tasks": len(frozen_batch(work)["tasks"]) if (work / MANIFEST).is_file() else 0}
    elif args.action == "validate":
        result = verify(work)
    else:
        from cohort import discover, select
        from upstream import CONTRACT, degradation, generate, prepare
        from downstream import BATCH_SCOPE, SCOPE, prepare as downstream_prepare, run_native
        from review import repair, audit
        from results import downstream_results, reports
        work.mkdir(parents=True, exist_ok=True)

        def prepared():
            upstream = read(work / CONTRACT) if (work / CONTRACT).is_file() else prepare(work)
            downstream = read(work / SCOPE) if (work / SCOPE).is_file() else downstream_prepare(work)
            return {"generation": len(upstream["runs"]), "downstream": len(downstream["tasks"])}

        action = args.action
        lock_name = ".b2-degraded.lock" if action in ("generate", "resume") and args.phase == "degraded" else ".b2.lock"
        with serial(work, lock_name):
            if action == "discover":
                result = discover(work)["counts"]
            elif action == "select":
                result = len(select(work, args.count)["tasks"])
            elif action == "degradation":
                result = len(degradation(work))
            elif action == "prepare":
                result = prepared()
            elif action == "audit":
                result = audit(work)[0]["coverage"]
            elif action == "repair":
                result = repair(work)
            elif action in ("generate", "resume"):
                generated = generate(work, args.phase)
                result = {"phase": args.phase, "runs": len(generated),
                          "isolated": {key: value["status"] for key, value in generated.items() if "status" in value}}
                if (work / "evidence/semantic_audit.json").is_file():
                    result["summary"] = reports(work)["summary"]
            elif action in ("smoke", "compile-downstream"):
                run_native(work, "smoke" if action == "smoke" else "compile")
                result = {"stage": action, "model_requests": 0}
            elif action == "calibrate":
                require(args.task and bool(args.positive) == bool(args.negative),
                        "Provide a task and, when using explicit controls, both candidates")
                controls = [args.positive, args.negative] if args.positive else []
                run_native(work, "calibrate", args.task, *controls)
                result = {"stage": action, "model_requests": 0}
            elif action == "evaluate":
                require(not (args.release and args.task), "Supply either a release or a task filter")
                selection = ["--task", args.task] if args.task else ([args.release] if args.release else [])
                run_native(work, "launch", *selection)
                result = reports(work)["summary"]
            elif action == "attribution":
                result = downstream_results(work, frozen_batch(work))[2]
            elif action == "report":
                repair(work)
                commands(work)
                result = reports(work)["summary"]
            else:
                if not (work / MANIFEST).is_file():
                    select(work, args.count)
                prepared()
                if args.execute_authorized and (work / "authorizations/generation.json").is_file():
                    for phase in read(work / "authorizations/generation.json")["phases"]:
                        if phase == "degraded":
                            with serial(work, ".b2-degraded.lock"):
                                generate(work, phase)
                        else:
                            generate(work, phase)
                repair(work)
                commands(work)
                if args.execute_authorized and (work / BATCH_SCOPE).is_file():
                    run_native(work, "launch", *([args.release] if args.release else []))
                result = reports(work)["summary"]
                if not args.execute_authorized:
                    verify(work)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, FileNotFoundError, FileExistsError) as error:
        print(str(error), file=sys.stderr)
        raise SystemExit(2)
