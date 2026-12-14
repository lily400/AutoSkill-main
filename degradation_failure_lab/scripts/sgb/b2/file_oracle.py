"""File-based SGB observations evaluated by the unchanged, isolated published Oracle."""
import contextlib
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

FILE_TASKS = {
    "pillow-task-002": ("summarize_apng_sequence", ("frame1.png", "frame2.png", "frame3.png")),
    "soundfile-task-022": ("read_float_as_int32", ("float_42_6.wav",)),
}
SUBMISSION = Path("/submission/agent_output.py")
INPUT = Path("/workspace/input")
ENVELOPE = Path("/observations/envelope.json")


def file_sha(path):
    return sha256(path.read_bytes()).hexdigest()


def observe(task_id):
    name, files = FILE_TASKS[task_id]
    state = {"candidate_sha256": file_sha(SUBMISSION), "name": name, "present": False}
    try:
        with contextlib.redirect_stdout(sys.stderr):
            spec = importlib.util.spec_from_file_location("agent_output", SUBMISSION)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            state["present"] = hasattr(module, name)
            if state["present"]:
                paths = [str(INPUT / path) for path in files]
                if task_id == "pillow-task-002":
                    output = Path("/workspace/output/generated_sequence.png")
                    output.parent.mkdir(parents=True, exist_ok=True)
                    state["value"] = getattr(module, name)(paths, str(output))
                else:
                    state["value"] = getattr(module, name)(paths[0])
                json.dumps(state["value"], allow_nan=False)
    except Exception as error:
        state.pop("value", None)
        state["error"] = type(error).__name__
    print(json.dumps(state, allow_nan=False))


def pytest_collection_modifyitems(items):
    envelope = json.loads(ENVELOPE.read_bytes())
    observation = envelope["observation"]
    assert file_sha(SUBMISSION) == observation["candidate_sha256"]
    assert file_sha(Path("/oracle/eval.py")) == envelope["oracle_sha256"]

    def load_module():
        if not observation["present"]:
            if "error" in observation:
                raise RuntimeError("Isolated candidate import failed: " + observation["error"])
            return SimpleNamespace()
        def call(*_args):
            if "error" in observation:
                raise RuntimeError("Isolated candidate call failed: " + observation["error"])
            return observation["value"]
        return SimpleNamespace(**{observation["name"]: call})

    assert len(items) == 3
    for item in items:
        assert Path(item.module.__file__).resolve() == Path("/oracle/eval.py")
        item.module.load_module = load_module


def pytest_sessionfinish(session, exitstatus):
    envelope = json.loads(ENVELOPE.read_bytes())
    imported = any(getattr(module, "__file__", None) == str(SUBMISSION) for module in list(sys.modules.values()))
    Path("/results/bridge.json").write_text(json.dumps({
        "oracle_sha256": envelope["oracle_sha256"],
        "candidate_sha256": envelope["observation"]["candidate_sha256"],
        "candidate_code_imported": imported,
        "test_count": len(session.items),
    }))
    if imported:
        session.exitstatus = 4


def score(submission, output, *, expected_sha256, task, task_id, adapter="file_oracle", expected_count=3):
    from degradation_lab.io import read, write
    from downstream_eval.sgb.task_adapters.audited.fla import verify_assets
    from downstream_eval.sgb.task_adapters.scrapy041.scoring import docker_executor, parse_junit

    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    submission = Path(submission)
    verified = False
    docker = candidate = oracle = None
    counts = dict(tests=0, passed=0, failed=0, errors=0, skipped=0)
    result = {"task_id": task_id, "task_success": False, "infra_ok": False, "model_calls": 0,
              "candidate_binding_verified": False, "task_result": counts}
    phase = "assets"
    try:
        manifest = verify_assets(task)
        if file_sha(submission) != expected_sha256 or submission.is_symlink() or submission.stat().st_size > 131072:
            raise ValueError("Submission hash or format disagrees with Agent evidence")
        frozen = output / "agent_output.py"
        frozen.write_bytes(submission.read_bytes())
        runtime = task / "runtime" / (adapter + ".py")
        assert manifest["files"]["runtime/" + runtime.name] == file_sha(runtime)
        image = read(task / "runtime.lock.json")["scorer_image_id"]
        docker = docker_executor(output, image)
        assert docker.call(["image", "inspect", image, "--format", "{{.Id}}"]).stdout.strip() == image
        base = [(frozen, str(SUBMISSION), False)]
        if (task / "input").is_dir():
            base.append((task / "input", str(INPUT), False))
        phase = "candidate"
        worker = "/runtime/" + runtime.name
        candidate = docker.start([*base, (runtime, worker, False)], writable_workspace=True)
        docker.network(candidate, "candidate")
        check = ("import os,pathlib; assert os.getuid()==65532; "
                 "assert all(not pathlib.Path(p).exists() for p in "
                 "('/oracle','/bridge','/results','/workspace/tests','/var/run/docker.sock'))")
        docker.execute(candidate, ["python", "-B", "-c", check])
        args = [task_id] if adapter == "file_oracle" else []
        code, raw = docker.bounded_exec(candidate, ["python", "-I", "-B", worker, *args], timeout=15)
        observation = json.loads(raw)
        assert code == 0 and observation["candidate_sha256"] == expected_sha256
        assert type(observation["present"]) is bool
        if adapter == "file_oracle":
            assert observation["name"] == FILE_TASKS[task_id][0]
        docker.stop(candidate)
        candidate = None
        phase = "scorer"
        oracle_sha = manifest["files"]["oracle/eval.py"]
        envelope = output / "envelope.json"
        write(envelope, {"observation": observation, "oracle_sha256": oracle_sha})
        verdict = output / "verdict"
        verdict.mkdir()
        verdict.chmod(0o777)
        oracle = docker.start([*base, (runtime, "/bridge/" + runtime.name, False), (task / "oracle", "/oracle", False),
                               (envelope, str(ENVELOPE), False), (verdict, "/results", True)], writable_workspace=True)
        docker.network(oracle, "scorer")
        code, report = docker.bounded_exec(oracle, ["env", "PYTHONPATH=/bridge", "TEST_ROOT_DIR=/submission",
            "python", "-B", "-m", "pytest", "-p", "no:cacheprovider", "-p", adapter,
            "/oracle/eval.py", "-q", "--junitxml=/results/junit.xml"], timeout=30)
        (output / "pytest.stdout.txt").write_text(report, encoding="utf-8")
        counts, failed = parse_junit(verdict / "junit.xml")
        binding = read(verdict / "bridge.json")
        verified = (binding["candidate_code_imported"] is False and binding["test_count"] == expected_count
                    and binding["candidate_sha256"] == file_sha(submission) == file_sha(frozen) == expected_sha256
                    and binding["oracle_sha256"] == oracle_sha == file_sha(task / "oracle/eval.py"))
        infra = verified and counts["tests"] == expected_count and not counts["errors"] and not counts["skipped"]
        success = infra and code == 0 and counts["passed"] == expected_count
        result.update(infra_ok=infra, task_success=success, candidate_binding_verified=verified,
                      candidate_sha256=expected_sha256, oracle_sha256=oracle_sha, task_result=counts,
                      failed_tests=failed, failure_category=("none" if success else
                          "oracle_assertion_failure" if infra else "scorer_integrity_error"))
    except Exception as error:
        result.update(failure_category=phase + "_error", error_type=type(error).__name__, error=str(error))
    finally:
        if docker:
            for cid in (candidate, oracle):
                if cid:
                    docker.stop(cid)
        write(output / "result.json", result)
    return result


if __name__ == "__main__":
    observe(sys.argv[1])
