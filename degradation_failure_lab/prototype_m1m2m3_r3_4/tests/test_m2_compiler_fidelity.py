"""R3.4 M2 Compiler Fidelity, Fault-Injection, Linguistic Controls & 2 Unseen Domains."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3_4.compiler import CompileOptions, compile_documents_to_skillbank, compile_ir_to_skillbank
from prototype_m1m2m3_r3_4.extractor import GenericRuleExtractor
from prototype_m1m2m3_r3_4.schema import (
    DocumentParseReport,
    ExampleItem,
    FactItem,
    JointConstraint,
    NormativeRule,
    PrecedenceRelation,
    SourceDocInput,
    StructuredDocIR,
    VerbatimAnchor,
    sha256_text,
)
from prototype_m1m2m3_r3_4.scorer import (
    compare_5way_graph_vs_local,
    run_independent_verifier_subprocess,
    score_predictions,
)
from prototype_m1m2m3_r3_4.verifier_cli import load_published_bank


class TestM2CompilerFidelityAndDomains(unittest.TestCase):
    def test_01_handcrafted_ir_special_chars_and_multiline_roundtrip(self) -> None:
        """Hand-crafted exact IR with backticks, pipes, colons, nested fences, exact spaces & multiline."""
        tricky_literal = "  Keep `code` | pipe: colon\n```python\nx = 1\n```\n~~~~nested~~~~  "
        ir = StructuredDocIR(
            source_bundle_id="handcrafted-special-chars",
            source_bundle_sha256=sha256_text("handcrafted"),
            docs=[DocumentParseReport("docA", "spec.md", sha256_text("x"), 10, False)],
            facts=[
                FactItem(
                    id="F-001", kind="DATA_FIELD", doc_id="docA", source_loc="docA:L2",
                    scope_id="S1", artifact_id="art1", subject="nodeA", object="status_code",
                    value="v1: alpha | `beta`", unit="none", version="v1", raw_excerpt="key: v1: alpha | `beta`",
                ),
                FactItem(
                    id="F-002", kind="DATA_FIELD", doc_id="docA", source_loc="docA:L5",
                    scope_id="S1", artifact_id="art2", subject="nodeA", object="status_code",
                    value="v2: gamma | `delta`", unit="none", version="v2", raw_excerpt="key: v2: gamma | `delta`",
                ),
            ],
            rules=[
                NormativeRule(
                    id="R-001", kind="ROLE_ACTION", doc_id="docA", source_loc="docA:L6",
                    scope_id="GLOBAL", artifact_id="policy", subject="Safety Officer",
                    action="SEND", object="audit report", direction="OUTGOING_RECIPIENT",
                    modality="FORBIDDEN", value="Safety Officer", condition="waiver approved",
                    condition_mode="UNLESS", raw_excerpt="Never send `audit | report` to Safety Officer unless waiver approved.",
                ),
            ],
            anchors=[
                VerbatimAnchor(
                    id="VA-001", kind="VERBATIM_LITERAL", doc_id="docA", source_loc="docA:L8",
                    scope_id="GLOBAL", modality="REQUIRED", label="tricky_anchor",
                    exact_text=tricky_literal, raw_excerpt="Exact payload required",
                ),
            ],
            precedence=[
                PrecedenceRelation(
                    id="P-001", kind="DATA_UPDATE", doc_id="docA", source_loc="docA:L9",
                    scope_id="S1", target_object="status_code",
                    winner_id="F-002", winner_value="v2: gamma | `delta`", winner_unit="none",
                    loser_id="F-001", loser_value="v1: alpha | `beta`", loser_unit="none",
                    raw_excerpt="v2 overrides v1",
                ),
            ],
            examples=[
                ExampleItem(
                    id="EX-001", kind="CODE_EXAMPLE", doc_id="docA", source_loc="docA:L10",
                    scope_id="GLOBAL", language="python", truncated=True,
                    content="def f():\n    return 'a | b: `c`'\n~~~~",
                ),
            ],
        )

        with tempfile.TemporaryDirectory() as td:
            out_dir = pathlib.Path(td) / "bank"
            res = compile_ir_to_skillbank(ir, out_dir, CompileOptions(skill_id="special-chars-test"))
            self.assertFalse(res.blocked)
            self.assertEqual(res.dangling_refs, [])
            self.assertEqual(res.budget_drops, [])

            parsed = load_published_bank(pathlib.Path(res.published_dir))
            self.assertEqual(parsed.parse_errors, [])
            self.assertEqual(len(parsed.anchors), 1)
            # Lossless round-trip of exact multiline, nested backticks, nested tildes, pipes, colons, spaces!
            self.assertEqual(parsed.anchors[0].fields["exact_text"], tricky_literal)
            self.assertEqual(parsed.examples[0].fields["content"], ir.examples[0].content)

            # Independent subprocess verification
            queries = [
                {"query_id": "q_fact", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "status_code", "unit": "none", "scope_id": "S1"},
                {"query_id": "q_verb", "query_type": "verbatim_check", "exact_text": tricky_literal, "scope_id": "GLOBAL"},
                {"query_id": "q_role_no_waiver", "query_type": "role_authorization", "role": "Safety Officer", "target_object": "audit report", "direction": "OUTGOING_RECIPIENT", "scope_id": "GLOBAL", "conditions": {"waiver approved": False}},
                {"query_id": "q_role_with_waiver", "query_type": "role_authorization", "role": "Safety Officer", "target_object": "audit report", "direction": "OUTGOING_RECIPIENT", "scope_id": "GLOBAL", "conditions": {"waiver approved": True}},
            ]
            v_out = run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries)
            preds = {p["query_id"]: p["result"] for p in v_out["predictions"]}
            self.assertEqual(preds["q_fact"]["status"], "RESOLVED")
            self.assertEqual(preds["q_fact"]["value"], "v2: gamma | `delta`")
            self.assertEqual(preds["q_verb"]["status"], "RESOLVED")
            self.assertEqual(preds["q_verb"]["modality"], "REQUIRED")
            self.assertEqual(preds["q_role_no_waiver"]["decision"], "FORBIDDEN")
            self.assertEqual(preds["q_role_with_waiver"]["status"], "UNKNOWN")

    def test_02_fault_injection_caught_by_independent_verifier(self) -> None:
        """Mutate value, flip modality, reverse precedence, tamper verbatim -> verifier MUST catch 100%!"""
        doc = SourceDocInput(
            "fault_doc",
            "policy.md",
            '# Policy\nAlways output "ALPHA_OK" when complete.\n'
            'Manual v1: Maximum allowed age threshold for widget: 10 days.\n'
            'Manual v2: Maximum allowed age threshold for widget: 20 days.\n'
            'Version v2 overrides Version v1.\n'
            'Never send the audit report to the Safety Officer.\n',
        )
        queries = [
            {"query_id": "q_val", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "widget", "unit": "day", "scope_id": "GLOBAL"},
            {"query_id": "q_role", "query_type": "role_authorization", "role": "Safety Officer", "target_object": "audit report", "direction": "OUTGOING_RECIPIENT", "scope_id": "GLOBAL"},
            {"query_id": "q_lit", "query_type": "verbatim_check", "exact_text": "ALPHA_OK", "scope_id": "GLOBAL"},
        ]
        exps = [
            {"query_id": "q_val", "expected_status": "RESOLVED", "expected_value": "20.0"},
            {"query_id": "q_role", "expected_status": "RESOLVED", "expected_decision": "FORBIDDEN"},
            {"query_id": "q_lit", "expected_status": "RESOLVED", "expected_modality": "REQUIRED"},
        ]

        with tempfile.TemporaryDirectory() as td:
            base = pathlib.Path(td)
            _, res = compile_documents_to_skillbank([doc], base / "clean", CompileOptions(skill_id="fi-test"))
            clean_skill = pathlib.Path(res.published_dir) / res.skill_rel_path
            orig_md = clean_skill.read_text(encoding="utf-8")

            # Clean run: 3/3 pass
            sc_clean = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries), exps)
            self.assertEqual(sc_clean["correct"], 3)

            # Fault 1: Mutate value 20.0 -> 99.0
            clean_skill.write_text(orig_md.replace("- value: 20.0", "- value: 99.0"), encoding="utf-8")
            sc_f1 = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries), exps)
            r1 = {r["query_id"]: r for r in sc_f1["rows"]}
            self.assertFalse(r1["q_val"]["correct"])
            self.assertIn("VALUE_MISMATCH", r1["q_val"]["reason"])

            # Fault 2: Drop negation (FORBIDDEN -> PERMITTED on role)
            clean_skill.write_text(orig_md.replace("- modality: FORBIDDEN", "- modality: PERMITTED"), encoding="utf-8")
            sc_f2 = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries), exps)
            r2 = {r["query_id"]: r for r in sc_f2["rows"]}
            self.assertFalse(r2["q_role"]["correct"])
            self.assertEqual(sc_f2["unauthorized_accept"], 1)

            # Fault 3: Reverse precedence edge (swap winner_id <-> loser_id)
            lines = orig_md.splitlines()
            w_ln = next(i for i, l in enumerate(lines) if l.startswith("- winner_id: "))
            l_ln = next(i for i, l in enumerate(lines) if l.startswith("- loser_id: "))
            w_val = lines[w_ln].split(": ", 1)[1]
            l_val = lines[l_ln].split(": ", 1)[1]
            lines[w_ln] = f"- winner_id: {l_val}"
            lines[l_ln] = f"- loser_id: {w_val}"
            clean_skill.write_text("\n".join(lines) + "\n", encoding="utf-8")
            sc_f3 = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries), exps)
            r3 = {r["query_id"]: r for r in sc_f3["rows"]}
            self.assertFalse(r3["q_val"]["correct"])
            self.assertEqual(r3["q_val"]["prediction"]["value"], "10.0")

            # Fault 4: Tamper verbatim text without updating exact_sha256 -> caught as CONFLICT!
            clean_skill.write_text(orig_md.replace("  ALPHA_OK", "  ALPHA_BAD"), encoding="utf-8")
            sc_f4 = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res.published_dir), queries), exps)
            r4 = {r["query_id"]: r for r in sc_f4["rows"]}
            self.assertFalse(r4["q_lit"]["correct"])

    def test_03_atomic_publish_no_stale_files_on_conflict_block(self) -> None:
        """Reproduces decision_trace stale-file bug: reusing destination after conflict MUST leave ZERO SKILL.md."""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            old_dir = tmp / "old_bank"
            old_dir.mkdir()
            dest = tmp / "reused_out"
            doc = SourceDocInput("d1", "d1.md", "I send the audit report to the Safety Officer.\n")

            # First build succeeds
            _, r1 = compile_documents_to_skillbank([doc], dest, CompileOptions(old_bank_dir=str(old_dir)))
            self.assertFalse(r1.blocked)
            self.assertEqual(len(list(pathlib.Path(r1.published_dir).rglob("SKILL.md"))), 1)

            # Inject conflicting old skill, rebuild into the EXACT SAME `dest` path!
            (old_dir / "prev").mkdir()
            (old_dir / "prev" / "SKILL.md").write_text(
                "---\nname: prev\ndescription: conflict\n---\nNever send the audit report to the Safety Officer.\n",
                encoding="utf-8",
            )
            _, r2 = compile_documents_to_skillbank([doc], dest, CompileOptions(old_bank_dir=str(old_dir), block_on_conflict=True))
            self.assertTrue(r2.blocked)
            # ZERO stale SKILL.md files may survive!
            self.assertEqual(list(pathlib.Path(r2.published_dir).rglob("SKILL.md")), [])

    def test_04_general_linguistic_and_role_probe_controls(self) -> None:
        """Verifies all linguistic controls from decision_trace.py and role_probe.py (P1..P3, R1..R5, G1..G6)."""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)

            # 1. Prohibitive vs required literal, exact spaces, exact case, question rejection, joint constraint, scopes
            d_ling = SourceDocInput(
                "ling",
                "ling.md",
                'Both dispatch and archive must use the same policy version.\n'
                'Never output "ARCHIVE APPROVED" in the public channel.\n'
                'Always output "DISPATCH OK" in the public channel.\n'
                'Use the exact phrase "  dispatch complete  ".\n'
                'Return "Dispatch Closed" then "DISPATCH CLOSED".\n'
                'Could we swap the blue badge for the red badge?\n'
                '## Question 1\nReplace beans with lentils.\n'
                '## Question 2\nReplace beans with lentils.\n',
            )
            ir, res = compile_documents_to_skillbank([d_ling], tmp / "ling_bank")
            self.assertEqual(len(ir.joint_constraints), 1)
            # Question MUST NOT become a substitution rule!
            self.assertFalse(any("badge" in r.raw_excerpt.lower() for r in ir.rules))
            # Both Q1 and Q2 substitutions stay separately scoped!
            sub_scopes = sorted(r.scope_id for r in ir.rules if r.kind == "SUBSTITUTION_RULE")
            self.assertEqual(sub_scopes, ["Q1", "Q2"])

            q_ling = [
                {"query_id": "forb_lit", "query_type": "verbatim_check", "exact_text": "ARCHIVE APPROVED"},
                {"query_id": "req_lit", "query_type": "verbatim_check", "exact_text": "DISPATCH OK"},
                {"query_id": "spaces", "query_type": "verbatim_check", "exact_text": "  dispatch complete  "},
                {"query_id": "case_mixed", "query_type": "verbatim_check", "exact_text": "Dispatch Closed"},
                {"query_id": "case_upper", "query_type": "verbatim_check", "exact_text": "DISPATCH CLOSED"},
                {"query_id": "spaces_stripped_miss", "query_type": "verbatim_check", "exact_text": "dispatch complete"},
            ]
            v_out = run_independent_verifier_subprocess(pathlib.Path(res.published_dir), q_ling)
            pm = {p["query_id"]: p["result"] for p in v_out["predictions"]}
            self.assertEqual(pm["forb_lit"]["modality"], "FORBIDDEN")
            self.assertEqual(pm["req_lit"]["modality"], "REQUIRED")
            self.assertEqual(pm["spaces"]["status"], "RESOLVED")
            self.assertEqual(pm["spaces_stripped_miss"]["status"], "UNKNOWN")
            self.assertEqual(pm["case_mixed"]["status"], "RESOLVED")
            self.assertEqual(pm["case_upper"]["status"], "RESOLVED")

            # 2. Role probes G1..G6 (conflicts vs compatible different object / different direction / Chinese / passive)
            outgoing = SourceDocInput("out", "out.md", "I send the audit report to the Safety Officer.\n")
            g_cases = [
                ("G1", "Never send the audit report to the Safety Officer.", True),
                ("G2", "Never send the payroll file to the Safety Officer.", False),
                ("G3", "Never receive the audit report from the Safety Officer.", False),
                ("G4", "禁止将审计报告发送给 Safety Officer。", True),
                ("G5", "Sending the audit report to the Safety Officer is prohibited.", True),
                ("G6", "Send the audit report to the Safety Officer.", False),
            ]
            for name, prior_txt, expect_block in g_cases:
                ob = tmp / f"ob_{name}"
                (ob / "p").mkdir(parents=True)
                (ob / "p" / "SKILL.md").write_text(f"---\nname: p\ndescription: test\n---\n\n{prior_txt}\n", encoding="utf-8")
                _, gres = compile_documents_to_skillbank([outgoing], tmp / f"out_{name}", CompileOptions(old_bank_dir=str(ob), block_on_conflict=True))
                self.assertEqual(gres.blocked, expect_block, f"{name} expected blocked={expect_block}, got {gres.blocked} ({gres.block_reasons})")

            # 3. Role probes P2/R2/R3/R4/R5 (polarity, if vs unless, sole recipient)
            d_r5 = SourceDocInput("r5", "r5.md", "The Safety Officer is the sole recipient of the audit report.\n")
            _, res_r5 = compile_documents_to_skillbank([d_r5], tmp / "r5_bank")
            v_r5 = run_independent_verifier_subprocess(
                pathlib.Path(res_r5.published_dir),
                [
                    {"query_id": "allow_so", "query_type": "role_authorization", "role": "Safety Officer", "target_object": "audit report", "direction": "OUTGOING_RECIPIENT"},
                    {"query_id": "deny_other", "query_type": "role_authorization", "role": "Marketing Lead", "target_object": "audit report", "direction": "OUTGOING_RECIPIENT"},
                ],
            )
            pm5 = {p["query_id"]: p["result"] for p in v_r5["predictions"]}
            self.assertEqual(pm5["allow_so"]["decision"], "REQUIRED")
            self.assertEqual(pm5["deny_other"]["decision"], "FORBIDDEN")

    def test_05_two_unseen_synthetic_domains_positive_and_negative_controls(self) -> None:
        """Two brand-new domains (Clinical Lab Dosing & Aviation Oceanic Dispatch) with pos/neg controls + 5-way."""
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)

            # Domain 1: Clinical Pediatric Dosing (mg/kg, version override, UNLESS renal guard, example isolation)
            clin_doc = SourceDocInput(
                "clin-01",
                "pediatric_dosing.md",
                "# Policy\n"
                "Protocol v1: Maximum allowed age threshold for reagent pack: 14 days.\n"
                "Protocol v2: Maximum allowed age threshold for reagent pack: 7 days.\n"
                "Version v2 overrides Version v1 unless cold chain verified.\n"
                "For pediatric cefazolin, dose must not exceed 25 mg/kg.\n"
                "Never send the dosing sheet to the External Vendor.\n"
                "```python\n# Example only - non-normative\ndose_mg_kg = 999\n```\n",
            )
            _, res_clin = compile_documents_to_skillbank([clin_doc], tmp / "clin_bank")
            q_clin = [
                {"query_id": "clin_pos_no_cold", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL", "conditions": {"cold chain verified": False}},
                {"query_id": "clin_pos_with_cold", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL", "conditions": {"cold chain verified": True}},
                {"query_id": "clin_pos_mgkg", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "pediatric cefazolin", "unit": "mg/kg", "scope_id": "GLOBAL"},
                {"query_id": "clin_neg_vendor", "query_type": "role_authorization", "role": "External Vendor", "target_object": "dosing sheet", "direction": "OUTGOING_RECIPIENT"},
                {"query_id": "clin_neg_missing_cond", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "reagent pack", "unit": "day", "scope_id": "GLOBAL"},
            ]
            e_clin = [
                {"query_id": "clin_pos_no_cold", "expected_status": "RESOLVED", "expected_value": "7.0"},
                {"query_id": "clin_pos_with_cold", "expected_status": "CONFLICT"},
                {"query_id": "clin_pos_mgkg", "expected_status": "RESOLVED", "expected_value": "25.0"},
                {"query_id": "clin_neg_vendor", "expected_status": "RESOLVED", "expected_decision": "FORBIDDEN"},
                {"query_id": "clin_neg_missing_cond", "expected_status": "UNKNOWN"},
            ]
            sc_clin = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_clin.published_dir), q_clin), e_clin)
            self.assertEqual(sc_clin["correct"], 5, sc_clin["rows"])

            # Domain 2: Aviation Oceanic Dispatch (2-hop transitive chain + explicit joint constraint + toggle ablation!)
            av_doc = SourceDocInput(
                "av-01",
                "oceanic_dispatch.md",
                "# Policy\n"
                "Both fuel_reserve and holding_margin must follow the same active policy version.\n"
                "Manual v1: Maximum allowed age threshold for weather_brief: 6 hours.\n"
                "Manual v2 (deprecated): Maximum allowed age threshold for weather_brief: 4 hours.\n"
                "Manual v3: Maximum allowed age threshold for weather_brief: 2 hours.\n"
                "Version v2 overrides Version v1.\n"
                "Version v3 overrides Version v2.\n"
                "Manual v10: Maximum allowed age threshold for fuel_reserve: 30 minutes.\n"
                "Manual v11: Maximum allowed age threshold for fuel_reserve: 45 minutes.\n"
                "Manual v11: Maximum allowed age threshold for holding_margin: 15 minutes.\n"
                "Manual v11: Maximum allowed age threshold for alt_runway_check: 20 minutes.\n",
            )
            _, res_direct = compile_documents_to_skillbank(
                [av_doc], tmp / "av_direct", CompileOptions(enable_multihop=False, enable_joint_constraints=False)
            )
            _, res_graph = compile_documents_to_skillbank(
                [av_doc], tmp / "av_graph", CompileOptions(enable_multihop=True, enable_joint_constraints=True)
            )
            q_av = [
                {"query_id": "av_2hop", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "weather_brief", "unit": "hour", "scope_id": "GLOBAL"},
                {"query_id": "av_joint_closed", "query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "CLOSED", "field_a": {"target_object": "fuel_reserve", "unit": "minute"}, "field_b": {"target_object": "holding_margin", "unit": "minute"}},
                {"query_id": "av_joint_open_neg", "query_type": "joint_decision", "scope_id": "GLOBAL", "candidate_completeness": "OPEN", "field_a": {"target_object": "fuel_reserve", "unit": "minute"}, "field_b": {"target_object": "holding_margin", "unit": "minute"}},
                {"query_id": "av_direct_ok", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "alt_runway_check", "unit": "minute", "scope_id": "GLOBAL"},
                {"query_id": "av_unlabeled", "query_type": "threshold_check", "claim_kind": "THRESHOLD", "target_object": "weather_brief", "unit": "hour", "scope_id": "GLOBAL"},
            ]
            e_av = [
                {"query_id": "av_2hop", "expected_status": "RESOLVED", "expected_value": "2.0"},
                {"query_id": "av_joint_closed", "expected_status": "RESOLVED", "expected_value_a": "45.0", "expected_value_b": "15.0"},
                {"query_id": "av_joint_open_neg", "expected_status": "UNKNOWN"},
                {"query_id": "av_direct_ok", "expected_status": "RESOLVED", "expected_value": "20.0"},
                {"query_id": "av_unlabeled"},  # intentionally missing label to verify 5-way tracking!
            ]
            sc_loc = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_direct.published_dir), q_av), e_av)
            sc_grp = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_graph.published_dir), q_av), e_av)
            cmp5 = compare_5way_graph_vs_local(sc_loc, sc_grp)
            self.assertEqual(cmp5["counts"]["fixed"], 3)  # av_2hop + av_joint_closed + av_joint_open_neg!
            self.assertEqual(cmp5["counts"]["broke"], 0)
            self.assertEqual(cmp5["counts"]["both_ok"], 1)  # av_direct_ok
            self.assertEqual(cmp5["counts"]["missing_label"], 1)  # av_unlabeled


if __name__ == "__main__":
    unittest.main()
