"""Shared B2 file conventions. All mutable state belongs to the selected B2 workspace."""
import csv
import json
import os
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

LAB = Path(__file__).resolve().parents[3]
REPO = LAB.parent
WORK = Path(r"D:\ASdoc\2026-12-13_B2二十任务扩展")
BATCH = "B2-20261213-SGB-5a8bd61d"
BEIJING = timezone(timedelta(hours=8))
MANIFEST = "03_新增20任务冻结实验清单.json"
CANDIDATES = "01_SGB全部候选任务清单.csv"
CHECKPOINT = "18_research_checkpoint.json"
STRATA = {
    "api": "参数、配置和 API",
    "table": "表格与结构化知识",
    "condition": "多条件与判断规则",
    "procedure": "操作流程与步骤依赖",
    "priority": "多规则、优先级与例外",
}
SEED = 20261213


def require(test, reason):
    if not test:
        raise ValueError(reason)


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def stamp():
    return datetime.now(BEIJING).isoformat(timespec="seconds")


def read(path):
    return json.loads(Path(path).read_bytes())


def jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8-sig").splitlines() if line.strip()]


def encoded(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode()


def write(path, data, *, frozen=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if frozen and path.exists():
        require(path.read_bytes() == data, f"Frozen file differs: {path}")
        return path
    temporary = path.with_name(path.name + "." + uuid4().hex[:8] + ".partial")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def put(path, value, *, frozen=False):
    return write(path, encoded(value), frozen=frozen)


def md(path, value, *, frozen=False):
    return write(path, (value.rstrip() + "\n").encode(), frozen=frozen)


def csv_file(path, fields, rows):
    import io
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields)
    writer.writeheader()
    writer.writerows({name: row.get(name, "") for name in fields} for row in rows)
    return write(path, stream.getvalue().encode("utf-8-sig"))


def ref(path):
    return {"path": str(path), "sha256": digest(path)}


def checked(record):
    path = Path(record["path"])
    require(path.is_absolute() and path.is_file() and digest(path) == record["sha256"],
            f"Missing or changed evidence: {path}")
    return path


def within(root, relative):
    root = Path(root).resolve()
    relative = Path(relative)
    location = (root / relative).resolve()
    require(not relative.is_absolute() and location.is_relative_to(root), f"Invalid relative path: {relative}")
    return location


RUN_RECOVERY = "evidence/b2_pretransport_recoveries.json"


def active_run_id(work, task, version):
    original = task["generation_runs"][version]
    path = work / RUN_RECOVERY
    record = read(path).get(original) if path.is_file() else None
    return record["new_run_id"] if record else original


def frozen_batch(work):
    path = work / MANIFEST
    seal = read(work / "evidence/freeze.json")
    require(seal["manifest_sha256"] == digest(path), "Frozen B2 cohort changed")
    return read(path)


@contextmanager
def serial(work, name=".b2.lock"):
    path = work / name
    with path.open("x", encoding="utf-8") as lock:
        lock.write(f"{stamp()} PID={os.getpid()}\n")
    try:
        yield
    finally:
        path.unlink()
