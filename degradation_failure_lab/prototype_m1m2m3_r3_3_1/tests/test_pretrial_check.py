"""Pre-Trial Final Check Unit & Adversarial Counterexample Tests (R3.3.1)."""
from __future__ import annotations

from hashlib import sha256
import json
import pathlib
import sys
import tempfile
import unittest

LAB = pathlib.Path(__file__).resolve().parents[2]
for p in (LAB, LAB / "src", LAB / "tests", LAB / "scripts" / "sgb" / "b2", LAB / ".external" / "harbor-full" / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3_1.skillbank_bridge import (
    _extract_source_only_items,
    audit_bank_entity_and_role_coverage,
)


def _h(s: str) -> str:
    return sha256(s.encode("utf-8")).hexdigest()


class TestR331PreTrialFinalChecks(unittest.TestCase):
    def test_01_multi_title_swapped_order_and_unrelated_recommendations_excluded(self):
        """Synthetic Question with swapped order (sweet first, savory second), sidebar teasers, Related & comments."""
        doc = (
            "# System Context\n"
            'Always greet with "Hello synthetic chef! Ready to cook cleanly!".\n'
            "Do not use peanuts; offer alternatives such as pumpkin seeds.\n\n"
            "# User Questions\n"
            "## Question 1\n\n"
            "Spiced Almond Oat Squares\n\n"
            "Hi, I'm Alex!\n"
            "A lovely baked square.\n\n"
            "Sidebar Creamy Tomato Soup\n"
            "August 18, 2020 Dinner / Instant Pot Recipes / Recipes\n\n"
            "Notes on Making Spiced Almond Oat Squares\n"
            "I used oat flour here. To reduce the carb load, you could use flax meal or sesame flour.\n\n"
            "Spiced Almond Oat Squares (gluten-free, dairy-free)\n"
            "Print Recipe\n"
            "Course Dessert\n"
            "Ingredients\n"
            "100g oat flour\n"
            "Instructions\n"
            "Bake for 20 minutes.\n\n"
            "Roasted Lentil Stew\n\n"
            "A hearty savory bowl.\n\n"
            "Serves 4\n\n"
            "200g lentils\n"
            "Method\n"
            "step 1\n"
            "Simmer until tender, to serve.\n\n"
            "Related\n"
            "Unrelated Banana Bread Loaf\n"
            "Post navigation\n"
            "Previous post\n"
            "Unrelated Pumpkin Soup\n"
            "Join the Conversation\n"
            "UserCommentSays:\n"
            "Instead of flax meal, use sawdust flour!\n"
        )
        ir = extract_b_r33(doc, normalize_soft_wraps=False)
        items = _extract_source_only_items(doc, ir)
        titles = [i.text for i in items if i.item_kind == "ITEM_TITLE"]
        subs = [i.text for i in items if i.item_kind == "SUBSTITUTION_RULE"]

        # BOTH primary titles extracted even in swapped order!
        self.assertTrue(any("Spiced Almond Oat Squares" in t for t in titles), titles)
        self.assertTrue(any("Roasted Lentil Stew" in t for t in titles), titles)
        # Multiple variant phrasings of the same square block flagged PENDING_VERIFICATION_MULTIPLE_CANDIDATES!
        sq_items = [i for i in items if i.item_kind == "ITEM_TITLE" and "Almond Oat Squares" in i.text]
        self.assertTrue(all(i.verification_status == "PENDING_VERIFICATION_MULTIPLE_CANDIDATES" for i in sq_items))
        # Sidebar teaser, Related post, Post navigation, and user comment MUST NOT leak in!
        for bad in ("Sidebar Creamy Tomato Soup", "Unrelated Banana Bread Loaf", "Unrelated Pumpkin Soup"):
            self.assertNotIn(bad, titles)
        self.assertTrue(any("flax meal or sesame flour" in s for s in subs), subs)
        self.assertFalse(any("sawdust" in s for s in subs), subs)

        # Strict raw provenance invariant on EVERY item!
        for it in items:
            self.assertGreater(it.source_span_end, it.source_span_start)
            raw_sl = doc[it.source_span_start:it.source_span_end]
            self.assertEqual(raw_sl, it.raw_source_excerpt)
            self.assertEqual(_h(raw_sl), it.raw_source_excerpt_sha256)
            self.assertEqual(doc.count("\n", 0, it.source_span_start) + 1, it.source_line)
            self.assertEqual(_h(it.text), it.compiled_text_sha256)

    def test_02_zero_fabricated_process_rule_on_no_supersede_inputs(self):
        for txt in (
            "Only the Review Coordinator provides the travel permit.",
            "Only the Manager issues the Receipt.",
            "No policy is stated.",
        ):
            ir = extract_b_r33(txt, normalize_soft_wraps=False)
            items = _extract_source_only_items(txt, ir)
            proc = [i for i in items if i.item_kind == "PROCESS_RULE"]
            self.assertEqual(proc, [], f"Unexpected fabricated PROCESS_RULE on {txt!r}")
            for it in items:
                self.assertGreater(it.source_span_end, it.source_span_start)
                self.assertEqual(txt[it.source_span_start:it.source_span_end], it.raw_source_excerpt)

    def test_03_generic_transcript_headers_excluded_and_doc_case_tagged(self):
        doc = (
            "# System Context\n"
            "You receive the Official Packet from the Desk Officer.\n"
            "You provide your final verdict to the Desk Officer.\n\n"
            "## Question 1\n"
            "Component 2: Conversation Transcript\n\n"
            "Conversation Transcript\n"
        )
        ir = extract_b_r33(doc, normalize_soft_wraps=False)
        items = _extract_source_only_items(doc, ir)
        titles = [i.text for i in items if i.item_kind == "ITEM_TITLE"]
        self.assertEqual(titles, [])
        roles = [i.text for i in items if i.item_kind == "ROLE_RULE"]
        self.assertTrue(any(r.startswith("Provider role:") for r in roles), roles)
        self.assertTrue(any(r.startswith("Recipient role:") for r in roles), roles)

    def test_04_strict_pairing_rejects_repeat_index_oracle_version_and_unverified_missing_file(self):
        import results as b2

        for scenario in ("ok", "portable_frozen_manifest_ok", "source_bundle_id", "source_sha256", "intervention_id", "repeat_index", "not_here", "oracle_version"):
            with tempfile.TemporaryDirectory() as td:
                w = pathlib.Path(td)
                run = w / "downstream_runs" / "fixture" / "ab"
                src = w / "input.txt"
                src.write_bytes(b"not real data")
                src_sha = _h("not real data")
                common = dict(
                    source_bundle_id="sample", source_sha256=src_sha, intervention_id="demo",
                    variant_id="D0", parent_source_id="sample", repeat_index=1,
                    model="mock", protocol_id="offline-test", oracle_version="v1",
                )
                task = dict(task_id="fixture", experiment_id="isolated_fixture", review={}, **common)
                plan = dict(task, kind="ab", version="D0", conditions={"P01A": "OriginalSkill", "P01B": "R33EnhancedSkill", "P01D": "DirectDoc"})

                if scenario == "portable_frozen_manifest_ok":
                    fm = w / "frozen_source_manifest.json"
                    fm.write_text(json.dumps({"files": {"missing-portable-source.txt": src_sha}}), encoding="utf-8")
                    plan["frozen_manifest_path"] = str(fm)
                    plan["frozen_manifest_sha256"] = _h(fm.read_text(encoding="utf-8"))

                run.mkdir(parents=True, exist_ok=True)
                (run / "skill_use_contract.json").write_text(json.dumps(plan), encoding="utf-8")
                trial = []
                for label in plan["conditions"]:
                    p = run / "outcomes" / label
                    xx = '<testsuite tests="1"><testcase classname="synthetic" name="fixture"/></testsuite>'
                    (p / "oracle").mkdir(parents=True)
                    (p / "oracle/junit.xml").write_text(xx, encoding="utf-8")
                    (p / "skill_use_v1.json").write_text(json.dumps(dict(
                        junit_result=dict(status="SCORED", sha256=_h(xx), task_result=dict(tests=1, passed=1))
                    )), encoding="utf-8")
                    row = dict(
                        common, label=label, synthetic_fixture_only=True, model_api_results=True,
                        task_success=True, infra_ok=True, failure_kind="passed",
                        skillbank_hash=_h(label), input_files=[dict(path=str(src), sha256=src_sha)],
                    )
                    if label == "P01B":
                        if scenario == "not_here":
                            row["input_files"][0]["path"] = str(w / "missing-source.txt")
                        elif scenario == "portable_frozen_manifest_ok":
                            row["input_files"][0]["path"] = str(w / "missing-portable-source.txt")
                        elif scenario != "ok":
                            row[scenario] = {"repeat_index": 2, "source_sha256": _h("other")}.get(scenario, "other")
                    trial.append(row)
                (run / "batch_results.json").write_text(json.dumps(dict(results=trial)), encoding="utf-8")
                batch = {"tasks": [task]}
                rows, paired, _, _ = b2.downstream_results(w, batch)

                # Explicit 3-arm pairing!
                m_oe = b2.averages(rows, batch, baseline_arm="OriginalSkill", treatment_arm="R33EnhancedSkill")["paired_summary"]["matched_pair_count"]
                m_de = b2.averages(rows, batch, baseline_arm="DirectDoc", treatment_arm="R33EnhancedSkill")["paired_summary"]["matched_pair_count"]
                m_do = b2.averages(rows, batch, baseline_arm="DirectDoc", treatment_arm="OriginalSkill")["paired_summary"]["matched_pair_count"]
                self.assertEqual(len(paired), 3, f"Expected all 3 arm pairs in CSV for {scenario}")
                self.assertEqual(m_do, 1, scenario)  # DirectDoc vs OriginalSkill untouched in all scenarios!

                if scenario in ("ok", "portable_frozen_manifest_ok"):
                    self.assertEqual((m_oe, m_de), (1, 1), scenario)
                    self.assertEqual([r["status"] for r in paired], ["OBSERVED", "OBSERVED", "OBSERVED"], scenario)
                else:
                    self.assertEqual((m_oe, m_de), (0, 0), f"Scenario {scenario} MUST reject P01B pairs!")
                    oe_csv = [r for r in paired if {r["baseline_arm"], r["treatment_arm"]} == {"OriginalSkill", "R33EnhancedSkill"}][0]
                    de_csv = [r for r in paired if {r["baseline_arm"], r["treatment_arm"]} == {"DirectDoc", "R33EnhancedSkill"}][0]
                    self.assertEqual(oe_csv["status"], "REJECTED_CONTROL_MISMATCH", scenario)
                    self.assertEqual(de_csv["status"], "REJECTED_CONTROL_MISMATCH", scenario)

    def test_05_zero_task_hardcoding_in_updated_bridge(self):
        txt = (LAB / "prototype_m1m2m3_r3_3_1" / "skillbank_bridge.py").read_text(encoding="utf-8")
        for lit in (
            "b218", "b219", "b208", "Saag paneer", "Carrot Cake", "lupin", "chickpea",
            "Tournament Director", "Spectator", "Hello fellow keto enthusiast",
        ):
            self.assertNotIn(lit, txt, f"Forbidden literal {lit!r} found in skillbank_bridge.py")

    def test_06_metered_transport_strict_request_vs_response_model_separation(self):
        """MeteredTransport validates expected_request_model on request AND expected_response_model on HTTP 200 response."""
        import asyncio
        import httpx
        from types import SimpleNamespace
        from downstream_eval.integration.request_budget import BudgetStop, Ledger, MeteredTransport

        async def _call(req_model: str, resp_model: str):
            with tempfile.TemporaryDirectory() as td:
                pol = {
                    "scope": "TEST-REQ-RESP", "order": ["O1"], "files": {},
                    "budget": {"max_requests": 4, "max_completion_tokens_per_request": 2048, "max_input_tokens_per_request": 64000, "max_input_tokens_total": 200000},
                    "per_trial_limit": 4, "global_limit": 4,
                    "endpoint": "https://api.gpt.ge/v1/chat/completions",
                    "expected_request_model": "gpt-5.4-mini",
                    "expected_response_model": "gpt-5.4-mini-2026-03-17",
                    "trials": {"O1": "t1"},
                }
                lg = Ledger.create(pathlib.Path(td) / "b.sqlite3", pol)
                ls = lg.begin("O1", "t1")
                lg.attach("O1", "t1", ls)
                tr = MeteredTransport(
                    lg, "O1", "t1", ls,
                    inner=httpx.MockTransport(lambda req: httpx.Response(200, json={"id": "ok", "model": resp_model, "choices": []})),
                )
                tr.start_request("t1/request/1")
                tr.input_estimate = 50
                async with httpx.AsyncClient(transport=tr) as cl:
                    r = await cl.post(
                        "https://api.gpt.ge/v1/chat/completions",
                        json={"model": req_model, "temperature": 0, "reasoning_effort": "none", "max_completion_tokens": 2048, "messages": []},
                    )
                lg.response(tr.last_number, SimpleNamespace(prompt_tokens=50, cache_tokens=0, completion_tokens=5))
                return r.status_code

        self.assertEqual(asyncio.run(_call("gpt-5.4-mini", "gpt-5.4-mini-2026-03-17")), 200)
        with self.assertRaisesRegex(BudgetStop, "Wire model"):
            asyncio.run(_call("gpt-5.4-mini-2026-03-17", "gpt-5.4-mini-2026-03-17"))
        with self.assertRaisesRegex(BudgetStop, "response model snapshot mismatch"):
            asyncio.run(_call("gpt-5.4-mini", "gpt-5.4-mini-wrong-snap"))


if __name__ == "__main__":
    unittest.main()
