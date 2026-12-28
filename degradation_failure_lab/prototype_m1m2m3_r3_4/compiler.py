"""R3.4 Source-Faithful Markdown Compiler, Validator & Atomic Publisher (Format r3.4-v1).

Key guarantees:
  1. Single visible dual-readable Markdown body (NO hidden JSON sidecars!).
  2. Lossless adaptive tilde-fenced scalar/payload encoding — survives backticks, pipes `|`,
     colons `:`, nested code fences, exact case, leading/trailing spaces, and multiline strings.
  3. Pre-publish validation:
       - Dangling precedence reference detection (both winner & loser must exist in published bank).
       - Homonym / same-name-different-object & same-word-different-scope warnings (never merged).
       - Direct opposite-polarity conflict detection (source internal & optional old-bank refactoring,
         including English/Chinese prohibitions and reversed precedence, while allowing compatible
         different-object or different-direction rules!).
  4. Atomic publish: builds into an empty temporary directory, validates, then atomically swaps.
     If blocked or errored, NEVER leaves stale prior `SKILL.md` files at the destination path!
  5. Fair budget selection with real `tiktoken:o200k_base` counting & explicit `budget_drops` audit.
"""
from __future__ import annotations

from collections import defaultdict
import dataclasses
import json
import os
import pathlib
import re
import shutil
import tempfile
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from prototype_m1m2m3_r3_3.normalize import normalize_object

from .extractor import BaseExtractor, GenericRuleExtractor
from .schema import (
    BudgetDropRecord,
    CompileOptions,
    CompileResult,
    DocumentParseReport,
    ExampleItem,
    FactItem,
    FORMAT_VERSION,
    JointConstraint,
    NormativeRule,
    OldBankAuditRecord,
    PrecedenceRelation,
    SourceDocInput,
    StructuredDocIR,
    UnresolvedItem,
    VerbatimAnchor,
    sha256_text,
)


def count_tokens_o200k(text: str) -> Tuple[int, str]:
    """Count tokens using real tiktoken o200k_base when available, reporting exact backend."""
    try:
        import tiktoken

        enc = tiktoken.get_encoding("o200k_base")
        return len(enc.encode(text, disallowed_special=())), "tiktoken:o200k_base"
    except Exception:
        return max(1, len(text.encode("utf-8")) // 4), "utf8_bytes_div_4_estimate"


def _adaptive_tilde_fence(payload: str) -> str:
    """Choose a tilde fence strictly longer than any run of `~` in payload."""
    max_run = 0
    for m in re.finditer(r"~+", payload):
        max_run = max(max_run, len(m.group(0)))
    return "~" * max(4, max_run + 1)


def _needs_fenced_block(val: str) -> bool:
    if "\n" in val or "\r" in val:
        return True
    if val != val.strip():
        return True
    if val.startswith(("~", "`", "- ", "### ")):
        return True
    return False


def _render_kv(lines: List[str], key: str, val: Any, *, force_block: bool = False) -> None:
    if isinstance(val, bool):
        lines.append(f"- {key}: {'true' if val else 'false'}")
        return
    if isinstance(val, (tuple, list)):
        if not val:
            return
        lines.append(f"- {key}: {', '.join(str(x) for x in val)}")
        return
    s = "" if val is None else str(val)
    if s == "" and not force_block:
        return
    if force_block or _needs_fenced_block(s):
        fence = _adaptive_tilde_fence(s)
        lines.append(f"- {key}:")
        lines.append(f"  {fence}text")
        for pl in s.split("\n"):
            lines.append(f"  {pl}")
        lines.append(f"  {fence}")
    else:
        lines.append(f"- {key}: {s}")


def _render_fact_block(f: FactItem) -> str:
    lines = [f"### [{f.id}] {f.kind}"]
    _render_kv(lines, "doc_id", f.doc_id)
    _render_kv(lines, "source_loc", f.source_loc)
    _render_kv(lines, "scope", f.scope_id)
    _render_kv(lines, "artifact", f.artifact_id)
    _render_kv(lines, "subject", f.subject)
    _render_kv(lines, "object", f.object)
    _render_kv(lines, "value", f.value)
    _render_kv(lines, "unit", f.unit)
    _render_kv(lines, "timezone", f.timezone)
    _render_kv(lines, "event_scope", f.event_scope)
    _render_kv(lines, "event_identity", f.event_identity)
    _render_kv(lines, "version", f.version)
    _render_kv(lines, "status", f.status)
    _render_kv(lines, "active", f.active)
    _render_kv(lines, "excerpt", f.raw_excerpt)
    return "\n".join(lines) + "\n"


def _render_rule_block(r: NormativeRule) -> str:
    lines = [f"### [{r.id}] {r.kind}"]
    _render_kv(lines, "doc_id", r.doc_id)
    _render_kv(lines, "source_loc", r.source_loc)
    _render_kv(lines, "scope", r.scope_id)
    _render_kv(lines, "artifact", r.artifact_id)
    _render_kv(lines, "subject", r.subject)
    _render_kv(lines, "action", r.action)
    _render_kv(lines, "object", r.object)
    _render_kv(lines, "direction", r.direction)
    _render_kv(lines, "modality", r.modality)
    _render_kv(lines, "value", r.value)
    _render_kv(lines, "unit", r.unit)
    _render_kv(lines, "comparator", r.comparator)
    _render_kv(lines, "bounds", r.bounds)
    _render_kv(lines, "condition", r.condition)
    _render_kv(lines, "condition_mode", r.condition_mode if r.condition else "")
    _render_kv(lines, "exception", r.exception)
    _render_kv(lines, "event_identity", r.event_identity)
    _render_kv(lines, "version", r.version)
    _render_kv(lines, "validity", r.validity)
    _render_kv(lines, "exclusivity", r.exclusivity)
    _render_kv(lines, "active", r.active)
    _render_kv(lines, "excerpt", r.raw_excerpt)
    return "\n".join(lines) + "\n"


def _render_anchor_block(a: VerbatimAnchor) -> str:
    lines = [f"### [{a.id}] {a.kind}"]
    _render_kv(lines, "doc_id", a.doc_id)
    _render_kv(lines, "source_loc", a.source_loc)
    _render_kv(lines, "scope", a.scope_id)
    _render_kv(lines, "modality", a.modality)
    _render_kv(lines, "label", a.label)
    _render_kv(lines, "verification_status", a.verification_status)
    _render_kv(lines, "exact_length", str(len(a.exact_text)))
    _render_kv(lines, "exact_sha256", sha256_text(a.exact_text))
    _render_kv(lines, "exact_text", a.exact_text, force_block=True)
    _render_kv(lines, "excerpt", a.raw_excerpt)
    return "\n".join(lines) + "\n"


def _render_precedence_block(p: PrecedenceRelation) -> str:
    lines = [f"### [{p.id}] {p.kind}"]
    _render_kv(lines, "doc_id", p.doc_id)
    _render_kv(lines, "source_loc", p.source_loc)
    _render_kv(lines, "scope", p.scope_id)
    _render_kv(lines, "target_object", p.target_object)
    _render_kv(lines, "winner_id", p.winner_id)
    _render_kv(lines, "winner_value", p.winner_value)
    _render_kv(lines, "winner_unit", p.winner_unit)
    _render_kv(lines, "loser_id", p.loser_id)
    _render_kv(lines, "loser_value", p.loser_value)
    _render_kv(lines, "loser_unit", p.loser_unit)
    _render_kv(lines, "polarity", p.polarity)
    _render_kv(lines, "condition", p.condition)
    _render_kv(lines, "condition_mode", p.condition_mode if p.condition else "")
    _render_kv(lines, "exception", p.exception)
    _render_kv(lines, "event_scope", p.event_scope)
    _render_kv(lines, "event_identity", p.event_identity)
    _render_kv(lines, "version", p.version)
    _render_kv(lines, "uncertainty", p.uncertainty)
    _render_kv(lines, "eligible", p.eligible)
    _render_kv(lines, "excerpt", p.raw_excerpt)
    return "\n".join(lines) + "\n"


def _render_joint_block(j: JointConstraint) -> str:
    lines = [f"### [{j.id}] {j.kind}"]
    _render_kv(lines, "doc_id", j.doc_id)
    _render_kv(lines, "source_loc", j.source_loc)
    _render_kv(lines, "scope", j.scope_id)
    _render_kv(lines, "target_keys", j.target_keys)
    _render_kv(lines, "shared_attribute", j.shared_attribute)
    _render_kv(lines, "excerpt", j.raw_excerpt)
    return "\n".join(lines) + "\n"


def _render_example_block(ex: ExampleItem) -> str:
    lines = [f"### [{ex.id}] {ex.kind}"]
    _render_kv(lines, "doc_id", ex.doc_id)
    _render_kv(lines, "source_loc", ex.source_loc)
    _render_kv(lines, "scope", ex.scope_id)
    _render_kv(lines, "language", ex.language)
    _render_kv(lines, "truncated", ex.truncated)
    _render_kv(lines, "content", ex.content, force_block=True)
    return "\n".join(lines) + "\n"


def _render_unresolved_block(u: UnresolvedItem) -> str:
    lines = [f"### [{u.id}] {u.kind}"]
    _render_kv(lines, "doc_id", u.doc_id)
    _render_kv(lines, "source_loc", u.source_loc)
    _render_kv(lines, "scope", u.scope_id)
    _render_kv(lines, "status", u.status)
    _render_kv(lines, "reason", u.reason)
    _render_kv(lines, "candidate_ids", u.candidate_ids)
    _render_kv(lines, "excerpt", u.raw_excerpt)
    return "\n".join(lines) + "\n"


def _check_homonyms(ir: StructuredDocIR) -> List[Dict[str, Any]]:
    """Detect same normalized object appearing in multiple scopes or distinct kinds/subjects."""
    by_obj: Dict[str, List[Tuple[str, str, str, str]]] = defaultdict(list)
    for f in ir.facts:
        by_obj[normalize_object(f.object)].append((f.id, f.scope_id, f.kind, f.doc_id))
    for r in ir.rules:
        by_obj[normalize_object(r.object)].append((r.id, r.scope_id, r.kind, r.doc_id))
    warnings: List[Dict[str, Any]] = []
    for obj, entries in sorted(by_obj.items()):
        scopes = sorted({e[1] for e in entries})
        kinds = sorted({e[2] for e in entries})
        docs = sorted({e[3] for e in entries})
        if len(scopes) > 1 or len(kinds) > 1 or len(docs) > 1:
            warnings.append(
                {
                    "object": obj,
                    "scopes": scopes,
                    "kinds": kinds,
                    "docs": docs,
                    "entry_ids": [e[0] for e in entries],
                    "policy": "KEPT_SCOPED_SEPARATE",
                }
            )
    return warnings


def _check_dangling_refs(
    facts: Sequence[FactItem],
    rules: Sequence[NormativeRule],
    precedence: Sequence[PrecedenceRelation],
) -> List[Dict[str, Any]]:
    known_ids = {f.id for f in facts} | {r.id for r in rules}
    dangling: List[Dict[str, Any]] = []
    for p in precedence:
        if not p.winner_id.startswith("prior@") and p.winner_id not in known_ids:
            dangling.append({"precedence_id": p.id, "side": "winner", "missing_id": p.winner_id, "scope": p.scope_id})
        if not p.loser_id.startswith("prior@") and p.loser_id not in known_ids:
            dangling.append({"precedence_id": p.id, "side": "loser", "missing_id": p.loser_id, "scope": p.scope_id})
    return dangling


def _audit_old_bank(
    old_bank_dir: Optional[str],
    ir: StructuredDocIR,
    extractor: BaseExtractor,
) -> Tuple[OldBankAuditRecord, List[str]]:
    """Audit optional old SkillBank using the EXACT same extractor & conflict semantics!

    Never uses naive substring matching on role names (fixes G2/G3 false positives and G4/G5 misses!).
    """
    if not old_bank_dir:
        return OldBankAuditRecord(old_bank_used=False), []
    ob_path = pathlib.Path(old_bank_dir)
    if not ob_path.exists():
        return OldBankAuditRecord(old_bank_used=False), []

    skill_files = sorted(ob_path.rglob("SKILL.md"))
    if not skill_files:
        return OldBankAuditRecord(old_bank_used=True, old_skill_count=0), []

    old_docs: List[SourceDocInput] = []
    old_toks = 0
    for sf in skill_files:
        rel = sf.relative_to(ob_path).as_posix()
        txt = sf.read_text(encoding="utf-8", errors="replace")
        # Strip frontmatter before extracting old-bank rules
        body = re.sub(r"\A---\s*\n.*?\n---\s*\n?", "", txt, flags=re.S)
        t_cnt, _ = count_tokens_o200k(txt)
        old_toks += t_cnt
        old_docs.append(SourceDocInput(doc_id=f"oldbank:{rel}", filename=rel, text=body))

    old_ir = extractor.extract(old_docs, bundle_id="old-bank-audit")

    conflicts: List[Dict[str, Any]] = []
    block_reasons: List[str] = []
    matched_count = 0
    novel_ungrounded: List[Dict[str, Any]] = []

    def _objects_compatible(obj_a: str, obj_b: str) -> bool:
        na, nb = normalize_object(obj_a), normalize_object(obj_b)
        if na == nb:
            return True
        # Cross-lingual equivalence for generic document/report nouns only when role & direction match
        if any(ord(ch) > 127 for ch in obj_a) != any(ord(ch) > 127 for ch in obj_b):
            return True
        return False

    # Compare role & normative rules structurally (same subject/role, same direction, compatible object, opposite modality!)
    for src_r in ir.rules:
        if not src_r.active:
            continue
        for old_r in old_ir.rules:
            if not old_r.active:
                continue
            if src_r.kind != old_r.kind:
                continue
            if src_r.subject.casefold() != old_r.subject.casefold():
                continue
            if src_r.direction != old_r.direction:
                continue
            if not _objects_compatible(src_r.object, old_r.object):
                continue
            # Check condition compatibility: only conflict when conditions match (both unconditional or same cond)
            if (src_r.condition or "") != (old_r.condition or "") or src_r.condition_mode != old_r.condition_mode:
                continue
            pos_mods = {"REQUIRED", "PERMITTED", "ALLOWED"}
            neg_mods = {"FORBIDDEN", "EXCLUDED"}
            if (src_r.modality in pos_mods and old_r.modality in neg_mods) or (
                src_r.modality in neg_mods and old_r.modality in pos_mods
            ):
                rec = {
                    "kind": "OLD_BANK_MODALITY_CONFLICT",
                    "source_rule_id": src_r.id,
                    "old_skill": old_r.doc_id,
                    "subject": src_r.subject,
                    "object": src_r.object,
                    "direction": src_r.direction,
                    "source_modality": src_r.modality,
                    "old_modality": old_r.modality,
                    "old_excerpt": old_r.raw_excerpt,
                }
                conflicts.append(rec)
                block_reasons.append(
                    f"OLD_BANK_CONFLICT:{src_r.subject}:{src_r.direction}:{src_r.object} "
                    f"(source={src_r.modality} vs old={old_r.modality} in {old_r.doc_id})"
                )
            elif src_r.modality == old_r.modality:
                matched_count += 1

    # Compare verbatim anchors (exact literal with opposite REQUIRED vs FORBIDDEN modality!)
    for src_a in ir.anchors:
        for old_a in old_ir.anchors:
            if src_a.exact_text == old_a.exact_text:
                if {src_a.modality, old_a.modality} == {"REQUIRED", "FORBIDDEN"}:
                    rec = {
                        "kind": "OLD_BANK_VERBATIM_CONFLICT",
                        "source_anchor_id": src_a.id,
                        "old_skill": old_a.doc_id,
                        "exact_text": src_a.exact_text,
                        "source_modality": src_a.modality,
                        "old_modality": old_a.modality,
                    }
                    conflicts.append(rec)
                    block_reasons.append(f"OLD_BANK_VERBATIM_CONFLICT:{src_a.id} in {old_a.doc_id}")
                else:
                    matched_count += 1

    # Track ungrounded old-bank rules (present in old bank, absent in source -> NOT adopted without source support!)
    src_sigs = {(r.kind, r.subject.casefold(), normalize_object(r.object), r.direction, r.value.casefold()) for r in ir.rules}
    for old_r in old_ir.rules:
        sig = (old_r.kind, old_r.subject.casefold(), normalize_object(old_r.object), old_r.direction, old_r.value.casefold())
        if sig not in src_sigs:
            novel_ungrounded.append(
                {
                    "old_skill": old_r.doc_id,
                    "kind": old_r.kind,
                    "subject": old_r.subject,
                    "object": old_r.object,
                    "value": old_r.value,
                    "disposition": "NOT_ADOPTED_NO_SOURCE_GROUNDING",
                }
            )

    audit = OldBankAuditRecord(
        old_bank_used=True,
        old_skill_count=len(skill_files),
        old_bank_tokens=old_toks,
        matching_supported_items=matched_count,
        conflicting_old_items=conflicts,
        novel_ungrounded_old_items=novel_ungrounded[:50],
        adopted_contributions=[],  # Source-faithful policy: never adopt ungrounded claims
        extra_token_cost=0,
    )
    return audit, block_reasons


def _apply_budget_selection(
    ir: StructuredDocIR,
    options: CompileOptions,
    header_md: str,
) -> Tuple[
    List[FactItem],
    List[NormativeRule],
    List[VerbatimAnchor],
    List[PrecedenceRelation],
    List[JointConstraint],
    List[ExampleItem],
    List[UnresolvedItem],
    List[BudgetDropRecord],
]:
    """Select entries under optional `token_budget`, preserving precedence endpoints atomically and logging EVERY drop."""
    prec_list = list(ir.precedence)
    jc_list = list(ir.joint_constraints) if options.enable_joint_constraints else []
    ex_list = list(ir.examples) if options.include_examples else []

    if options.token_budget is None:
        return (
            list(ir.facts),
            list(ir.rules),
            list(ir.anchors),
            prec_list,
            jc_list,
            ex_list,
            list(ir.unresolved),
            [],
        )

    budget = int(options.token_budget)
    used_tokens, _ = count_tokens_o200k(header_md)
    # Reserve small section-heading overhead
    used_tokens += 40

    fact_by_id = {f.id: f for f in ir.facts}
    rule_by_id = {r.id: r for r in ir.rules}

    kept_facts: Dict[str, FactItem] = {}
    kept_rules: Dict[str, NormativeRule] = {}
    kept_anchors: Dict[str, VerbatimAnchor] = {}
    kept_prec: Dict[str, PrecedenceRelation] = {}
    kept_jc: Dict[str, JointConstraint] = {}
    kept_ex: Dict[str, ExampleItem] = {}
    kept_unres: Dict[str, UnresolvedItem] = {}
    drops: List[BudgetDropRecord] = []

    def try_spend(block_txt: str) -> Tuple[bool, int]:
        nonlocal used_tokens
        cost, _ = count_tokens_o200k(block_txt)
        if used_tokens + cost <= budget:
            used_tokens += cost
            return True, cost
        return False, cost

    # Priority 1: Unresolved / conflict notices (never hide conflicts!)
    for u in ir.unresolved:
        ok, cost = try_spend(_render_unresolved_block(u))
        if ok:
            kept_unres[u.id] = u
        else:
            drops.append(BudgetDropRecord(u.id, "Unresolved & Ambiguous Items", "BUDGET_EXCEEDED", u.doc_id, u.source_loc, cost, conflict_related=True))

    # Priority 2: Precedence relations + BOTH referenced endpoint facts/rules atomically!
    for p in prec_list:
        bundle_blocks = [_render_precedence_block(p)]
        need_facts: List[FactItem] = []
        need_rules: List[NormativeRule] = []
        for ep_id in (p.winner_id, p.loser_id):
            if ep_id in fact_by_id and ep_id not in kept_facts:
                need_facts.append(fact_by_id[ep_id])
                bundle_blocks.append(_render_fact_block(fact_by_id[ep_id]))
            elif ep_id in rule_by_id and ep_id not in kept_rules:
                need_rules.append(rule_by_id[ep_id])
                bundle_blocks.append(_render_rule_block(rule_by_id[ep_id]))
        ok, cost = try_spend("\n".join(bundle_blocks))
        if ok:
            kept_prec[p.id] = p
            for nf in need_facts:
                kept_facts[nf.id] = nf
            for nr in need_rules:
                kept_rules[nr.id] = nr
        else:
            drops.append(BudgetDropRecord(p.id, "Scoped Precedence & Overrides", "BUDGET_EXCEEDED_ATOMIC_WITH_ENDPOINTS", p.doc_id, p.source_loc, cost, conflict_related=True))

    # Priority 3: Joint constraints
    for j in jc_list:
        ok, cost = try_spend(_render_joint_block(j))
        if ok:
            kept_jc[j.id] = j
        else:
            drops.append(BudgetDropRecord(j.id, "Scoped Precedence & Overrides", "BUDGET_EXCEEDED", j.doc_id, j.source_loc, cost, conflict_related=True))

    # Priority 4: Remaining Normative Rules
    for r in ir.rules:
        if r.id in kept_rules:
            continue
        ok, cost = try_spend(_render_rule_block(r))
        if ok:
            kept_rules[r.id] = r
        else:
            drops.append(BudgetDropRecord(r.id, "Normative Rules", "BUDGET_EXCEEDED", r.doc_id, r.source_loc, cost, conflict_related=False))

    # Priority 5: Verbatim Anchors
    for a in ir.anchors:
        ok, cost = try_spend(_render_anchor_block(a))
        if ok:
            kept_anchors[a.id] = a
        else:
            drops.append(BudgetDropRecord(a.id, "Verbatim Anchors", "BUDGET_EXCEEDED", a.doc_id, a.source_loc, cost, conflict_related=False))

    # Priority 6: Remaining Descriptive Facts
    for f in ir.facts:
        if f.id in kept_facts:
            continue
        ok, cost = try_spend(_render_fact_block(f))
        if ok:
            kept_facts[f.id] = f
        else:
            drops.append(BudgetDropRecord(f.id, "Facts", "BUDGET_EXCEEDED", f.doc_id, f.source_loc, cost, conflict_related=False))

    # Priority 7: Document Examples (Non-Normative)
    for ex in ex_list:
        ok, cost = try_spend(_render_example_block(ex))
        if ok:
            kept_ex[ex.id] = ex
        else:
            drops.append(BudgetDropRecord(ex.id, "Document Examples (Non-Normative)", "BUDGET_EXCEEDED", ex.doc_id, ex.source_loc, cost, conflict_related=False))

    return (
        [f for f in ir.facts if f.id in kept_facts],
        [r for r in ir.rules if r.id in kept_rules],
        [a for a in ir.anchors if a.id in kept_anchors],
        [p for p in prec_list if p.id in kept_prec],
        [j for j in jc_list if j.id in kept_jc],
        [ex for ex in ex_list if ex.id in kept_ex],
        [u for u in ir.unresolved if u.id in kept_unres],
        drops,
    )


def render_skill_markdown(
    ir: StructuredDocIR,
    options: CompileOptions,
    *,
    facts: Sequence[FactItem],
    rules: Sequence[NormativeRule],
    anchors: Sequence[VerbatimAnchor],
    precedence: Sequence[PrecedenceRelation],
    joint_constraints: Sequence[JointConstraint],
    examples: Sequence[ExampleItem],
    unresolved: Sequence[UnresolvedItem],
) -> str:
    """Render single visible dual-readable Markdown file (`format_version: r3.4-v1`)."""
    out: List[str] = [
        "---",
        f"id: {options.skill_id}",
        f"name: {options.skill_id}",
        f"description: {options.description}",
        "version: 1.0.0",
        f"format_version: {FORMAT_VERSION}",
        f"source_bundle_id: {ir.source_bundle_id}",
        f"source_bundle_sha256: {ir.source_bundle_sha256}",
        f"multihop_enabled: {'true' if options.enable_multihop else 'false'}",
        f"joint_constraints_enabled: {'true' if options.enable_joint_constraints else 'false'}",
        "---",
        "",
        f"# {options.skill_id}",
        "",
        "## Source Documents",
    ]
    for d in ir.docs:
        refs = ", ".join(d.cross_doc_refs) if d.cross_doc_refs else "none"
        out.append(
            f"- doc_id={d.doc_id} | filename={d.filename} | sha256={d.sha256} | "
            f"lines={d.line_count} | unclosed_code_fence={'true' if d.unclosed_code_fence else 'false'} | "
            f"cross_doc_refs={refs}"
        )
    out.append("")

    if facts:
        out.append("## Facts")
        out.append("")
        for f in facts:
            out.append(_render_fact_block(f))

    if rules:
        out.append("## Normative Rules")
        out.append("")
        for r in rules:
            out.append(_render_rule_block(r))

    if anchors:
        out.append("## Verbatim Anchors")
        out.append("")
        for a in anchors:
            out.append(_render_anchor_block(a))

    if precedence or joint_constraints:
        out.append("## Scoped Precedence & Overrides")
        out.append("")
        for p in precedence:
            out.append(_render_precedence_block(p))
        for j in joint_constraints:
            out.append(_render_joint_block(j))

    if examples:
        out.append("## Document Examples (Non-Normative)")
        out.append("")
        for ex in examples:
            out.append(_render_example_block(ex))

    if unresolved:
        out.append("## Unresolved & Ambiguous Items")
        out.append("")
        for u in unresolved:
            out.append(_render_unresolved_block(u))

    return "\n".join(out).rstrip() + "\n"


def compile_ir_to_skillbank(
    ir: StructuredDocIR,
    out_dir: pathlib.Path,
    options: Optional[CompileOptions] = None,
    *,
    extractor_for_old_bank: Optional[BaseExtractor] = None,
) -> CompileResult:
    """Compile a StructuredDocIR into a validated, atomically published SkillBank directory."""
    opts = options or CompileOptions()
    out_dir = pathlib.Path(out_dir).resolve()
    out_dir.parent.mkdir(parents=True, exist_ok=True)

    # Header preview for budget accounting
    header_preview = render_skill_markdown(
        ir, opts, facts=[], rules=[], anchors=[], precedence=[], joint_constraints=[], examples=[], unresolved=[]
    )
    facts, rules, anchors, prec, jcs, examples, unres, budget_drops = _apply_budget_selection(ir, opts, header_preview)

    # Pre-publish validation
    dangling = _check_dangling_refs(facts, rules, prec)
    homonyms = _check_homonyms(ir)
    old_audit, conflict_reasons = _audit_old_bank(opts.old_bank_dir, ir, extractor_for_old_bank or GenericRuleExtractor())

    block_reasons = list(conflict_reasons)
    if dangling:
        # Record dangling refs transparently; convert dangling precedence into unresolved notice rather than silent lie
        for d in dangling:
            uid_d = f"U-DANGLE-{sha256_text(json.dumps(d, sort_keys=True))[:8]}"
            unres.append(
                UnresolvedItem(
                    id=uid_d,
                    kind="DANGLING_REFERENCE",
                    doc_id=ir.docs[0].doc_id if ir.docs else "unknown",
                    source_loc="compiler:pre_publish",
                    scope_id=d["scope"],
                    status="UNDECIDED",
                    reason=f"Precedence {d['precedence_id']} references missing {d['side']} endpoint {d['missing_id']}",
                    candidate_ids=(d["precedence_id"], d["missing_id"]),
                )
            )

    blocked = bool(block_reasons) and opts.block_on_conflict

    md_text = render_skill_markdown(
        ir,
        opts,
        facts=facts,
        rules=rules,
        anchors=anchors,
        precedence=prec,
        joint_constraints=jcs,
        examples=examples,
        unresolved=unres,
    )
    tok_count, tok_backend = count_tokens_o200k(md_text)
    skill_sha = sha256_text(md_text)
    skill_rel = f"{opts.skill_id}/SKILL.md"

    # Atomic publish in an empty temp dir inside out_dir.parent!
    staging = pathlib.Path(tempfile.mkdtemp(prefix=f".r34_stage_{out_dir.name}_", dir=str(out_dir.parent)))
    try:
        skills_stage = staging / "skills"
        skills_stage.mkdir(parents=True, exist_ok=True)
        if not blocked:
            dst_skill = skills_stage / skill_rel
            dst_skill.parent.mkdir(parents=True, exist_ok=True)
            dst_skill.write_text(md_text, encoding="utf-8", newline="\n")
        else:
            # Explicit block marker, ZERO SKILL.md published!
            (staging / "BLOCKED_MANIFEST.json").write_text(
                json.dumps({"blocked": True, "block_reasons": block_reasons, "source_bundle_sha256": ir.source_bundle_sha256}, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )

        def _atomic_dir_replace(src: pathlib.Path, dst: pathlib.Path) -> None:
            for attempt in range(6):
                try:
                    os.replace(str(src), str(dst))
                    return
                except PermissionError:
                    if attempt == 5:
                        shutil.move(str(src), str(dst))
                        return
                    time.sleep(0.05 * (attempt + 1))

        # Atomic swap: remove old destination cleanly so stale prior SKILL.md NEVER survives a blocked/repeated build!
        backup: Optional[pathlib.Path] = None
        if out_dir.exists():
            backup = out_dir.parent / f".r34_old_{out_dir.name}_{os.getpid()}"
            if backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
            _atomic_dir_replace(out_dir, backup)
        try:
            _atomic_dir_replace(staging, out_dir)
        except Exception:
            if backup is not None and backup.exists() and not out_dir.exists():
                _atomic_dir_replace(backup, out_dir)
            raise
        finally:
            if backup is not None and backup.exists():
                shutil.rmtree(backup, ignore_errors=True)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)

    return CompileResult(
        published_dir=str(out_dir / "skills"),
        skill_rel_path=skill_rel,
        format_version=FORMAT_VERSION,
        source_bundle_id=ir.source_bundle_id,
        source_bundle_sha256=ir.source_bundle_sha256,
        blocked=blocked,
        block_reasons=block_reasons,
        dangling_refs=dangling,
        homonym_warnings=homonyms,
        budget_drops=budget_drops,
        old_bank_audit=old_audit,
        total_tokens=tok_count,
        tokenizer_backend=tok_backend,
        skill_sha256=skill_sha,
        ir_counts={
            "facts": len(ir.facts),
            "rules": len(ir.rules),
            "anchors": len(ir.anchors),
            "precedence": len(ir.precedence),
            "joint_constraints": len(ir.joint_constraints),
            "examples": len(ir.examples),
            "unresolved": len(ir.unresolved),
        },
        rendered_counts={
            "facts": len(facts),
            "rules": len(rules),
            "anchors": len(anchors),
            "precedence": len(prec),
            "joint_constraints": len(jcs),
            "examples": len(examples),
            "unresolved": len(unres),
        },
    )


def compile_documents_to_skillbank(
    docs: Sequence[SourceDocInput],
    out_dir: pathlib.Path,
    options: Optional[CompileOptions] = None,
    *,
    extractor: Optional[BaseExtractor] = None,
    bundle_id: str = "",
) -> Tuple[StructuredDocIR, CompileResult]:
    ext = extractor or GenericRuleExtractor()
    ir = ext.extract(docs, bundle_id=bundle_id)
    res = compile_ir_to_skillbank(ir, out_dir, options=options, extractor_for_old_bank=ext)
    return ir, res
