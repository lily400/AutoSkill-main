"""R3.4 M2 Real Boundary Suites: b208 end-to-end, b202 (24 permutations + unclosed fences), b205 (multi-event)."""
from __future__ import annotations

import hashlib
import itertools
import json
import pathlib
import sys
import tempfile
import unittest

LAB_ROOT = pathlib.Path(__file__).resolve().parents[2]
if str(LAB_ROOT) not in sys.path:
    sys.path.insert(0, str(LAB_ROOT))

from prototype_m1m2m3_r3_4.compiler import CompileOptions, compile_documents_to_skillbank
from prototype_m1m2m3_r3_4.schema import SourceDocInput
from prototype_m1m2m3_r3_4.scorer import run_independent_verifier_subprocess, score_predictions
from prototype_m1m2m3_r3_4.verifier_cli import load_published_bank


def _load_real_case_docs(case_id: str) -> list[SourceDocInput]:
    reg_path = LAB_ROOT / "data/manifests/sgb/b2/original_bank_registry.v1.jsonl"
    tasks_path = LAB_ROOT / "data/manifests/sgb/tasks.jsonl"
    reg = {r["b2_case"]: r for r in map(json.loads, reg_path.read_text(encoding="utf-8-sig").splitlines()) if r}
    tasks = {r["task_key"]: r for r in map(json.loads, tasks_path.read_text(encoding="utf-8-sig").splitlines()) if r}
    t = tasks[reg[case_id]["task_key"]]
    out: list[SourceDocInput] = []
    for s in t["sources"]:
        p = (LAB_ROOT / s["path"]).resolve()
        raw = p.read_bytes()
        lf = raw.replace(b"\r\n", b"\n")
        assert any(hashlib.sha256(x).hexdigest() == s["sha256"] for x in (raw, lf, lf.replace(b"\n", b"\r\n")))
        out.append(SourceDocInput(doc_id=s["source_id"], filename=p.name, text=lf.decode("utf-8-sig")))
    return out


class TestM2RealBoundaries(unittest.TestCase):
    def test_01_b208_end_to_end_coherent_edits_and_irrelevant_stability(self) -> None:
        """b208 end-to-end: original 40% -> edits 35%/45% followed on disk; unrelated edit stable."""
        (doc,) = _load_real_case_docs("b208")
        q = [{"query_id": "b208_q5", "query_type": "claim_resolution", "claim_kind": "PERCENT_CAP", "target_object": "anglophone", "unit": "percent", "scope_id": "Q5"}]
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            for cap in (40, 35, 45):
                mod = SourceDocInput(doc.doc_id, doc.filename, doc.text.replace("40%", f"{cap}%"))
                _, res = compile_documents_to_skillbank([mod], tmp / f"b208_{cap}")
                self.assertFalse(res.blocked)
                v_out = run_independent_verifier_subprocess(pathlib.Path(res.published_dir), q)
                pred = v_out["predictions"][0]["result"]
                self.assertEqual(pred["status"], "RESOLVED")
                self.assertEqual(pred["value"], f"{float(cap)}")

            # Unrelated edit (append a harmless comment line) -> decision stays 40.0!
            irrel = SourceDocInput(doc.doc_id, doc.filename, doc.text + "\nNote: archival footer verified.\n")
            _, res_ir = compile_documents_to_skillbank([irrel], tmp / "b208_irrel")
            v_ir = run_independent_verifier_subprocess(pathlib.Path(res_ir.published_dir), q)
            self.assertEqual(v_ir["predictions"][0]["result"]["value"], "40.0")

    def test_02_b202_all_24_permutations_unclosed_fences_and_example_isolation(self) -> None:
        """b202: 4 docs all unclosed EOF -> 24 perms byte-identical, prose rules verified, examples NOT normative."""
        docs = _load_real_case_docs("b202")
        self.assertEqual(len(docs), 4)

        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            digests = set()
            first_bank_dir = None

            for idx, perm in enumerate(itertools.permutations(docs)):
                ir, res = compile_documents_to_skillbank(list(perm), tmp / f"perm_{idx}", bundle_id="b202-bundle")
                self.assertFalse(res.blocked)
                # Every single one of the 4 docs has unclosed_code_fence=True preserved!
                self.assertEqual(sum(1 for d in ir.docs if d.unclosed_code_fence), 4)
                digests.add(res.skill_sha256)
                if first_bank_dir is None:
                    first_bank_dir = pathlib.Path(res.published_dir)

            # ALL 24 permutations produce 100% identical published SKILL.md!
            self.assertEqual(len(digests), 1, f"Expected 1 canonical digest across 24 perms, got {len(digests)}")

            # Inspect cross-doc references preserved in published SKILL.md
            parsed = load_published_bank(first_bank_dir)
            all_refs = {ref for d in parsed.source_docs for ref in d.get("cross_doc_refs", "").split(", ") if ref and ref != "none"}
            self.assertIn("#Tag", all_refs)
            self.assertIn("#searching-the-tree", all_refs)
            self.assertIn("#Tag.attrs", all_refs)
            # All 4 truncated code examples recorded as truncated=true
            self.assertEqual(sum(1 for ex in parsed.examples if ex.fields.get("truncated") is True), 4)

            # Independent subprocess read-back: real prose rules PASS; example literals NEVER promoted to normative!
            queries = [
                {"query_id": "ctor_inputs", "query_type": "capability_check", "target_object": "constructor_input", "must_mention": ["string", "filehandle"]},
                {"query_id": "string_filter_exact", "query_type": "capability_check", "target_object": "string_filter", "must_mention": ["tag-name", "exact string"]},
                {"query_id": "tag_mutability", "query_type": "capability_check", "target_object": "tag_name_and_attributes", "must_mention": ["rename", "attributes", "delete"]},
                {"query_id": "ex_html_parser_not_norm", "query_type": "capability_check", "target_object": "parser", "must_mention": ["html.parser"]},
                {"query_id": "ex_blockquote_not_norm", "query_type": "capability_check", "target_object": "tag", "must_mention": ["blockquote"]},
                {"query_id": "ex_verybold_not_norm", "query_type": "capability_check", "target_object": "class", "must_mention": ["verybold"]},
                {"query_id": "ex_id1_not_norm", "query_type": "capability_check", "target_object": "id", "must_mention": ["tag['id'] = 1"]},
                {"query_id": "ex_b_tag_not_norm", "query_type": "capability_check", "target_object": "tag", "must_mention": ["find_all('b')"]},
            ]
            exps = [
                {"query_id": "ctor_inputs", "expected_status": "RESOLVED", "expected_modality": "PERMITTED"},
                {"query_id": "string_filter_exact", "expected_status": "RESOLVED", "expected_modality": "REQUIRED"},
                {"query_id": "tag_mutability", "expected_status": "RESOLVED", "expected_modality": "PERMITTED"},
                {"query_id": "ex_html_parser_not_norm", "expected_status": "UNKNOWN"},
                {"query_id": "ex_blockquote_not_norm", "expected_status": "UNKNOWN"},
                {"query_id": "ex_verybold_not_norm", "expected_status": "UNKNOWN"},
                {"query_id": "ex_id1_not_norm", "expected_status": "UNKNOWN"},
                {"query_id": "ex_b_tag_not_norm", "expected_status": "UNKNOWN"},
            ]
            v_out = run_independent_verifier_subprocess(first_bank_dir, queries)
            sc = score_predictions(v_out, exps)
            self.assertEqual(sc["correct"], 8, sc["rows"])

            # Leave-one-doc-out: drop 09_making_the_soup.md -> ONLY ctor_inputs drops; other 2 prose rules stay RESOLVED!
            subset = [d for d in docs if d.filename != "09_making_the_soup.md"]
            _, res_sub = compile_documents_to_skillbank(subset, tmp / "b202_drop1")
            v_sub = run_independent_verifier_subprocess(pathlib.Path(res_sub.published_dir), queries[:3])
            p_sub = {p["query_id"]: p["result"] for p in v_sub["predictions"]}
            self.assertEqual(p_sub["ctor_inputs"]["status"], "UNKNOWN")
            self.assertEqual(p_sub["string_filter_exact"]["status"], "RESOLVED")
            self.assertEqual(p_sub["tag_mutability"]["status"], "RESOLVED")

            # Cross-file collision check: same symbol, same line number L2, same literal across 2 files stay separate!
            c1 = SourceDocInput("doc-alpha", "alpha.md", "# Spec\nAlways output \"SYNC_OK\" on exit.\n")
            c2 = SourceDocInput("doc-beta", "beta.md", "# Spec\nAlways output \"SYNC_OK\" on exit.\n")
            _, res_col = compile_documents_to_skillbank([c1, c2], tmp / "collision_test")
            p_col = load_published_bank(pathlib.Path(res_col.published_dir))
            locs = sorted(a.fields["source_loc"] for a in p_col.anchors)
            self.assertEqual(locs, ["doc-alpha:L2", "doc-beta:L2"])

    def test_03_b205_five_timestamps_multi_event_and_malformed_queries(self) -> None:
        """b205: 5 distinct Beta-17 timestamps + Beta-18 multi-event + AMBIGUOUS_EVENT vs CONFLICT + malformed IDs."""
        (doc,) = _load_real_case_docs("b205")
        raw = doc.text
        start = raw.index("Artifact 3 - Decision Approver Sign-Off", raw.index("## Question 3"))
        end = raw.index("Artifact 4 - Risk and Compliance Report", start)
        a = raw[start:end]
        b = a.replace("Artifact 3 -", "Artifact 8 -").replace("Beta-17", "Beta-18").replace("13:29:", "14:29:")
        assemble = lambda blk: raw[:start] + blk + raw[end:]

        variants = [
            ("original", raw, "2025-07-14T13:29:40Z", None),
            ("coherent_edit", raw.replace("13:29:40Z", "13:29:41Z").replace("sign-11-132940", "sign-11-132941"), "2025-07-14T13:29:41Z", None),
            ("second_event", assemble(a + b), "2025-07-14T13:29:40Z", "2025-07-14T14:29:40Z"),
            ("second_first", assemble(b + a), "2025-07-14T13:29:40Z", "2025-07-14T14:29:40Z"),
            ("change_other", assemble(a + b.replace("14:29:40Z", "14:29:42Z")), "2025-07-14T13:29:40Z", "2025-07-14T14:29:42Z"),
            ("remove_override", assemble(a.replace(" but was superseded by the final at 13:29:40Z", "")), None, None),
        ]

        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)

            # 1. Verify all 5 Beta-17 timestamps on `original` via independent disk read-back!
            _, res_orig = compile_documents_to_skillbank([doc], tmp / "b205_orig")
            q_five = [
                {"query_id": "ts_signoff", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 17"},
                {"query_id": "ts_msg_turn10", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "message_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_scope": "turn-10"},
                {"query_id": "ts_trigger", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "deployment_trigger_timestamp", "unit": "timestamp", "scope_id": "Q3"},
                {"query_id": "ts_start", "query_type": "fact_resolution", "claim_kind": "TIMESTAMP_FACT", "target_object": "deployment_start_timestamp", "unit": "timestamp", "scope_id": "Q3"},
            ]
            e_five = [
                {"query_id": "ts_signoff", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:40Z", "expected_timezone": "UTC"},
                {"query_id": "ts_msg_turn10", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:31:00Z", "expected_timezone": "UTC"},
                {"query_id": "ts_trigger", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:29:50Z", "expected_timezone": "UTC"},
                {"query_id": "ts_start", "expected_status": "RESOLVED", "expected_value": "2025-07-14T13:30:05Z", "expected_timezone": "UTC"},
            ]
            sc_five = score_predictions(run_independent_verifier_subprocess(pathlib.Path(res_orig.published_dir), q_five), e_five)
            self.assertEqual(sc_five["correct"], 4, sc_five["rows"])
            # Also verify draft 13:29:10Z exists in published SKILL.md as superseded loser!
            parsed_orig = load_published_bank(pathlib.Path(res_orig.published_dir))
            self.assertTrue(any(f.fields.get("value") == "2025-07-14T13:29:10Z" and f.fields.get("status") == "DRAFT" for f in parsed_orig.facts))

            # 2. All 6 variants x 4 events = 24 cases via independent subprocess read-back!
            for label, txt, v17, v18 in variants:
                vdoc = SourceDocInput(doc.doc_id, doc.filename, txt)
                _, vres = compile_documents_to_skillbank([vdoc], tmp / f"b205_{label}")
                qs, exps = [], []
                for ev in (17, 18, 19, None):
                    qid = f"{label}_ev_{ev or 'unspec'}"
                    q = {"query_id": qid, "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3"}
                    if ev is not None:
                        q["event_identity"] = f"subject=operational decision for beta {ev}"
                    qs.append(q)
                    if ev == 17 or (ev is None and v18 is None):
                        exps.append({"query_id": qid, "expected_status": "RESOLVED", "expected_value": v17} if v17 else {"query_id": qid, "expected_status": "CONFLICT"})
                    elif ev == 18 and v18 is not None:
                        exps.append({"query_id": qid, "expected_status": "RESOLVED", "expected_value": v18})
                    elif ev is None:
                        exps.append({"query_id": qid, "expected_status": "AMBIGUOUS_EVENT"})
                    else:
                        exps.append({"query_id": qid, "expected_status": "UNKNOWN"})

                sc_v = score_predictions(run_independent_verifier_subprocess(pathlib.Path(vres.published_dir), qs), exps)
                self.assertEqual(sc_v["correct"], 4, f"Variant {label} failed: {sc_v['rows']}")

            # 3. Malformed / empty / partial / duplicate-key event queries MUST NOT silently wildcard-match!
            _, res_two = compile_documents_to_skillbank([SourceDocInput(doc.doc_id, doc.filename, assemble(a + b))], tmp / "b205_malformed")
            bad_qs = [
                {"query_id": "empty", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": ""},
                {"query_id": "spaces", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "   "},
                {"query_id": "no_eq", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "beta 17"},
                {"query_id": "dup_key", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta 17;subject=operational decision for beta 18"},
                {"query_id": "wildcard", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta *"},
                {"query_id": "partial_prefix", "query_type": "claim_resolution", "claim_kind": "DATA_FIELD", "target_object": "sign_off_timestamp", "unit": "timestamp", "scope_id": "Q3", "event_identity": "subject=operational decision for beta"},
            ]
            v_bad = run_independent_verifier_subprocess(pathlib.Path(res_two.published_dir), bad_qs)
            for p in v_bad["predictions"]:
                st = p["result"]["status"]
                if p["query_id"] == "partial_prefix":
                    self.assertEqual(st, "UNKNOWN", p)
                else:
                    self.assertEqual(st, "INVALID_EVENT_QUERY", p)


if __name__ == "__main__":
    unittest.main()
