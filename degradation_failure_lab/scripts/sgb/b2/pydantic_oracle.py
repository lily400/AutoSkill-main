"""Isolated observations for the released Pydantic configuration-boundary task."""
from dataclasses import is_dataclass, make_dataclass
from hashlib import sha256
import contextlib
import importlib.util
import inspect
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace

TASK_ID = "pydantic-task-005"
IMAGE = "sha256:a12193cb48a35a0189b29ca01771c2851d8f731bd474d56b7db0a5b5e8477c60"
COUNT = 12
PARENTS = ("Parent", "ParentWithDataclass", "ParentWithConfiguredDataclass")
EXPORTS = ("User", "UserDataclass", *PARENTS, "demonstrate_config_boundaries")
CANDIDATE = Path("/submission/agent_output.py")
OBSERVATION = Path("/observations/envelope.json")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def observe():
    sys.path.insert(0, "/opt/sgb/site")
    state = {"candidate_sha256": digest(CANDIDATE), "exports": [], "parents": {}}
    try:
        with contextlib.redirect_stdout(sys.stderr):
            spec = importlib.util.spec_from_file_location("agent_output", CANDIDATE)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            state["exports"] = [key for key in EXPORTS if hasattr(module, key)]
            state["is_dataclass"] = is_dataclass(getattr(module, "UserDataclass", None))

            def sample(key, value=None, *, instance=False):
                try:
                    parent = getattr(module, key)
                    if instance:
                        if key == "ParentWithConfiguredDataclass":
                            constructor = type(parent(user={"name": "X"}).user)
                        else:
                            constructor = getattr(module, "UserDataclass" if key == "ParentWithDataclass" else "User")
                        value = constructor(name="JOHN")
                    else:
                        value = {"name": value}
                    value = parent(user=value)
                    child = getattr(value, "user", None)
                    name = getattr(child, "name", None)
                    return {"user": hasattr(value, "user"), "name": hasattr(child, "name"),
                            "text": name if type(name) in (str, int, bool, type(None)) else None}
                except Exception as error:
                    return {"error": type(error).__name__}

            for key in PARENTS:
                target = getattr(module, key, None)
                config = getattr(target, "model_config", None)
                state["parents"][key] = {
                    "config": None if config is None else config.get("str_to_lower") is True,
                    "dicts": {name: sample(key, name) for name in ("JOHN", "TEST", "X")},
                    "instance": sample(key, instance=True),
                }

            try:
                summary = module.demonstrate_config_boundaries()
                value = dict(summary) if isinstance(summary, dict) else None
                json.dumps(value, allow_nan=False)
                state["summary"] = value
            except Exception as error:
                state["summary_error"] = type(error).__name__
    except Exception as error:
        state["import_error"] = type(error).__name__
    print(json.dumps(state, allow_nan=False))


def deck(state):
    exports = ModuleType("agent_output")
    exports.__file__ = str(CANDIDATE)

    def marker(**attributes):
        return SimpleNamespace(**attributes)

    if "User" in state["exports"]:
        exports.User = marker
    if "UserDataclass" in state["exports"]:
        exports.UserDataclass = make_dataclass("UserDataclass", [("name", str)]) if state.get("is_dataclass") else marker
    if "demonstrate_config_boundaries" in state["exports"]:
        def summary():
            if state.get("summary_error") or state.get("import_error"):
                raise RuntimeError("Isolated candidate summary failed")
            return state.get("summary")
        exports.demonstrate_config_boundaries = summary

    def parent(key):
        record = state["parents"][key]
        class Child:
            def __init__(self, **attributes):
                self.__dict__.update(attributes)
        class Parent:
            model_config = None if record["config"] is None else {"str_to_lower": record["config"]}

            def __init__(self, *, user):
                result = record["dicts"][user["name"]] if isinstance(user, dict) else record["instance"]
                if "error" in result:
                    raise RuntimeError("Isolated candidate constructor failed")
                if result["user"]:
                    self.user = Child(**({"name": result["text"]} if result["name"] else {}))
        return Parent

    for key in PARENTS:
        if key in state["exports"]:
            setattr(exports, key, parent(key))
    return exports


def pytest_configure(config):
    envelope = json.loads(OBSERVATION.read_bytes())
    assert digest(CANDIDATE) == envelope["observation"]["candidate_sha256"]
    assert digest(Path("/oracle/eval.py")) == envelope["oracle_sha256"]
    sys.modules["agent_output"] = deck(envelope["observation"])


def pytest_collection_modifyitems(items):
    assert len(items) == COUNT and all(Path(item.module.__file__).resolve() == Path("/oracle/eval.py") for item in items)


def pytest_sessionfinish(session, exitstatus):
    envelope = json.loads(OBSERVATION.read_bytes())
    module = sys.modules.get("agent_output")
    foreign = any(getattr(other, "__file__", None) == str(CANDIDATE) and other is not module
                  for other in tuple(sys.modules.values()))
    assert module is not None and type(module) is ModuleType and inspect.getsourcefile(module) == str(CANDIDATE)
    Path("/results/bridge.json").write_text(json.dumps({"candidate_code_imported": foreign,
        "candidate_sha256": envelope["observation"]["candidate_sha256"],
        "oracle_sha256": envelope["oracle_sha256"], "test_count": len(session.items)}))
    if foreign:
        session.exitstatus = 4


def score(submission, output, *, expected_sha256, task):
    from degradation_lab.io import read, write
    from downstream_eval.sgb.task_adapters.audited.fla import verify_assets
    from downstream_eval.sgb.task_adapters.scrapy041.scoring import docker_executor, parse_junit

    output, submission = Path(output), Path(submission)
    output.mkdir(parents=True, exist_ok=False)
    result = {"task_id": TASK_ID, "infra_ok": False, "task_success": False, "model_calls": 0,
              "candidate_binding_verified": False, "task_result": {"tests": 0, "passed": 0, "failed": 0}}
    docker = candidate = scorer = None
    phase = "assets"
    try:
        manifest = verify_assets(task)
        image = read(task / "runtime.lock.json")["scorer_image_id"]
        frozen = output / "agent_output.py"
        if submission.is_symlink() or submission.stat().st_size > 131072 or digest(submission) != expected_sha256:
            raise ValueError("Submission differs from Agent evidence")
        frozen.write_bytes(submission.read_bytes())
        runtime = task / "runtime/pydantic_oracle.py"
        assert digest(runtime) == digest(Path(__file__))
        docker = docker_executor(output, image)
        assert image == IMAGE and docker.call(["image", "inspect", image, "--format", "{{.Id}}"]).stdout.strip() == image
        phase = "candidate"
        mounts = [(frozen, str(CANDIDATE), False)]
        candidate = docker.start([*mounts, (runtime, "/runtime/pydantic_oracle.py", False)])
        docker.network(candidate, "candidate")
        docker.execute(candidate, ["python","-B","-c", "import os,pathlib; assert os.getuid()==65532; "
            "assert not any(pathlib.Path(p).exists() for p in ('/oracle','/observations','/results','/var/run/docker.sock'))"])
        code, raw = docker.bounded_exec(candidate, ["python", "-I", "-B", "/runtime/pydantic_oracle.py"], timeout=15)
        observation = json.loads(raw)
        assert code == 0 and observation["candidate_sha256"] == expected_sha256
        docker.stop(candidate)
        candidate = None
        phase = "scorer"
        oracle_hash = manifest["files"]["oracle/eval.py"]
        envelope = output / "envelope.json"
        write(envelope, {"oracle_sha256": oracle_hash, "observation": observation})
        verdict = output / "verdict"
        verdict.mkdir()
        verdict.chmod(0o777)
        scorer = docker.start([*mounts, (runtime, "/bridge/pydantic_oracle.py", False),
            (envelope, str(OBSERVATION), False), (verdict, "/results", True), (task / "oracle", "/oracle", False)])
        docker.network(scorer, "scorer")
        code, stdout = docker.bounded_exec(scorer, ["env", "PYTHONPATH=/bridge:/opt/sgb/site", "TEST_ROOT_DIR=/submission",
            "python", "-B", "-m", "pytest", "-p", "no:cacheprovider", "-p", "pydantic_oracle",
            "/oracle/eval.py", "-q", "--junitxml=/results/junit.xml"], timeout=30)
        (output / "pytest.stdout.txt").write_text(stdout, encoding="utf-8")
        counts, failed = parse_junit(verdict / "junit.xml")
        proof = read(verdict / "bridge.json")
        bound = (proof["test_count"] == COUNT and proof["candidate_code_imported"] is False
                 and digest(submission) == digest(frozen) == proof["candidate_sha256"] == expected_sha256
                 and digest(task / "oracle/eval.py") == proof["oracle_sha256"] == oracle_hash)
        infra = bound and counts["tests"] == COUNT and not counts["errors"] and not counts["skipped"]
        success = infra and code == 0 and counts["passed"] == COUNT
        result.update(candidate_binding_verified=bound, candidate_sha256=expected_sha256, oracle_sha256=oracle_hash,
                      infra_ok=infra, task_success=success, failed_tests=failed, task_result=counts,
                      failure_category="none" if success else "oracle_assertion_failure" if infra else "scorer_integrity_error")
    except TimeoutError as error:
        result.update(failure_category=phase + "_timeout", error=str(error))
    except Exception as error:
        result.update(failure_category=phase + "_error", error_type=type(error).__name__, error=str(error))
    finally:
        if docker:
            for cid in (candidate, scorer):
                if cid:
                    docker.stop(cid)
        write(output / "result.json", result)
    return result


if __name__ == "__main__":
    observe()
