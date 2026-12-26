"""Upstream-only Compiler: builds UpstreamIR and renders 4 controlled SkillBank variants.

Configurations:
  - original   : Unmodified frozen A_Original SkillBank.
  - m1_only    : Original + M1 (Anchors, Role-Action-Direction separation, EXAMPLE_ONLY guards, ZH-EN gap flags).
  - m2_only    : Original + M2 (Eligibility preconditions, exclusions, FILTER_BEFORE_SUPERSEDE, conflict/gap notices).
  - m1_plus_m2 : Original + M1 + M2.

All three modified variants edit the EXACT SAME fixed target Skill subset in the EXACT SAME order,
with zero context compression, zero language rewrite, and zero downstream leakage.
"""
from __future__ import annotations

from hashlib import sha256
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from .m1_anchors import run_m1
from .m2_eligibility import run_m2
from .schema import UpstreamIR

_M2_KEYWORDS = (
    "资格", "排除", "覆盖", "替代", "前置", "门控", "冲突", "草稿", "初稿", "损坏", "版本", "阈值",
    "eligible", "exclude", "supersede", "override", "precondition", "gate", "conflict", "draft", "corrupt", "threshold",
)


def compile_upstream(
    source_text: str,
    original_skills: Optional[Dict[str, str]] = None,
    source_label: str = "source.md",
) -> UpstreamIR:
    """Strictly upstream-only extraction (NEVER reads instruction.md, Oracle, or task IDs)."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    segments, anchors, facts, missing_verbatim, zh_gaps = run_m1(source_text, original_skills)
    rules, gaps = run_m2(segments, anchors, facts)
    return UpstreamIR(
        source_label=source_label,
        source_sha256=src_hash,
        segments_count=len(segments),
        anchors=anchors,
        action_facts=facts,
        eligibility_rules=rules,
        upstream_gaps=gaps,
        missing_verbatim_in_skills=missing_verbatim,
        zh_en_term_gaps=zh_gaps,
    )


def select_fixed_target_skills(
    ir: UpstreamIR,
    original_skills: Dict[str, str],
    max_files: int = 8,
) -> List[str]:
    """Deterministically pick ONE fixed subset of Skill IDs shared by m1_only, m2_only, and m1_plus_m2."""
    if not original_skills:
        return []
    n_total = len(original_skills)
    target_k = min(n_total, max(3, min(max_files, max(1, (n_total + 3) // 4))))

    anchor_terms = [
        a.text for a in ir.anchors
        if a.category in ("ROLE", "EXAMPLE_PHRASE", "LITERAL_PHRASE", "ITEM_TITLE") and len(a.text) >= 4
    ]
    zh_terms = [z.zh_term for z in ir.zh_en_term_gaps]

    scored: List[Tuple[int, str]] = []
    for sid, text in sorted(original_skills.items()):
        low = text.lower()
        score = 0
        for term in anchor_terms:
            if term.lower() in low:
                score += 3
        for zt in zh_terms:
            if zt in text:
                score += 2
        for kw in _M2_KEYWORDS:
            if kw in low:
                score += 1
        scored.append((score, sid))

    scored.sort(key=lambda x: (-x[0], x[1]))
    chosen = sorted(sid for _, sid in scored[:target_k])
    return chosen


def render_m1_block(ir: UpstreamIR) -> str:
    """Render auditable M1 Markdown block strictly from upstream evidence."""
    lines = ["", "## [M1 Automated Evidence Anchors & Role-Action Bindings]"]
    lines.append(f"- Source SHA-256: `{ir.source_sha256[:16]}` (upstream-only; no downstream task leakage)")

    norm_roles = [a for a in ir.anchors if a.category == "ROLE" and a.binding_level == "NORMATIVE"]
    if norm_roles:
        lines.append("- Normative Roles (verbatim English anchors):")
        for a in norm_roles[:10]:
            lines.append(f"  - `{a.text}` (line {a.line}, {a.section_kind})")

    if ir.action_facts:
        lines.append("- Action-Role-Direction Bindings (provider, recipient, and initiator kept strictly separate):")
        for f in ir.action_facts[:12]:
            lines.append(
                f"  - [{f.fact_id}] `{f.action_kind}` | slot=`{f.role_slot}` | direction=`{f.direction}` "
                f"| entity=`{f.target_entity}` | exclusivity=`{f.exclusivity}` (line {f.line})"
            )

    ex_phrases = [a for a in ir.anchors if a.category == "EXAMPLE_PHRASE"]
    if ex_phrases:
        lines.append("- Exemplar Phrases (EXAMPLE_ONLY upstream; preserve verbatim, do NOT auto-promote to mandatory without downstream contract):")
        for a in ex_phrases[:6]:
            lines.append(f"  - `{a.text}` (line {a.line})")

    ex_insts = [a for a in ir.anchors if a.category == "EXAMPLE_INSTANCE"]
    if ex_insts:
        names = ", ".join(f"`{a.text}`" for a in ex_insts[:10])
        lines.append(f"- Non-Binding Example Person Names (EXAMPLE_ONLY — MUST NOT be treated as mandatory gating constraints): {names}")

    titles = [a for a in ir.anchors if a.category == "ITEM_TITLE"]
    if titles:
        lines.append("- Verbatim Document Item Titles (match strictness UNSPECIFIED upstream):")
        for a in titles[:8]:
            lines.append(f"  - `{a.text}` (line {a.line})")

    unverified_zh = [z for z in ir.zh_en_term_gaps if z.status == "UNVERIFIED_TRANSLATION_NEEDS_REVIEW"]
    if unverified_zh:
        terms = ", ".join(f"`{z.zh_term}`({z.skill_occurrences}x)" for z in unverified_zh[:8])
        lines.append(f"- Unverified Chinese Role Terms in Original Skills (verify against verbatim English anchors above): {terms}")

    return "\n".join(lines) + "\n"


def render_m2_block(ir: UpstreamIR) -> str:
    """Render auditable M2 Markdown block strictly from upstream evidence."""
    lines = ["", "## [M2 Automated Eligibility, Exclusion & Override Constraints]"]
    lines.append(f"- Source SHA-256: `{ir.source_sha256[:16]}` (upstream-only; unknown constraints left UNSPECIFIED)")

    if ir.eligibility_rules:
        lines.append("- Extracted Eligibility / Exclusion / Override Rules:")
        for r in ir.eligibility_rules[:12]:
            order_s = " -> ".join(r.dependency_order) if r.dependency_order else "UNSPECIFIED"
            excl_s = f", excluded={r.excluded_values}" if r.excluded_values else ""
            lines.append(
                f"  - [{r.rule_id}] `{r.rule_kind}` ({r.resolution_status}, line {r.line}): "
                f"{r.summary} | order=`{order_s}`{excl_s}"
            )
    else:
        lines.append("- No deterministic eligibility/supersession rules found in normative source sections.")

    if ir.upstream_gaps:
        lines.append("- Explicit Upstream-Unrecoverable Gaps (do NOT infer without explicit source or downstream public contract):")
        for g in ir.upstream_gaps:
            lines.append(f"  - [{g.gap_id}] `{g.category}`: {g.description} ({g.why_unrecoverable_upstream})")

    return "\n".join(lines) + "\n"


def render_four_variants(
    ir: UpstreamIR,
    original_skills: Dict[str, str],
    max_files: int = 8,
) -> Tuple[List[str], Dict[str, Dict[str, str]]]:
    """Render all 4 toggle configurations on the exact same fixed skill subset."""
    target_ids = select_fixed_target_skills(ir, original_skills, max_files=max_files)
    m1_block = render_m1_block(ir)
    m2_block = render_m2_block(ir)

    variants: Dict[str, Dict[str, str]] = {
        "original": dict(original_skills),
        "m1_only": dict(original_skills),
        "m2_only": dict(original_skills),
        "m1_plus_m2": dict(original_skills),
    }

    for sid in target_ids:
        base = original_skills[sid].rstrip("\n") + "\n"
        variants["m1_only"][sid] = base + m1_block
        variants["m2_only"][sid] = base + m2_block
        variants["m1_plus_m2"][sid] = base + m1_block + m2_block

    return target_ids, variants


def _load_o200k_encoder():
    """Load real tiktoken o200k_base encoder if installed & cached offline (never fakes len//4)."""
    try:
        import tiktoken  # type: ignore

        return tiktoken.get_encoding("o200k_base")
    except Exception:
        return None


def measure_variant_diffs(
    target_ids: List[str],
    variants: Dict[str, Dict[str, str]],
) -> List[Dict[str, Any]]:
    """Compute exact UTF-8 bytes and real o200k_base token counts across all 4 variants."""
    enc = _load_o200k_encoder()
    tokenizer_kind = "tiktoken_o200k_base" if enc is not None else "unavailable"

    def bank_stats(bank: Dict[str, str]) -> Tuple[int, Optional[int], str]:
        ordered_text = "\n\n".join(bank[k] for k in sorted(bank.keys()))
        b = len(ordered_text.encode("utf-8"))
        tok = len(enc.encode(ordered_text, disallowed_special=())) if enc is not None else None
        h = sha256(ordered_text.encode("utf-8")).hexdigest()[:16]
        return b, tok, h

    orig_bytes, orig_tok, _ = bank_stats(variants["original"])
    rows: List[Dict[str, Any]] = []
    for cfg in ("original", "m1_only", "m2_only", "m1_plus_m2"):
        bank = variants[cfg]
        b, tok, h = bank_stats(bank)
        changed = sorted(sid for sid in bank if bank[sid] != variants["original"][sid])
        rows.append({
            "config": cfg,
            "total_skills": len(bank),
            "modified_skills_count": len(changed),
            "fixed_target_subset_match": (changed == target_ids) if cfg != "original" else (len(changed) == 0),
            "modified_skill_ids": [s[:8] for s in changed],
            "total_utf8_bytes": b,
            "delta_utf8_bytes": b - orig_bytes,
            "tokenizer_kind": tokenizer_kind,
            "total_tokens": tok,
            "delta_tokens": (tok - orig_tok) if (tok is not None and orig_tok is not None) else None,
            "bank_sha256_16": h,
        })
    return rows
