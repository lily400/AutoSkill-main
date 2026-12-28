"""R3.4 Independent Subprocess Runner, Separate Scorer, 5-Way Comparison & Fair Excerpt Baseline.

Design boundaries:
  1. `run_independent_verifier_subprocess(bank_dir, queries)` spawns a fresh isolated Python
     process (`-I -B -m prototype_m1m2m3_r3_4.verifier_cli`) receiving ONLY published SKILL.md
     directory and preset queries JSON — NEVER IR, source text, external index, or answers.
  2. `score_predictions(predictions, expectations)` runs separately after subprocess exit.
  3. `compare_5way_graph_vs_local(direct_scores, graph_scores)` computes exact 5-way counts:
     `fixed`, `broke`, `both_ok`, `both_wrong`, `missing_label` (NEVER treats output diff as win!).
  4. `build_plain_source_excerpt` + `evaluate_plain_excerpt_common_criterion` implement a fair
     same-tokenizer/same-budget plain-source-excerpt baseline graded with a common semantic
     evidence criterion rather than a syntax-only r3.4 parser.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .compiler import count_tokens_o200k
from .extractor import GenericRuleExtractor
from .schema import SourceDocInput


def run_independent_verifier_subprocess(
    bank_dir: pathlib.Path,
    queries: Sequence[Dict[str, Any]],
    *,
    python_exe: Optional[str] = None,
    lab_root: Optional[pathlib.Path] = None,
) -> Dict[str, Any]:
    """Execute `verifier_cli.py` in a strictly isolated OS subprocess reading ONLY disk SKILL.md."""
    exe = python_exe or sys.executable
    root = (lab_root or pathlib.Path(__file__).resolve().parents[1]).resolve()
    bdir = pathlib.Path(bank_dir).resolve()

    with tempfile.TemporaryDirectory(prefix="r34_subproc_q_") as td:
        q_path = pathlib.Path(td) / "queries.json"
        # Strip any accidental ground-truth keys before writing queries for the isolated verifier!
        sanitized = []
        for q in queries:
            clean_q = {
                k: v for k, v in q.items()
                if not k.startswith("expected") and k not in ("label", "ground_truth", "answer", "category")
            }
            sanitized.append(clean_q)
        q_path.write_text(json.dumps(sanitized, ensure_ascii=False, indent=2), encoding="utf-8")

        env = os.environ.copy()
        env["PYTHONPATH"] = str(root)
        # Note: use `-B` (no .pyc) and explicit isolated CLI script path so PYTHONPATH works cleanly across conda envs
        cli_script = root / "prototype_m1m2m3_r3_4" / "verifier_cli.py"
        proc = subprocess.run(
            [exe, "-I", "-B", str(cli_script), "--bank-dir", str(bdir), "--queries-json", str(q_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
            env=env,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"verifier_cli failed (rc={proc.returncode}): {proc.stderr.strip()}")
        return json.loads(proc.stdout)


def match_expectation(prediction: Dict[str, Any], expectation: Dict[str, Any]) -> Tuple[bool, str]:
    """Compare one independent verifier prediction against expected status + value/decision/modality."""
    exp_status = expectation.get("expected_status")
    if not exp_status:
        return False, "MISSING_LABEL"
    act_status = prediction.get("status")
    if act_status != exp_status:
        return False, f"STATUS_MISMATCH:expected={exp_status},actual={act_status}({prediction.get('reason','')})"

    if "expected_value" in expectation and expectation["expected_value"] is not None:
        exp_val = str(expectation["expected_value"])
        act_val = str(prediction.get("value", ""))
        if act_val != exp_val:
            return False, f"VALUE_MISMATCH:expected={exp_val},actual={act_val}"

    if "expected_value_a" in expectation and expectation["expected_value_a"] is not None:
        if str(prediction.get("value_a", "")) != str(expectation["expected_value_a"]) or str(prediction.get("value_b", "")) != str(expectation.get("expected_value_b", "")):
            return False, f"JOINT_VALUE_MISMATCH:expected=({expectation.get('expected_value_a')},{expectation.get('expected_value_b')}),actual=({prediction.get('value_a')},{prediction.get('value_b')})"

    if "expected_decision" in expectation and expectation["expected_decision"] is not None:
        if str(prediction.get("decision", "")) != str(expectation["expected_decision"]):
            return False, f"DECISION_MISMATCH:expected={expectation['expected_decision']},actual={prediction.get('decision')}"

    if "expected_modality" in expectation and expectation["expected_modality"] is not None:
        if str(prediction.get("modality", "")) != str(expectation["expected_modality"]):
            return False, f"MODALITY_MISMATCH:expected={expectation['expected_modality']},actual={prediction.get('modality')}"

    if "expected_timezone" in expectation and expectation["expected_timezone"] is not None:
        if str(prediction.get("timezone", "")) != str(expectation["expected_timezone"]):
            return False, f"TIMEZONE_MISMATCH:expected={expectation['expected_timezone']},actual={prediction.get('timezone')}"

    return True, "OK"


def score_predictions(
    verifier_output: Dict[str, Any],
    expectations: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    by_qid = {p["query_id"]: p["result"] for p in verifier_output.get("predictions", [])}
    rows = []
    n_labeled = 0
    n_correct = 0
    n_unauthorized_accept = 0
    n_false_reject = 0
    n_undecided = 0

    for exp in expectations:
        qid = exp["query_id"]
        pred = by_qid.get(qid, {"status": "MISSING_PREDICTION"})
        if not exp.get("expected_status"):
            rows.append({"query_id": qid, "labeled": False, "correct": None, "reason": "MISSING_LABEL", "prediction": pred})
            continue
        n_labeled += 1
        ok, why = match_expectation(pred, exp)
        if ok:
            n_correct += 1

        exp_st = exp["expected_status"]
        act_st = pred.get("status")
        if act_st in ("UNKNOWN", "AMBIGUOUS_EVENT", "UNDECIDED"):
            n_undecided += 1
        # Unauthorized acceptance: expected FORBIDDEN/UNKNOWN/CONFLICT/AMBIGUOUS_EVENT/INVALID_EVENT_QUERY, got permitted/resolved!
        if exp_st in ("UNKNOWN", "CONFLICT", "AMBIGUOUS_EVENT", "INVALID_EVENT_QUERY") and act_st == "RESOLVED":
            n_unauthorized_accept += 1
        elif exp.get("expected_decision") == "FORBIDDEN" and pred.get("decision") in ("REQUIRED", "PERMITTED"):
            n_unauthorized_accept += 1
        elif exp.get("expected_modality") == "FORBIDDEN" and pred.get("modality") in ("REQUIRED", "PERMITTED"):
            n_unauthorized_accept += 1
        # False rejection: expected RESOLVED, got UNKNOWN/CONFLICT/AMBIGUOUS_EVENT/FORBIDDEN
        if exp_st == "RESOLVED" and act_st in ("UNKNOWN", "CONFLICT", "AMBIGUOUS_EVENT", "INVALID_EVENT_QUERY"):
            n_false_reject += 1

        rows.append({"query_id": qid, "labeled": True, "correct": ok, "reason": why, "prediction": pred, "expectation": exp})

    return {
        "labeled_total": n_labeled,
        "correct": n_correct,
        "accuracy": (n_correct / n_labeled) if n_labeled else 0.0,
        "unauthorized_accept": n_unauthorized_accept,
        "false_reject": n_false_reject,
        "undecided": n_undecided,
        "rows": rows,
    }


def compare_5way_graph_vs_local(
    local_score: Dict[str, Any],
    graph_score: Dict[str, Any],
) -> Dict[str, Any]:
    """Strict 5-way comparison: fixed / broke / both_ok / both_wrong / missing_label."""
    loc_by_id = {r["query_id"]: r for r in local_score["rows"]}
    grp_by_id = {r["query_id"]: r for r in graph_score["rows"]}
    counts = {"fixed": 0, "broke": 0, "both_ok": 0, "both_wrong": 0, "missing_label": 0}
    details: Dict[str, List[str]] = {k: [] for k in counts}

    for qid in sorted(set(loc_by_id) | set(grp_by_id)):
        lr = loc_by_id.get(qid, {"labeled": False})
        gr = grp_by_id.get(qid, {"labeled": False})
        if not lr.get("labeled") or not gr.get("labeled"):
            counts["missing_label"] += 1
            details["missing_label"].append(qid)
        elif (not lr["correct"]) and gr["correct"]:
            counts["fixed"] += 1
            details["fixed"].append(qid)
        elif lr["correct"] and (not gr["correct"]):
            counts["broke"] += 1
            details["broke"].append(qid)
        elif lr["correct"] and gr["correct"]:
            counts["both_ok"] += 1
            details["both_ok"].append(qid)
        else:
            counts["both_wrong"] += 1
            details["both_wrong"].append(qid)

    return {"counts": counts, "details": details, "net_gain": counts["fixed"] - counts["broke"]}


# --- Fair Plain-Source-Excerpt Baseline (same tokenizer, same budget, common semantic criterion!) ---
RE_HIGH_SIGNAL_LINE = re.compile(
    r"\b(?:supersede|override|replace|precedence|must|shall|never|prohibit|forbid|only|sole|"
    r"exclusive|unless|if\s+|sign-off|timestamp|cap|limit|threshold|maximum|minimum|draft|"
    r"version|v\d+|constructor|exact\s+string|rename|attributes?|both\s+\w+\s+and)\b|#|Artifact\s+\w+|\"",
    re.I,
)


def build_plain_source_excerpt(
    docs: Sequence[SourceDocInput],
    *,
    token_budget: Optional[int] = None,
) -> Tuple[str, int, str]:
    """Extract high-signal verbatim source lines under the exact same o200k_base token budget."""
    ordered = sorted(docs, key=lambda d: (d.doc_id, d.sha256, d.filename))
    selected_blocks: List[str] = []
    used = 0
    backend = "tiktoken:o200k_base"

    for d in ordered:
        hdr = f"=== Source: {d.doc_id} ({d.filename}) ==="
        lines = d.text.replace("\r\n", "\n").splitlines()
        picked: List[str] = [hdr]
        for ln, text in enumerate(lines, 1):
            s = text.strip()
            if not s:
                continue
            if RE_HIGH_SIGNAL_LINE.search(s):
                picked.append(f"[L{ln}] {text}")
        for pl in picked:
            c, backend = count_tokens_o200k(pl + "\n")
            if token_budget is not None and used + c > token_budget:
                break
            selected_blocks.append(pl)
            used += c

    excerpt = "\n".join(selected_blocks) + ("\n" if selected_blocks else "")
    tot, backend = count_tokens_o200k(excerpt)
    return excerpt, tot, backend


def evaluate_plain_excerpt_common_criterion(
    excerpt_text: str,
    expectations: Sequence[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate a plain-text excerpt using a FAIR common semantic criterion (NOT r3.4 syntax!).

    Checks whether the plain excerpt preserves the required semantic evidence cleanly by
    running the same generic semantic parser over the excerpt text and checking if the
    answer/decision is deterministically recoverable from the plain excerpt alone.
    """
    from .compiler import CompileOptions, compile_documents_to_skillbank

    # Strip `[L<n>] ` prefixes and source headers so the common semantic evaluator sees clean plain prose
    docs: List[SourceDocInput] = []
    cur_id = "plain_excerpt"
    cur_name = "plain_excerpt.md"
    buf: List[str] = []
    for line in excerpt_text.splitlines():
        m_hdr = re.match(r"^=== Source: ([^ ]+) \((.+)\) ===$", line)
        if m_hdr:
            if buf:
                docs.append(SourceDocInput(doc_id=cur_id, filename=cur_name, text="\n".join(buf) + "\n"))
                buf = []
            cur_id, cur_name = m_hdr.group(1), m_hdr.group(2)
            continue
        cleaned = re.sub(r"^\[L\d+\]\s*", "", line)
        buf.append(cleaned)
    if buf:
        docs.append(SourceDocInput(doc_id=cur_id, filename=cur_name, text="\n".join(buf) + "\n"))
    if not docs:
        docs = [SourceDocInput(doc_id="empty", filename="empty.md", text="")]

    with tempfile.TemporaryDirectory(prefix="r34_plain_eval_") as td:
        _, cres = compile_documents_to_skillbank(
            docs,
            pathlib.Path(td) / "bank",
            options=CompileOptions(enable_multihop=True, enable_joint_constraints=True, block_on_conflict=False),
            extractor=GenericRuleExtractor(),
            bundle_id="plain-excerpt-common-eval",
        )
        v_out = run_independent_verifier_subprocess(pathlib.Path(cres.published_dir), expectations)
        return score_predictions(v_out, expectations)
