"""R2 Generator: The ONLY module that knows arm configurations (original / m1_only / m2_only / m1_plus_m2).

Outputs anonymized, content-addressed artifacts (RuleBundleIR + rendered SkillBank texts)
containing ZERO arm names, ZERO config labels, and ZERO task IDs inside the artifact payload.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any, Dict, List, Optional, Tuple

from .m1_extractor import run_m1, segment_source
from .m2_extractor import run_m2
from .schema import RuleBundleIR

_M2_KEYWORDS = (
    "资格", "排除", "覆盖", "替代", "前置", "门控", "冲突", "草稿", "初稿", "损坏", "版本", "阈值",
    "eligible", "exclude", "supersede", "override", "precondition", "gate", "conflict", "draft", "corrupt", "threshold",
)


def _escape_field(val: str) -> str:
    return val.replace("\n", " ").replace("|", "/").strip()


def render_structured_markdown_section(ir: RuleBundleIR) -> str:
    """Render IR into human-readable, arm-blind, round-trip-parseable Markdown lines.

    Contains NO arm label, NO config name, NO task ID, and NO hidden JSON blob.
    """
    lines = ["", "## [Structured Evidence & Rules]"]
    if ir.source_sha256:
        lines.append(f"- [META] source_sha256={ir.source_sha256[:16]}")

    for a in ir.anchors:
        lines.append(
            f"- [ANCHOR] id={a.anchor_id} | category={a.category} | binding={a.binding_level} "
            f"| line={a.line} | section={a.section_kind} | text={_escape_field(a.text)}"
        )

    for f in ir.action_facts:
        lines.append(
            f"- [ACTION] id={f.fact_id} | kind={f.action_kind} | slot={f.role_slot} "
            f"| direction={f.direction} | polarity={f.polarity} | exclusivity={f.exclusivity} "
            f"| object_norm={_escape_field(f.object_norm)} | target={_escape_field(f.target_entity)} "
            f"| line={f.line} | section={f.section_kind} | provenance={f.provenance}"
        )

    for sr in ir.status_rules:
        lines.append(
            f"- [STATUS] id={sr.rule_id} | status={sr.status_value} | polarity={sr.polarity} "
            f"| scope={_escape_field(sr.scope_object)} | line={sr.line} | section={sr.section_kind} | provenance={sr.provenance}"
        )

    for tr in ir.threshold_rules:
        vstr = tr.version_tag or "none"
        lines.append(
            f"- [THRESHOLD] id={tr.rule_id} | object_norm={_escape_field(tr.object_norm)} "
            f"| op={tr.operator} | value={tr.value} | unit={tr.unit} | version={vstr} "
            f"| line={tr.line} | section={tr.section_kind} | provenance={tr.provenance}"
        )

    for ov in ir.override_rules:
        lines.append(
            f"- [OVERRIDE] id={ov.rule_id} | policy={ov.policy_kind} "
            f"| precondition_required={str(ov.precondition_required).lower()} "
            f"| line={ov.line} | section={ov.section_kind} | provenance={ov.provenance}"
        )

    for gt in ir.gate_rules:
        fb = ",".join(gt.fallback_artifact_types) if gt.fallback_artifact_types else "none"
        lines.append(
            f"- [GATE] id={gt.rule_id} | kind={gt.rule_kind} | fallbacks={fb} "
            f"| line={gt.line} | section={gt.section_kind} | provenance={gt.provenance}"
        )

    for cf in ir.conflicts:
        vals = ",".join(_escape_field(v) for v in cf.competing_values)
        lns = ",".join(str(x) for x in cf.evidence_lines)
        lines.append(
            f"- [CONFLICT] id={cf.conflict_id} | kind={cf.conflict_kind} | target_key={_escape_field(cf.target_key)} "
            f"| values={vals} | lines={lns} | status={cf.resolution_status}"
        )

    for gp in ir.upstream_gaps:
        lns = ",".join(str(x) for x in gp.evidence_lines) if gp.evidence_lines else "none"
        lines.append(
            f"- [GAP] id={gp.gap_id} | category={gp.category} | lines={lns} | desc={_escape_field(gp.description)}"
        )

    for zg in ir.zh_en_term_gaps:
        if zg.status == "UNVERIFIED_TRANSLATION_NEEDS_REVIEW":
            lines.append(
                f"- [ZH_GAP] term={_escape_field(zg.zh_term)} | count={zg.skill_occurrences} | status={zg.status}"
            )

    lines.append("## [/Structured Evidence & Rules]")
    return "\n".join(lines) + "\n"


def select_fixed_target_skills(
    full_ir: RuleBundleIR,
    original_skills: Dict[str, str],
    max_files: int = 1,
) -> List[str]:
    """Deterministically pick ONE fixed skill subset shared across m1_only, m2_only, m1_plus_m2.

    Default max_files=1 avoids duplicating the full rule block 8x across multiple Skill files,
    keeping token overhead minimal while preserving exact fixed-target control.
    """
    if not original_skills:
        return []
    target_k = min(len(original_skills), max(1, max_files))

    anchor_terms = [
        a.text for a in full_ir.anchors
        if a.category in ("ROLE", "EXAMPLE_PHRASE", "LITERAL_PHRASE", "ITEM_TITLE") and len(a.text) >= 4
    ]
    zh_terms = [z.zh_term for z in full_ir.zh_en_term_gaps]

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
    return sorted(sid for _, sid in scored[:target_k])


def build_arm_ir(
    arm_mode: str,
    source_text: str,
    original_skills: Optional[Dict[str, str]] = None,
) -> RuleBundleIR:
    """Build strictly isolated arm IR (only generator sees arm_mode; output IR carries NO arm label!)."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    if arm_mode == "original":
        return RuleBundleIR(
            consumable=False,
            non_consumable_reason="UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL",
            source_sha256=src_hash,
        )

    if arm_mode == "m1_only":
        _, anchors, facts, m1_conflicts, miss, zh = run_m1(source_text, original_skills)
        return RuleBundleIR(
            consumable=True,
            source_sha256=src_hash,
            anchors=anchors,
            action_facts=facts,
            conflicts=m1_conflicts,
            missing_verbatim_in_skills=miss,
            zh_en_term_gaps=zh,
        )

    if arm_mode == "m2_only":
        segs = segment_source(source_text)
        st_rules, thr_rules, ov_rules, gt_rules, m2_conflicts, gaps = run_m2(segs, anchors=[], facts=[])
        return RuleBundleIR(
            consumable=True,
            source_sha256=src_hash,
            status_rules=st_rules,
            threshold_rules=thr_rules,
            override_rules=ov_rules,
            gate_rules=gt_rules,
            conflicts=m2_conflicts,
            upstream_gaps=gaps,
        )

    if arm_mode == "m1_plus_m2":
        segs, anchors, facts, m1_conflicts, miss, zh = run_m1(source_text, original_skills)
        st_rules, thr_rules, ov_rules, gt_rules, m2_conflicts, gaps = run_m2(segs, anchors=anchors, facts=facts)
        return RuleBundleIR(
            consumable=True,
            source_sha256=src_hash,
            anchors=anchors,
            action_facts=facts,
            status_rules=st_rules,
            threshold_rules=thr_rules,
            override_rules=ov_rules,
            gate_rules=gt_rules,
            conflicts=m1_conflicts + m2_conflicts,
            upstream_gaps=gaps,
            missing_verbatim_in_skills=miss,
            zh_en_term_gaps=zh,
        )

    raise ValueError(f"Unknown arm_mode: {arm_mode}")


def generate_four_arm_artifacts(
    source_text: str,
    original_skills: Dict[str, str],
    max_target_files: int = 1,
) -> Dict[str, Any]:
    """Generate anonymized IR + rendered SkillBank for all 4 arms using ONE fixed target file set."""
    arm_irs = {
        mode: build_arm_ir(mode, source_text, original_skills)
        for mode in ("original", "m1_only", "m2_only", "m1_plus_m2")
    }
    target_ids = select_fixed_target_skills(arm_irs["m1_plus_m2"], original_skills, max_files=max_target_files)

    rendered_banks: Dict[str, Dict[str, str]] = {}
    for mode, ir in arm_irs.items():
        bank = dict(original_skills)
        if mode != "original":
            block = render_structured_markdown_section(ir)
            for sid in target_ids:
                bank[sid] = bank[sid].rstrip("\n") + "\n" + block
        rendered_banks[mode] = bank

    return {
        "target_skill_ids": target_ids,
        "arm_irs": arm_irs,
        "rendered_banks": rendered_banks,
    }


def _load_o200k_encoder():
    try:
        import tiktoken  # type: ignore

        return tiktoken.get_encoding("o200k_base")
    except Exception:
        return None


def measure_bank_stats(
    target_ids: List[str],
    rendered_banks: Dict[str, Dict[str, str]],
) -> List[Dict[str, Any]]:
    enc = _load_o200k_encoder()
    tok_kind = "tiktoken_o200k_base" if enc is not None else "unavailable"

    def stats(bank: Dict[str, str]) -> Tuple[int, Optional[int], str]:
        joined = "\n\n".join(bank[k] for k in sorted(bank))
        b = len(joined.encode("utf-8"))
        t = len(enc.encode(joined, disallowed_special=())) if enc is not None else None
        h = sha256(joined.encode("utf-8")).hexdigest()[:16]
        return b, t, h

    orig_b, orig_t, _ = stats(rendered_banks["original"])
    rows = []
    for mode in ("original", "m1_only", "m2_only", "m1_plus_m2"):
        bank = rendered_banks[mode]
        b, t, h = stats(bank)
        changed = sorted(sid for sid in bank if bank[sid] != rendered_banks["original"][sid])
        rows.append({
            "arm": mode,
            "total_skills": len(bank),
            "modified_skills_count": len(changed),
            "fixed_target_match": (changed == target_ids) if mode != "original" else (len(changed) == 0),
            "modified_skill_ids": [s[:8] for s in changed],
            "total_utf8_bytes": b,
            "delta_utf8_bytes": b - orig_b,
            "tokenizer_kind": tok_kind,
            "total_tokens": t,
            "delta_tokens": (t - orig_t) if (t is not None and orig_t is not None) else None,
            "bank_sha256_16": h,
        })
    return rows
