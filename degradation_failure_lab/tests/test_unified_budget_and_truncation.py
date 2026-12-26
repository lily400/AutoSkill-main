"""Offline tests for unified budget/token protocol v2 and single-Trial length-truncation isolation."""
import asyncio
import copy
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import httpx

from degradation_lab.io import inventory, read, sha256, write
from downstream_eval.integration.request_budget import BudgetStop, Ledger, MeteredTransport
from downstream_eval.integration.skill_use import SkillUseGuard, SkillUseTransport, digest
from downstream_eval.scoring.results import failure_kind
from downstream_eval.sgb import runner
from downstream_eval.sgb.corrected_skill.readonly import overlay
from downstream_eval.sgb.skill_use import (
    AGENT,
    SkillUseAdmission,
    approval_request,
    configure_trial,
    validate_configs,
)
from test_skill_use import ACTION, Fixture, body


LAB = Path(__file__).resolve().parents[1]
PROTO_V2_REL = "configs/sgb/unified_controlled_protocol_v2.json"
V2_PROTO = read(LAB / PROTO_V2_REL)
V2_BUDGET = V2_PROTO["budget"]
V2_MODEL_WIRE = {
    "model": V2_PROTO["model"]["expected_response_model"],
    "temperature": V2_PROTO["model"]["temperature"],
    "reasoning_effort": V2_PROTO["model"]["reasoning_effort"],
    "max_completion_tokens": V2_BUDGET["max_completion_tokens_per_request"],
}


def make_v2_fixture(directory: Path, *, budget_override=None, order=None, global_limit=None):
    """Build an offline Fixture bound to unified_controlled_protocol_v2 (12 turns / 8192 out)."""
    f = Fixture.__new__(Fixture)
    files = {"one/SKILL.md": body()}
    metadata = {"one": {"name": "one", "description": "rules"}}
    budget = dict(V2_BUDGET)
    if budget_override:
        budget.update(budget_override)
    order = list(order or ["O1"])
    arm = order[0]
    trial = f"v2-{arm.lower()}"
    glim = global_limit if global_limit is not None else budget["max_requests"] * len(order)
    f.events, f.sent, f.count, f.http_status, f.error = [], [], 1000, 200, None
    f.fixture_dir, f.trial, f.arm = Path(directory), trial, arm
    f.policy = {
        "scope": "OFFLINE-V2-UNIFIED",
        "order": order,
        "files": {},
        "budget": budget,
        "per_trial_limit": budget["max_requests"],
        "global_limit": glim,
        "endpoint": V2_PROTO["model"]["endpoint"],
        "expected_response_model": V2_PROTO["model"]["expected_response_model"],
        "trials": {a: f"v2-{a.lower()}" for a in order},
    }
    f.ledger = Ledger.create(f.fixture_dir / "ledger.sqlite3", f.policy)
    f.lease = f.ledger.begin(arm, trial)
    f.ledger.attach(arm, trial, f.lease)
    f.guard = SkillUseGuard(
        {"experiment_id": "v2-offline", "trial_id": trial, "snapshot_id": "v2-snap"},
        files,
        metadata,
        {p: digest(v) for p, v in files.items()},
        event=f.event,
        authorize=f.authorize,
    )
    from test_skill_use import FakeActor
    from xml.sax.saxutils import escape

    f.actor = FakeActor(f.guard, files, f.event)
    entries = [
        f"<skill><name>{escape(m['name'])}</name><description>{escape(m['description'])}</description>"
        f"<location>/harbor/skills/{sid}/SKILL.md</location></skill>"
        for sid, m in metadata.items()
    ]
    f.index = f.guard.set_index("<available_skills>" + "".join(entries) + "</available_skills>")
    f.history = [{"role": "user", "content": f.guard.instruction() + "\n" + f.index}]
    f.response = f.selection(["one"])
    f.finish = "stop"
    f.transport = SkillUseTransport(
        f.ledger,
        f.arm,
        f.trial,
        f.lease,
        guard=f.guard,
        count_tokens=lambda messages: f.count,
        inner=httpx.MockTransport(f.reply),
    )

    async def send_v2(response=None, messages=None):
        if response is not None:
            f.response = copy.deepcopy(response)
        req = httpx.Request(
            "POST",
            V2_PROTO["model"]["endpoint"],
            json=dict(V2_MODEL_WIRE, messages=f.history if messages is None else messages),
        )
        res = await f.transport.handle_async_request(req)
        f.guard.check_native_response(json.dumps(f.response, ensure_ascii=False))
        f.ledger.response(f.transport.last_number, SimpleNamespace(prompt_tokens=f.count, cache_tokens=0, completion_tokens=50))
        return res

    f.send = send_v2
    return f


class UnifiedBudgetAndTruncationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="unified-budget-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)

    def test_01_length_truncation_records_usage_without_halting_ledger(self):
        f = make_v2_fixture(self.base / "trunc")
        f.finish = "length"
        original_reply = f.reply

        def reply_with_usage(request):
            resp = original_reply(request)
            data = json.loads(resp.content)
            data["usage"] = {
                "prompt_tokens": 321,
                "completion_tokens": 8192,
                "prompt_tokens_details": {"cached_tokens": 100},
            }
            return httpx.Response(200, json=data)

        f.transport = SkillUseTransport(
            f.ledger,
            f.arm,
            f.trial,
            f.lease,
            guard=f.guard,
            count_tokens=lambda messages: f.count,
            inner=httpx.MockTransport(reply_with_usage),
        )

        with self.assertRaisesRegex(BudgetStop, "RESPONSE_LENGTH_TRUNCATED"):
            asyncio.run(f.send())

        self.assertFalse(f.actor._p1_environment.calls)
        snap = f.ledger.snapshot()
        self.assertIsNone(snap["halt"])
        self.assertEqual(len(snap["attempts"]), 1)
        attempt = snap["attempts"][0]
        self.assertEqual(attempt["state"], "RESPONDED")
        self.assertEqual(attempt["input_tokens"], 321)
        self.assertEqual(attempt["cached_tokens"], 100)
        self.assertEqual(attempt["output_tokens"], 8192)
        self.assertEqual(
            failure_kind({}, error=BudgetStop("skill-use-v1: RESPONSE_LENGTH_TRUNCATED"),
                         stage="agent_setup_or_execution", attempts=snap["attempts"]),
            "budget_truncated",
        )

    def test_02_batch_continues_and_preserves_existing_submission_oracle_after_truncation(self):
        root = self.base / "batch_root"
        out = root / "runs/eval/sgb/offline-task/trunc-batch"
        task_path = root / "tasks/offline-task"
        task_path.mkdir(parents=True)
        write(task_path / "instruction.md", {"task": "offline"})
        model = {k: v for k, v in V2_PROTO["model"].items() if k not in ("endpoint", "expected_response_model")}
        budget = V2_BUDGET
        conditions = {"P01A": "OriginalSkill", "P01B": "ImprovedSkill"}
        order = list(conditions)
        profile = {
            "task_id": "offline-task",
            "experiment_id": "trunc-batch",
            "generator_run_id": "gen-01",
            "conditions": conditions,
            "arms": sorted(set(conditions.values())),
            "trial_order": order,
            "model": model,
            "budget": budget,
            "hard_http_budget": {
                "database": str(out / "budget.sqlite3"),
                "per_arm_limit": budget["max_requests"],
                "global_limit": budget["max_requests"] * len(order),
                "order": order,
            },
        }
        write(out / "profile.json", profile)
        for label, cond in conditions.items():
            stage = out / "staged" / cond
            (stage / "one").mkdir(parents=True)
            (stage / "one/SKILL.md").write_bytes(body())
            write(
                out / "manifests" / f"{label}.json",
                {
                    "arm": label,
                    "generator_run_id": "gen-01",
                    "staged_root": str(stage),
                    "files": inventory(stage),
                    "metadata": {"one": {"name": "one", "description": "rules"}},
                },
            )
        frozen = {
            p.relative_to(root).as_posix(): sha256(p)
            for p in root.rglob("*")
            if p.is_file() and p.name not in ("execution_manifest.json", "budget.sqlite3")
        }
        write(out / "execution_manifest.json", frozen)
        ledger = Ledger.create(
            out / "budget.sqlite3",
            {
                "scope": "unified/offline-task/trunc-batch",
                "order": order,
                "budget": budget,
                "per_trial_limit": budget["max_requests"],
                "global_limit": budget["max_requests"] * len(order),
                "trials": {label: f"t-{label.lower()}" for label in order},
                "files": {str(root / p): h for p, h in frozen.items()},
            },
        )
        cfg = runner.ExecutionConfig(
            "offline-task", task_path, "trunc-batch", "gen-01",
            "unified/offline-task/trunc-batch", AGENT, "t-",
            conditions, ("OriginalSkill", "ImprovedSkill"), (),
        )

        class FakeNative:
            def __init__(self, raw):
                self.raw = raw
                self.trial_name = raw["trial_name"]

            def model_dump(self, **kw):
                return self.raw

        async def run_trial(native):
            label = "P01A" if native.trial_name.endswith("p01a") else "P01B"
            lease = os.environ["P1_BUDGET_LEASE"]
            ledger.attach(label, native.trial_name, lease)
            num = ledger.reserve(label, native.trial_name, lease, 1000)
            ledger.headers(num, 200)
            ledger.response(num, SimpleNamespace(prompt_tokens=1000, cache_tokens=0, completion_tokens=8192))
            trial_dir = out / "trials" / native.trial_name
            trial_dir.mkdir(parents=True)
            trial = SimpleNamespace(
                paths=SimpleNamespace(trial_dir=trial_dir),
                partial_submission_cases=(7, 10) if label == "P01A" else None,
            )
            if label == "P01A":
                err = BudgetStop("skill-use-v1: RESPONSE_LENGTH_TRUNCATED")
                err.partial_trial = trial
                raise err
            native_result = {
                "exception_info": None,
                "agent_result": {
                    "metadata": {
                        "n_episodes": 2,
                        "all_messages": [
                            {"role": "assistant", "content": json.dumps({"task_complete": True})},
                            {"role": "assistant", "content": json.dumps({"task_complete": True})},
                        ],
                    }
                },
            }
            return trial, native_result

        def grade(trial, dest):
            if getattr(trial, "partial_submission_cases", None) == (7, 10):
                return {"infra_ok": True, "status": "SCORED", "task_success": False,
                        "task_result": {"tests": 10, "passed": 7, "failed": 3, "errors": 0, "skipped": 0}}
            return {"infra_ok": True, "status": "SCORED", "task_success": True,
                    "task_result": {"tests": 10, "passed": 10, "failed": 0, "errors": 0, "skipped": 0}}

        with patch("downstream_eval.integration.skill_usage.save_skill_usage", return_value={
            "status": "OK", "counts": {}, "behavioral_use": "UNKNOWN"
        }):
            code = runner.execute_batch(
                root, out, cfg,
                run_trial=run_trial,
                grade=grade,
                exposure=lambda t, o, l: {"model_body_exposed_ids": ["one"]},
                task_success=lambda s: s["task_success"],
                configure_trial=lambda o, l, m, c: FakeNative(runner.trial_config(o, l, m, c)),
            )

        self.assertEqual(code, 0)
        batch = read(out / "batch_results.json")
        self.assertEqual(len(batch["results"]), 2)
        first, second = batch["results"]
        self.assertEqual(first["failure_kind"], "budget_truncated")
        self.assertTrue(first["infra_ok"])
        self.assertFalse(first["task_success"])
        # Existing submission was independently scored and preserved without forging completion.
        self.assertEqual(first["oracle"]["task_result"]["passed"], 7)
        self.assertEqual(first["oracle"]["task_result"]["tests"], 10)
        self.assertEqual(second["failure_kind"], "none")
        self.assertTrue(second["task_success"])
        self.assertIsNone(batch["ledger"]["halt"])

    def test_03_turns_7_through_12_reach_mock_transport_and_13th_blocked(self):
        f = make_v2_fixture(self.base / "twelve_turns")

        async def run():
            await f.read()  # turn 1
            for _ in range(11):  # turns 2..12
                await f.send(ACTION)
                await f.tools()
            with self.assertRaises(BudgetStop):
                await f.send(ACTION)  # turn 13 blocked

        asyncio.run(run())
        self.assertEqual(len(f.sent), 12)
        snap = f.ledger.snapshot()
        self.assertEqual(snap["counts"][f.arm], 12)
        self.assertTrue(all(a["state"] == "RESPONDED" for a in snap["attempts"]))

    def test_04_agent_can_complete_early_without_using_12_turns(self):
        f = make_v2_fixture(self.base / "early_exit")
        done_action = dict(ACTION, task_complete=True)

        async def run():
            await f.read()        # turn 1
            await f.send(ACTION)  # turn 2
            await f.tools()
            await f.send(done_action)  # turn 3 early completion
            await f.tools()

        asyncio.run(run())
        self.assertEqual(len(f.sent), 3)
        self.assertIsNone(f.ledger.snapshot()["halt"])

    def test_05_single_request_and_cumulative_input_token_caps_enforced(self):
        # Single-request cap trigger (> 128000)
        f1 = make_v2_fixture(self.base / "single_cap")
        f1.count = V2_BUDGET["max_input_tokens_per_request"]  # +256 reserve exceeds cap
        with self.assertRaisesRegex(BudgetStop, "BLOCKED_CONTEXT_BUDGET"):
            asyncio.run(f1.send())
        self.assertEqual(len(f1.sent), 0)

        # Cumulative Trial input cap trigger (e.g., 300k cap, 100k per request -> 3rd succeeds, 4th blocked)
        f2 = make_v2_fixture(
            self.base / "cum_cap",
            budget_override={"max_input_tokens_per_request": 120000, "max_input_tokens_total": 310000},
        )
        f2.count = 100000

        async def run_cum():
            await f2.read()        # ~100,256
            await f2.send(ACTION)  # ~200,512
            await f2.tools()
            await f2.send(ACTION)  # ~300,768
            await f2.tools()
            with self.assertRaisesRegex(BudgetStop, "BLOCKED_CONTEXT_BUDGET"):
                await f2.send(ACTION)  # ~401,024 > 310,000

        asyncio.run(run_cum())
        self.assertEqual(len(f2.sent), 3)

    def test_06_global_limit_and_unknown_request_never_silently_ignored(self):
        # Global limit stops batch even if per_trial_limit=12
        f1 = make_v2_fixture(self.base / "global_cap", order=["O1", "O2"], global_limit=2)

        async def run_global():
            await f1.read()
            await f1.send(ACTION)
            await f1.tools()
            with self.assertRaises(BudgetStop):
                await f1.send(ACTION)

        asyncio.run(run_global())
        self.assertEqual(len(f1.sent), 2)

        # Unknown / transport timeout request marks UNKNOWN & halts ledger (never ignored)
        f2 = make_v2_fixture(self.base / "unknown_req")
        f2.error = httpx.ReadTimeout("simulated timeout")
        with self.assertRaises(BudgetStop):
            asyncio.run(f2.send())
        snap = f2.ledger.snapshot()
        self.assertEqual(snap["attempts"][0]["state"], "UNKNOWN")
        self.assertIsNotNone(snap["halt"])
        self.assertEqual(
            failure_kind({}, error=BudgetStop("skill-use-v1: RESPONSE_LENGTH_TRUNCATED"), attempts=snap["attempts"]),
            "infrastructure_failure",
        )

    def test_07_unified_v2_protocol_admission_and_cross_arm_uniformity(self):
        root = self.base / "v2_root"
        out = root / "runs/eval/sgb/offline-task/v2-exp"
        model = {k: v for k, v in V2_PROTO["model"].items() if k not in ("endpoint", "expected_response_model")}
        budget = V2_BUDGET
        self.assertEqual(budget["max_requests"], 12)
        self.assertEqual(budget["max_input_tokens_per_request"], 128000)
        self.assertEqual(budget["max_input_tokens_total"], 1500000)
        self.assertEqual(budget["max_completion_tokens_per_request"], 8192)
        self.assertEqual(V2_PROTO["repeats_per_arm"], 3)

        conditions = {"P01A": "OriginalSkill", "P01B": "ImprovedSkill"}
        order = list(conditions)
        profile = {
            "protocol_id": "skill-use-v1",
            "protocol_config": PROTO_V2_REL,
            "task_id": "offline-task",
            "experiment_id": "v2-exp",
            "generator_run_id": "offline-origin",
            "conditions": conditions,
            "arms": list(conditions.values()),
            "trial_order": order,
            "model": model,
            "budget": budget,
            "hard_http_budget": {
                "database": str(out / "budget.sqlite3"),
                "global_limit": budget["max_requests"] * len(order),
                "per_arm_limit": budget["max_requests"],
                "order": order,
            },
        }
        plan = {
            "protocol_id": "skill-use-v1",
            "protocol_config": PROTO_V2_REL,
            "experiment_id": "v2-exp",
            "task_id": "offline-task",
            "conditions": conditions,
            "order": order,
            "budget": budget,
            "global_http_limit": budget["max_requests"] * len(order),
            "trials": {},
        }
        configs = {}
        for label, cond in conditions.items():
            stage = out / "staged" / cond
            (stage / "one").mkdir(parents=True)
            (stage / "one/SKILL.md").write_bytes(body())
            manifest_path = out / "manifests" / f"{label}.json"
            mount = out / "mounts" / f"{label}.json"
            manifest = {
                "arm": label,
                "generator_run_id": "offline-origin",
                "staged_root": str(stage),
                "snapshot_id": f"snap-{label}",
                "files": inventory(stage),
                "metadata": {"one": {"name": "one", "description": "rules"}},
            }
            write(manifest_path, manifest)
            write(mount, overlay(stage))
            raw = {
                "trial_name": f"v2-{label.lower()}",
                "trials_dir": str(out / "trials"),
                "task": {"path": str(root / "tasks/offline-task")},
                "verifier": {"disable": True},
                "agent": {
                    "skills": [],
                    "model_name": model["name"],
                    "model_base_url": model["base_url"],
                    "model_api_format": model["api_format"],
                    "override_timeout_sec": budget["agent_timeout_sec"],
                    "override_setup_timeout_sec": budget["setup_timeout_sec"],
                    "kwargs": {
                        "p1_mode": "paid",
                        "p1_profile": str(out / "profile.json"),
                        "p1_manifest": str(manifest_path),
                        "max_turns": budget["max_requests"],
                        "temperature": model["temperature"],
                        "reasoning_effort": model["reasoning_effort"],
                        "enable_summarize": False,
                        "llm_call_kwargs": {
                            "max_completion_tokens": budget["max_completion_tokens_per_request"],
                            "num_retries": 0,
                            "timeout": budget["request_timeout_sec"],
                        },
                    },
                },
                "environment": {
                    "type": "docker",
                    "delete": False,
                    "kwargs": {"enable_environment_dir_upload": False},
                    "extra_docker_compose": [str(root / "downstream_eval/integration/network-none.yaml")],
                },
            }
            raw = configure_trial(raw, stage, mount)
            configs[label] = raw
            config_path = out / "configs" / f"{label}.json"
            write(config_path, raw)
            plan["trials"][label] = {
                "trial_id": raw["trial_name"],
                "snapshot_id": manifest["snapshot_id"],
                "manifest_path": manifest_path.relative_to(root).as_posix(),
                "readonly_overlay": mount.relative_to(root).as_posix(),
                "config_path": config_path.relative_to(root).as_posix(),
                "origin": {"offline_fixture_only": True},
            }

        write(out / "profile.json", profile)
        write(out / "skill_use_contract.json", plan)
        deps = [
            "integration/skill_use.py", "integration/skill_use_agent.py", "sgb/skill_use.py",
            "integration/p1_observer.py", "integration/request_budget.py", "integration/mount_admission.py",
            "integration/terminus_compat.py", "sgb/corrected_skill/guard.py", "sgb/corrected_skill/hooks.py",
            "sgb/corrected_skill/readonly.py", "sgb/task_adapters/audited/agent.py", "sgb/task_adapters/scrapy041/agent.py",
            "integration/skill_install.py", "integration/network_isolation.py", "integration/network_probe.py",
            "sgb/runner.py", "integration/network-none.yaml",
        ]
        for dep in deps:
            p = root / "downstream_eval" / dep
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((LAB / "downstream_eval" / dep).read_bytes())
        write(root / PROTO_V2_REL, V2_PROTO)
        write(root / "tasks/offline-task/task.json", {"offline_fixture": True})
        write(root / "gates/offline_gate.json", {"status": "PASS"})
        plan["inputs"] = {
            p: h for p, h in inventory(root).items() if not p.endswith("/skill_use_contract.json")
        }
        write(out / "skill_use_contract.json", plan)
        expected = approval_request(out / "skill_use_contract.json")
        proof = out / "OFFLINE_FAKE_APPROVAL.json"
        write(proof, dict(expected, status="HUMAN_APPROVED"))
        write(
            out / "authorization.json",
            dict(expected, status="AUTHORIZED", approval_evidence={
                "path": proof.relative_to(root).as_posix(),
                "sha256": sha256(proof),
            }),
        )
        frozen = {
            p.relative_to(root).as_posix(): sha256(p)
            for p in root.rglob("*")
            if p.is_file() and p.name not in ("execution_manifest.json", "budget.sqlite3")
        }
        write(out / "execution_manifest.json", frozen)
        ledger = Ledger.create(
            out / "budget.sqlite3",
            {
                "scope": "skill-use-v1/offline-task/v2-exp",
                "order": order,
                "budget": budget,
                "per_trial_limit": 12,
                "global_limit": 24,
                "endpoint": V2_PROTO["model"]["endpoint"],
                "expected_response_model": V2_PROTO["model"]["expected_response_model"],
                "trials": {k: r["trial_id"] for k, r in plan["trials"].items()},
                "files": {str(root / p): h for p, h in frozen.items()},
            },
        )
        gate_hash = {str(root / "gates/offline_gate.json"): sha256(root / "gates/offline_gate.json")}
        with patch("downstream_eval.sgb.skill_use.verify_origin", return_value=gate_hash):
            row = plan["trials"]["P01A"]
            adm = SkillUseAdmission(root, out / "profile.json", root / row["manifest_path"], row["trial_id"])
            self.assertEqual(adm.expected_policy["per_trial_limit"], 12)
            self.assertEqual(adm.expected_policy["global_limit"], 24)

        lease = ledger.begin("P01A", "v2-p01a")
        ledger.attach("P01A", "v2-p01a", lease)
        meter = MeteredTransport(ledger, "P01A", "v2-p01a", lease)
        self.assertEqual(meter.endpoint, V2_PROTO["model"]["endpoint"])
        self.assertEqual(meter.expected_max_completion, 8192)

        # Cross-arm drift must still fail closed.
        drifted = copy.deepcopy(configs)
        drifted["P01B"]["agent"]["kwargs"]["max_turns"] = 6
        with self.assertRaises(BudgetStop):
            validate_configs(root, profile, drifted, plan)


if __name__ == "__main__":
    unittest.main()
