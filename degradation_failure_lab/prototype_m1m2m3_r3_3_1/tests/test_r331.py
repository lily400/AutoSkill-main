"""R3.3.1 Independent Unit & Adversarial Tests (Synthetic Unseen Domains, Strict Pairing, Bridge & Zero-Hardcoding)."""
from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

LAB = pathlib.Path(__file__).resolve().parents[2]
for p in (LAB, LAB / "src", LAB / "tests", LAB / "scripts" / "sgb" / "b2"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3_1.contract_parser_v2 import (
    normalize_contract_soft_wraps,
    parse_public_contract_v2,
)
from prototype_m1m2m3_r3_3_1.skillbank_bridge import (
    compile_r331_skillbank_candidate,
    run_protocol_driven_mock_delivery,
)
from prototype_m1m2m3_r3_3_1.solver_v2 import execute_r331_query


class TestR331ContractStrictPairingAndBridge(unittest.TestCase):
    def test_01_safe_soft_wrap_never_crosses_headings_lists_code_or_rules(self):
        raw = (
            "# Section One\n"
            "First rule sentence ends here.\n"
            "Second independent sentence starts here.\n"
            "- Only packages from the authoritative\n"
            "  role are eligible.\n"
            "- Adjacent list item must stay separate\n"
            "```python\n"
            "x = 1\n"
            "y = 2\n"
            "```\n"
            "| col1 | col2 |\n"
            "| a | b |\n"
        )
        norm, lmap, joins = normalize_contract_soft_wraps(raw)
        self.assertEqual(joins, 1)
        self.assertIn("- Only packages from the authoritative role are eligible.\n", norm)
        self.assertIn("# Section One\nFirst rule sentence ends here.\nSecond independent sentence starts here.\n", norm)
        self.assertIn("x = 1\ny = 2\n", norm)
        self.assertIn("| col1 | col2 |\n| a | b |\n", norm)
        # Verify line map preserves raw line span for the joined bullet
        joined_entries = [m for m in lmap if m.joined_breaks > 0]
        self.assertEqual(len(joined_entries), 1)
        self.assertEqual((joined_entries[0].raw_start_line, joined_entries[0].raw_end_line), (4, 5))

    def test_02_unseen_synthetic_domains_exclusivity_negation_unresolved_and_exceptions(self):
        # Unseen Domain 1: Clinical Lab Specimen Release (Pathology Director vs Lab Courier)
        src_med = "# Lab Rules\nYou receive the Specimen Release from the Pathology Director.\n"
        ir_med = extract_b_r33(src_med)
        self.assertTrue(any(c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.value == "Pathology Director" for c in ir_med.claims))
        pkgs_med = [
            {"package_id": "sp1", "source_role": "Lab Courier", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}},
        ]
        # 2a. Affirmative reworded exclusivity + Disregard status + wrap
        pc_excl = parse_public_contract_v2(
            "- A record is eligible only if its source role is the official\n"
            "  issuing role.\n"
            "- Disregard records with provisional or revoked statuses unless countersigned by board.\n"
        )
        self.assertEqual(pc_excl.exclusivity_status, "EXCLUSIVITY_CONFIRMED")
        self.assertIn("provisional", pc_excl.excluded_statuses)
        self.assertIn("revoked", pc_excl.excluded_statuses)
        self.assertEqual(len(pc_excl.status_exceptions), 2)
        res_ex = execute_r331_query(ir_med, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": pkgs_med}, public_contract_v2=pc_excl)
        self.assertEqual((res_ex["status"], res_ex["source_package_id"]), ("RESOLVED", None))
        # Positive check: authoritative Pathology Director IS accepted!
        res_auth = execute_r331_query(
            ir_med,
            {"query_type": "package_selection", "scope_id": "GLOBAL",
             "decision_packages": [{"package_id": "sp_ok", "source_role": "Pathology Director", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]},
            public_contract_v2=pc_excl,
        )
        self.assertEqual((res_auth["status"], res_auth["source_package_id"]), ("RESOLVED", "sp_ok"))

        # 2b. Explicitly NEGATED / open-role -> NO_EXCLUSIVITY -> allows Lab Courier!
        pc_open = parse_public_contract_v2("Records from any valid role are eligible.\n")
        self.assertEqual(pc_open.exclusivity_status, "NO_EXCLUSIVITY")
        res_open = execute_r331_query(ir_med, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": pkgs_med}, public_contract_v2=pc_open)
        self.assertEqual((res_open["status"], res_open["source_package_id"]), ("RESOLVED", "sp1"))

        # 2c. Ambiguous exclusivity cue -> EXCLUSIVITY_UNRESOLVED -> NEVER silently accept Lab Courier / Spectator!
        pc_amb = parse_public_contract_v2("Eligibility is restricted to senior source role holders depending on regional charter.\n")
        self.assertEqual(pc_amb.exclusivity_status, "EXCLUSIVITY_UNRESOLVED")
        res_amb = execute_r331_query(ir_med, {"query_type": "package_selection", "scope_id": "GLOBAL", "decision_packages": pkgs_med}, public_contract_v2=pc_amb)
        self.assertEqual(res_amb["status"], "UNKNOWN")
        self.assertEqual(res_amb["reason"], "PUBLIC_CONTRACT_EXCLUSIVITY_UNRESOLVED")

        # Unseen Domain 2: Maritime Port Clearance (Harbor Inspector vs Freight Broker) with conflicting exclusivity
        src_port = "# Maritime Rules\nYou receive the Port Clearance from the Harbor Inspector.\n"
        ir_port = extract_b_r33(src_port)
        self.assertTrue(any(c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.value == "Harbor Inspector" for c in ir_port.claims))
        pc_conf = parse_public_contract_v2(
            "Only permits issued by the designated authority are valid.\n"
            "Permits from any valid role are eligible.\n"
        )
        self.assertEqual(pc_conf.exclusivity_status, "EXCLUSIVITY_UNRESOLVED")
        res_conf = execute_r331_query(
            ir_port,
            {"query_type": "package_selection", "scope_id": "GLOBAL",
             "decision_packages": [{"package_id": "pc1", "source_role": "Freight Broker", "status": "official", "votes": {"side_left": "PASS", "side_right": "PASS"}}]},
            public_contract_v2=pc_conf,
        )
        self.assertEqual(res_conf["status"], "UNKNOWN")

    def test_03_downstream_results_to_averages_and_csv_strict_provenance_consistency(self):
        import results as b2_results
        from downstream_eval.scoring.cohort_stats import TrialIdentity, TrialOutcome, pair_cross_condition_degradation

        def _H(b: bytes) -> str:
            return hashlib.sha256(b).hexdigest()

        for scenario in ("control", "source_bundle_id", "source_sha256", "intervention_id", "missing_sha", "file_conflict", "model"):
            with tempfile.TemporaryDirectory() as td:
                work = pathlib.Path(td)
                src_file = work / "src.md"
                src_file.write_bytes(b"original source content")
                src_sha = _H(b"original source content")
                run = work / "downstream_runs" / "fixture" / "ab"
                ident = {
                    "source_bundle_id": "sb-001",
                    "source_sha256": src_sha,
                    "intervention_id": "int-001",
                    "model": "test-model",
                    "repeat_index": 1,
                    "oracle_version": "v1",
                }
                task = {"task_id": "fixture", "experiment_id": "exp_mock", "review": {}, **ident}
                plan = dict(task, kind="ab", version="D0", conditions={"P01A": "OriginalSkill", "P01B": "ImprovedSkill"})
                (run).mkdir(parents=True, exist_ok=True)
                (run / "skill_use_contract.json").write_text(json.dumps(plan), encoding="utf-8")
                trials = []
                for lbl in ("P01A", "P01B"):
                    op = run / "outcomes" / lbl / "oracle"
                    op.mkdir(parents=True, exist_ok=True)
                    xml_bytes = b'<testsuite name="t" tests="1"><testcase classname="m" name="c1"/></testsuite>'
                    (op / "junit.xml").write_bytes(xml_bytes)
                    (run / "outcomes" / lbl / "skill_use_v1.json").write_text(json.dumps({
                        "junit_result": {"status": "SCORED", "sha256": _H(xml_bytes), "task_result": {"tests": 1, "passed": 1}}
                    }), encoding="utf-8")
                    rec = dict(ident, label=lbl, model_api_results=True, task_success=True, infra_ok=True, failure_kind="passed",
                               input_files=[{"path": str(src_file), "sha256": src_sha}])
                    trials.append(rec)

                if scenario == "source_bundle_id":
                    trials[-1]["source_bundle_id"] = "sb-OTHER"
                elif scenario == "source_sha256":
                    trials[-1]["source_sha256"] = _H(b"other source")
                    trials[-1]["input_files"] = []
                elif scenario == "intervention_id":
                    trials[-1]["intervention_id"] = "int-OTHER"
                elif scenario == "missing_sha":
                    trials[-1]["source_sha256"] = ""
                    trials[-1]["input_files"] = []
                elif scenario == "file_conflict":
                    trials[-1]["input_files"] = [{"path": str(src_file), "sha256": _H(b"tampered")}]
                elif scenario == "model":
                    trials[-1]["model"] = "other-model"

                (run / "batch_results.json").write_text(json.dumps({"results": trials}), encoding="utf-8")
                rows, paired_csv, _, _ = b2_results.downstream_results(work, {"tasks": [task]})
                avg = b2_results.averages(rows, {"tasks": [task]})["paired_summary"]
                if scenario == "control":
                    self.assertEqual(avg["matched_pair_count"], 1, scenario)
                    self.assertEqual(paired_csv[0]["status"], "OBSERVED", scenario)
                else:
                    self.assertEqual(avg["matched_pair_count"], 0, scenario)
                    self.assertEqual(avg["rejected_pair_count"], 1, scenario)
                    self.assertEqual(paired_csv[0]["status"], "REJECTED_CONTROL_MISMATCH", scenario)

        # Cross-condition degradation pairing stays strictly separate from same-condition pairing
        c0 = TrialOutcome(TrialIdentity("e1", "t1", "p1", "h1", "t1a", "P01", "OriginalSkill", "m1", "v1"),
                          "passed", {"c1": True}, source_bundle_id="sb1", source_sha256="aaa", intervention_id="i1",
                          parent_source_id="parent1", variant_id="D0", repeat_index="1", contract_sha256="ctr0",
                          source_provenance_status="VERIFIED")
        c1 = TrialOutcome(TrialIdentity("e1", "t1", "p1", "h2", "t1b", "P01", "OriginalSkill", "m1", "v1"),
                          "task_failure", {"c1": False}, source_bundle_id="sb2", source_sha256="bbb", intervention_id="i1",
                          parent_source_id="parent1", variant_id="D1", repeat_index="1", contract_sha256="ctr1",
                          source_provenance_status="VERIFIED")
        deg = pair_cross_condition_degradation([c0, c1], arm="OriginalSkill", clean_variant="D0", degraded_variant="D1")
        self.assertEqual(deg["matched_pair_count"], 1)
        self.assertAlmostEqual(deg["mean_degradation_delta"], -1.0)

    def test_04_review_enhancement_separates_not_configured_and_bridge_blocks_conflicts(self):
        import review as b2_review

        orig = b"---\nid: s1\nname: s1\ndescription: demo\n---\n\nAlways verify official status.\n"
        _, audit = b2_review.apply_and_verify_enhancement(
            orig,
            body_replacements=[("Always verify official status.", "Always verify official status and exclude draft.")],
            acceptance_kwargs={
                "source_text": "Always verify official status and exclude draft.",
                "required_literals": ["exclude draft"],
            },
            required_layers=("1_file_integrity", "2_source_evidence_binding", "3_literal_constants"),
        )
        acc = audit["acceptance"]
        self.assertFalse(acc["all_ten_layers_passed"])
        self.assertGreater(acc["not_configured_layer_count"], 0)
        self.assertEqual(acc["overall_status"], "PARTIAL_NOT_CONFIGURED")

        # Conflict blocking in SkillBank bridge
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            orig_bank = root / "orig_bank"
            (orig_bank / "old_skill").mkdir(parents=True)
            (orig_bank / "old_skill" / "SKILL.md").write_text(
                '---\nid: old_skill\nname: old_skill\ndescription: old\n---\n\nNever use "Welcome to our synthetic kitchen!".\n',
                encoding="utf-8",
            )
            src = '# System Context\nAlways start with "Welcome to our synthetic kitchen!".\n'
            res = compile_r331_skillbank_candidate(
                source_text=src,
                original_bank_dir=orig_bank,
                out_candidate_dir=root / "cand_blocked",
                source_id="synth-src",
                block_on_conflict=True,
            )
            self.assertTrue(res.blocked_due_to_conflict)
            self.assertGreaterEqual(len(res.conflicts_with_existing), 1)
            self.assertEqual(res.candidate_skill_count, 1)  # conflicting new skill was NOT co-injected!

    def test_05_zero_task_hardcoding_in_r331_core_modules(self):
        pkg = LAB / "prototype_m1m2m3_r3_3_1"
        forbidden = [
            "b207", "b208", "b210", "b217", "b218", "b219", "b220",
            "Tournament Director", "Spectator", "Setting Manager",
            "Hello fellow keto enthusiast", "Saag paneer", "Anglophone",
        ]
        for fname in ("contract_parser_v2.py", "solver_v2.py", "skillbank_bridge.py"):
            txt = (pkg / fname).read_text(encoding="utf-8")
            for lit in forbidden:
                self.assertNotIn(lit, txt, f"Forbidden literal {lit!r} found in {fname}")


if __name__ == "__main__":
    unittest.main()
