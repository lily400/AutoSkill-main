"""R3.3.1 Minimal Viable Source-Only SkillBank Bridge & Real Driver Mock Delivery Audit.

Strict scientific & engineering boundaries (updated per pre-trial audit):
  1. Compilation reads ONLY associated source documents (+ read-only original SkillBank for
     conflict/duplicate checking). NEVER reads public instruction.md, probes, Oracle, or answers!
  2. ZERO fabricated PROCESS_RULE priors: every compiled item MUST be grounded in an exact,
     non-empty raw-source span (span_end > span_start) with independently verified:
       - source_sha256, source_line (computed directly from raw offset),
       - raw_source_excerpt & raw_source_excerpt_sha256,
       - compiled_text & compiled_text_sha256.
  3. Multi-title & substitution extraction inside the SAME Question (general structural heuristics,
     zero task/title/line-number hardcoding):
       - Distinguishes PRIMARY_BODY vs RELATED_OR_NAV vs COMMENTARY vs GENERIC_TRANSCRIPT_HEADER.
       - Never stops at the first title line inside a Question.
       - Marks multi-variant title candidates explicitly as PENDING_VERIFICATION_MULTIPLE_CANDIDATES.
       - Extracts general substitution/alternative rules from PRIMARY_BODY only (excludes comments!).
  4. Role clarity & document-vs-runtime boundary:
       - Clearly states who PROVIDES vs who RECEIVES.
       - Explicitly tags document-case precedence rules as document-level only (never directly
         substituting document example records for runtime inputs).
  5. Supports BOTH production ProvisionGuard (controlled-skill-provision-v1, forced full-bank
     symmetric across OriginalSkill & R33EnhancedSkill) AND autonomous SkillUseGuard selection
     (recording omitted/unread skills explicitly) PLUS real DirectDoc wire transport!
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass
import hashlib
import json
import pathlib
import re
import tempfile
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape

import httpx

from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33
from prototype_m1m2m3_r3_3.schema import R33BundleIR, sha256_text

RE_QUOTED_VERBATIM = re.compile(r'["“]([^"”\n]{12,200})["”]')
RE_QUESTION_HDR = re.compile(r"^##\s+Question\s+(\d+)\s*$", re.I)

# Non-primary noise zones (navigation, related posts, sidebars, comments, disclaimers)
RE_NOISE_ZONE_START = re.compile(
    r"^(?:related|post\s+navigation|previous\s+post|next\s+post|other\s+posts\s+you\s+may\s+enjoy|"
    r"join\s+the\s+conversation|comments?|leave\s+a\s+reply|about\s+me|featured\s+recipes|"
    r"instant\s+pot\s+recipes|support\s+this\s+site|share\s+this\s*:|affiliate\s+note\s*:|"
    r"amazon\s+affiliate\s+disclaimer\s*:|medical\s+disclaimer\s*:)\s*$",
    re.I,
)
RE_BLOG_DATE_CATEGORY = re.compile(
    r"^(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}\b.*/",
    re.I,
)
RE_GENERIC_STRUCTURAL_HDR = re.compile(
    r"^(?:(?:component\s+\d+\s*[:—–-]\s*)?conversation\s+transcript|"
    r"metadata|system\s+context|user\s+questions|artifacts?|\[artifacts?\]|"
    r"method|ingredients?|instructions?|notes?|nutrition|print\s+recipe|"
    r"step\s+\d+|serves\s+\d+|course\s+\w+|serving\s*:|to\s+store\s*:|notes\s+on\s+making\b|"
    r"hi,\s+i['’]m\b|note\s*:|a\s+bowl\s+of\b|instagram|facebook|tiktok|twitter|email|newsletter|more\s+about\s+me|reply|name\s*\*|website|comment\s*\*)\b",
    re.I,
)
RE_RECIPE_BODY_ANCHOR = re.compile(
    r"^(?:serves\s+\d+|ingredients?|method|instructions?|print\s+recipe|course\s+\w+|step\s+1)\b",
    re.I,
)
RE_INGREDIENT_LINE = re.compile(
    r"^(?:\d|½|¼|¾|thumb-sized\b|pinch\s+|.*\b(?:teaspoon|tablespoon|to\s+taste)\b)",
    re.I,
)
RE_KV_METADATA_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9 _-]{1,25}:\s+\S")
RE_SUBSTITUTION_SENT = re.compile(
    r"(?i)\b(?:offer\s+alternatives?\s+such\s+as|to\s+reduce[^.\n]{0,40}\byou\s+(?:could|can|may)\s+use|"
    r"instead\s+of\b[^.\n]{0,50}\b(?:use|try|swap)|(?:substitute|replace|swap)\b[^.\n]{0,50}\b(?:with|for)\b)"
)


@dataclass
class CompiledRuleItem:
    item_id: str
    item_kind: str  # VERBATIM_LITERAL | ITEM_TITLE | SUBSTITUTION_RULE | ROLE_RULE | PRECEDENCE_RULE | DENIED_RULE
    label: str
    text: str  # Compiled concise executable text
    compiled_text_sha256: str
    raw_source_excerpt: str
    raw_source_excerpt_sha256: str
    source_line: int
    source_span_start: int
    source_span_end: int
    scope_id: str
    evidence_role: str  # PRIMARY_BODY | SYSTEM_CONTEXT | DOCUMENT_CASE_ONLY
    verification_status: str = "VERIFIED_UNIQUE"  # VERIFIED_UNIQUE | PENDING_VERIFICATION_MULTIPLE_CANDIDATES


@dataclass
class BridgeBuildResult:
    candidate_bank_dir: str
    provenance_index_path: str
    skill_id: str
    skill_rel_path: str
    original_skill_count: int
    candidate_skill_count: int
    original_total_bytes: int
    candidate_total_bytes: int
    delta_bytes: int
    compiled_items: List[CompiledRuleItem]
    duplicate_items_in_existing: List[Dict[str, Any]]
    conflicts_with_existing: List[Dict[str, Any]]
    blocked_due_to_conflict: bool
    skill_sha256: str
    source_sha256: str


def _norm_ws_map(raw: str) -> Tuple[str, List[int]]:
    out: List[str] = []
    imap: List[int] = []
    prev_sp = True
    for i, ch in enumerate(raw):
        if ch.isspace():
            if not prev_sp:
                out.append(" ")
                imap.append(i)
                prev_sp = True
        else:
            out.append(ch.casefold())
            imap.append(i)
            prev_sp = False
    if out and out[-1] == " ":
        out.pop()
        imap.pop()
    return "".join(out), imap


def _locate_raw_span(source_text: str, excerpt: str, hint_span: Tuple[int, int] = (-1, -1)) -> Tuple[int, int, int, str]:
    """Guarantee exact non-empty raw span (start, end, 1-based line, exact slice) in source_text."""
    s0, e0 = hint_span
    if 0 <= s0 < e0 <= len(source_text):
        sl = source_text[s0:e0]
        if sl.strip():
            ln = source_text.count("\n", 0, s0) + 1
            return s0, e0, ln, sl
    ex = excerpt.strip()
    if ex:
        pos = source_text.find(ex)
        if pos != -1:
            ln = source_text.count("\n", 0, pos) + 1
            return pos, pos + len(ex), ln, source_text[pos:pos + len(ex)]
        norm_s, imap = _norm_ws_map(source_text)
        norm_q, _ = _norm_ws_map(ex)
        if norm_q:
            np = norm_s.find(norm_q)
            if np != -1:
                rs = imap[np]
                re_i = imap[np + len(norm_q) - 1] + 1
                ln = source_text.count("\n", 0, rs) + 1
                return rs, re_i, ln, source_text[rs:re_i]
    raise ValueError(f"Could not ground non-empty raw span for excerpt: {excerpt[:80]!r}")


def _title_core_words(title: str) -> set[str]:
    base = re.sub(r"\([^)]*\)", "", title).lower()
    return {w for w in re.findall(r"[a-z]{3,}", base) if w not in ("the", "and", "with", "for", "from", "low", "carb", "vegan", "keto")}


def _extract_source_only_items(source_text: str, ir: R33BundleIR) -> List[CompiledRuleItem]:
    """Extract strictly source-grounded items with verified raw spans & zero fabricated priors."""
    items: List[CompiledRuleItem] = []
    seen_keys = set()
    raw_lines = source_text.splitlines(keepends=True)
    line_starts: List[int] = []
    pos = 0
    for ln in raw_lines:
        line_starts.append(pos)
        pos += len(ln)

    def _add(
        kind: str,
        label: str,
        compiled_text: str,
        raw_start: int,
        raw_end: int,
        scope: str,
        evidence_role: str,
        verification_status: str = "VERIFIED_UNIQUE",
    ) -> None:
        assert 0 <= raw_start < raw_end <= len(source_text), f"Empty or invalid span: {(raw_start, raw_end)}"
        raw_slice = source_text[raw_start:raw_end]
        assert raw_slice.strip(), "Raw source excerpt must be non-empty"
        actual_line = source_text.count("\n", 0, raw_start) + 1
        ct = compiled_text.strip()
        key = (kind, ct.casefold())
        if not ct or key in seen_keys:
            return
        seen_keys.add(key)
        items.append(CompiledRuleItem(
            item_id=f"R331-{len(items)+1:03d}",
            item_kind=kind,
            label=label,
            text=ct,
            compiled_text_sha256=sha256_text(ct),
            raw_source_excerpt=raw_slice,
            raw_source_excerpt_sha256=sha256_text(raw_slice),
            source_line=actual_line,
            source_span_start=raw_start,
            source_span_end=raw_end,
            scope_id=scope,
            evidence_role=evidence_role,
            verification_status=verification_status,
        ))

    # --- Pass A: Zone-aware scan for verbatim quotes, multi-titles per Question, and substitution rules ---
    cur_scope = "GLOBAL"
    in_noise_zone = False
    title_candidates_by_scope: Dict[str, List[Tuple[str, int, int, str]]] = {}

    for idx, raw_ln in enumerate(raw_lines):
        s = raw_ln.strip()
        mq = RE_QUESTION_HDR.match(s)
        if mq:
            cur_scope = f"Q{mq.group(1)}"
            in_noise_zone = False
            continue

        if not s:
            continue
        if RE_NOISE_ZONE_START.match(s):
            in_noise_zone = True
            continue
        if in_noise_zone:
            continue

        # 1. Verbatim quoted strings in System Context (GLOBAL)
        if cur_scope == "GLOBAL":
            for m in RE_QUOTED_VERBATIM.finditer(raw_ln):
                lit = m.group(1).strip()
                st_off = line_starts[idx] + m.start(1)
                _add("VERBATIM_LITERAL", f"verbatim_quote_L{idx+1}", lit, st_off, st_off + len(lit), "GLOBAL", "SYSTEM_CONTEXT")

        # 2. General substitution/alternative sentences inside PRIMARY_BODY / SYSTEM_CONTEXT
        if RE_SUBSTITUTION_SENT.search(s):
            for sent in re.split(r"(?<=[.!?])\s+", s):
                if RE_SUBSTITUTION_SENT.search(sent):
                    sp_s = line_starts[idx] + raw_ln.find(sent)
                    _add(
                        "SUBSTITUTION_RULE",
                        f"substitution_L{idx+1}",
                        sent.strip(),
                        sp_s,
                        sp_s + len(sent.strip()),
                        cur_scope,
                        "SYSTEM_CONTEXT" if cur_scope == "GLOBAL" else "PRIMARY_BODY",
                    )

        # 3. Multi-title structural candidate detection inside Questions (NEVER stops at first title!)
        if cur_scope != "GLOBAL":
            if (
                3 <= len(s) <= 95
                and not s.startswith(("-", "*", "#", "|", "[", ">", "Artifact "))
                and not s.endswith((".", "!", "?", ":", ")"))
                and not RE_GENERIC_STRUCTURAL_HDR.match(s)
                and not RE_INGREDIENT_LINE.match(s)
                and not RE_KV_METADATA_LINE.match(s)
                and not RE_BLOG_DATE_CATEGORY.match(s)
                and re.search(r"[A-Za-z]{3,}", s)
            ):
                # Skip sidebar teaser links immediately followed by a date+category line!
                nxt_nonempty = next((raw_lines[j].strip() for j in range(idx + 1, min(idx + 3, len(raw_lines))) if raw_lines[j].strip()), "")
                if RE_BLOG_DATE_CATEGORY.match(nxt_nonempty):
                    continue
                # Check structural evidence: followed by body anchor (Serves/Ingredients/Method/Print Recipe/Course)
                # OR starts right after Question header / end of previous Method step!
                lookahead = [raw_lines[j].strip() for j in range(idx + 1, min(idx + 12, len(raw_lines))) if raw_lines[j].strip()]
                has_immediate_body_anchor = any(RE_RECIPE_BODY_ANCHOR.match(x) for x in lookahead[:5])
                prev_nonempty = next((raw_lines[j].strip() for j in range(idx - 1, max(-1, idx - 4), -1) if raw_lines[j].strip()), "")
                follows_question_or_step = bool(RE_QUESTION_HDR.match(prev_nonempty) or re.search(r"\bto\s+serve\.?\s*$", prev_nonempty, re.I) or prev_nonempty.lower().startswith("step "))
                if has_immediate_body_anchor or follows_question_or_step:
                    st_off = line_starts[idx] + raw_ln.find(s)
                    ev_tag = "PRIMARY_RECIPE_CARD" if has_immediate_body_anchor else "PRIMARY_SECTION_LEAD"
                    title_candidates_by_scope.setdefault(cur_scope, []).append((s, st_off, st_off + len(s), ev_tag))
            elif (
                3 <= len(s) <= 105
                and s.endswith(")")
                and "(" in s
                and not s.startswith(("-", "*", "#", "|", "[", ">", "Artifact "))
                and not RE_GENERIC_STRUCTURAL_HDR.match(s)
                and not RE_INGREDIENT_LINE.match(s)
            ):
                nxt_nonempty = next((raw_lines[j].strip() for j in range(idx + 1, min(idx + 3, len(raw_lines))) if raw_lines[j].strip()), "")
                if RE_BLOG_DATE_CATEGORY.match(nxt_nonempty):
                    continue
                lookahead = [raw_lines[j].strip() for j in range(idx + 1, min(idx + 6, len(raw_lines))) if raw_lines[j].strip()]
                if any(RE_RECIPE_BODY_ANCHOR.match(x) for x in lookahead) or any("net carbs" in x.lower() for x in lookahead[:2]):
                    st_off = line_starts[idx] + raw_ln.find(s)
                    ev_tag = "PRIMARY_RECIPE_CARD" if any(RE_RECIPE_BODY_ANCHOR.match(x) for x in lookahead) else "VARIANT_SUBHEADING"
                    title_candidates_by_scope.setdefault(cur_scope, []).append((s, st_off, st_off + len(s), ev_tag))

    # Emit unique titles per scope, flagging clusters with multiple wording variants as PENDING_VERIFICATION!
    emitted_title_norm = set()
    for sc in sorted(title_candidates_by_scope):
        cands = title_candidates_by_scope[sc]
        # Cluster candidates by shared core nouns so multiple wording variants of the same item
        # block are grouped together and marked PENDING_VERIFICATION_MULTIPLE_CANDIDATES!
        clusters: List[List[Tuple[str, int, int, str]]] = []
        for cand in cands:
            cw = _title_core_words(cand[0])
            placed = False
            for cl in clusters:
                if cw and _title_core_words(cl[0][0]) and len(cw & _title_core_words(cl[0][0])) >= min(2, len(cw)):
                    cl.append(cand)
                    placed = True
                    break
            if not placed:
                clusters.append([cand])

        for cl_idx, cl in enumerate(clusters, 1):
            distinct_surface = list(dict.fromkeys(x[0] for x in cl))
            ver_status = "PENDING_VERIFICATION_MULTIPLE_CANDIDATES" if len(distinct_surface) > 1 else "VERIFIED_UNIQUE"
            for t_str, sp_s, sp_e, ev_tag in cl:
                if t_str.casefold() in emitted_title_norm:
                    continue
                emitted_title_norm.add(t_str.casefold())
                _add(
                    "ITEM_TITLE",
                    f"item_title_{sc}_grp{cl_idx}_{ev_tag.lower()}",
                    t_str,
                    sp_s,
                    sp_e,
                    sc,
                    "PRIMARY_BODY",
                    verification_status=ver_status,
                )

    # --- Pass B: Verified ROLE_ACTION claims (explicit WHO provides vs WHO receives!) ---
    for c in ir.claims:
        if c.claim_kind == "ROLE_ACTION" and c.active:
            sp_s, sp_e, _, _ = _locate_raw_span(source_text, c.quote, (c.span_start, c.span_end))
            excl_tag = " [EXCLUSIVE IN SOURCE]" if c.exclusivity == "EXPLICIT_ONLY" else ""
            if c.role_slot == "provider":
                rule_txt = f"Provider role: `{c.value}` supplies `{c.target_object}` (action={c.action_or_op}, scope={c.scope_id}){excl_tag}"
            elif c.role_slot == "recipient":
                rule_txt = f"Recipient role: `{c.value}` receives `{c.target_object}` (action={c.action_or_op}, scope={c.scope_id}){excl_tag}"
            else:
                rule_txt = f"Role ({c.role_slot}): `{c.value}` for `{c.target_object}` (action={c.action_or_op}, scope={c.scope_id}){excl_tag}"
            _add("ROLE_RULE", f"role_{c.role_slot}_{c.target_object}", rule_txt, sp_s, sp_e, c.scope_id, "SYSTEM_CONTEXT" if c.scope_id == "GLOBAL" else "PRIMARY_BODY")

    # --- Pass C: Document-level verified precedence edges (explicitly marked DOCUMENT_CASE_ONLY!) ---
    for e in ir.precedence_edges:
        sp_s, sp_e, _, _ = _locate_raw_span(source_text, e.evidence_quote, (e.span_start, e.span_end))
        cond_s = f" [{e.condition_mode}: {e.condition}]" if e.condition else ""
        rule_txt = (
            f"Document-case precedence ONLY ({e.edge_kind}, scope={e.scope_id}, target={e.target_object}): "
            f"`{e.winner_ref}` supersedes `{e.loser_ref}`{cond_s} (do NOT substitute document example records for runtime objects)."
        )
        _add("PRECEDENCE_RULE", f"doc_edge_{e.edge_id}", rule_txt, sp_s, sp_e, e.scope_id, "DOCUMENT_CASE_ONLY")

    # --- Pass D: Explicitly denied document overrides ---
    for d in ir.denied_relations:
        sp_s, sp_e, _, _ = _locate_raw_span(source_text, d.evidence_quote, (d.span_start, d.span_end))
        rule_txt = (
            f"Denied document override ({d.edge_kind}, scope={d.scope_id}, target={d.target_object}): "
            f"`{d.winner_ref}` does NOT override `{d.loser_ref}`."
        )
        _add("DENIED_RULE", f"denied_{d.edge_id}", rule_txt, sp_s, sp_e, d.scope_id, "DOCUMENT_CASE_ONLY")

    # NOTE: ZERO fabricated PROCESS_RULE priors! Eligibility-before-supersede belongs strictly in the
    # shared public task contract (symmetric across all 3 arms), NEVER invented as a source-only rule!
    return items


def _load_existing_skillbank(bank_dir: pathlib.Path) -> Tuple[Dict[str, bytes], Dict[str, Dict[str, str]]]:
    files: Dict[str, bytes] = {}
    meta: Dict[str, Dict[str, str]] = {}
    if not bank_dir.exists():
        return files, meta
    for p in sorted(bank_dir.rglob("SKILL.md")):
        rel = p.relative_to(bank_dir).as_posix()
        sid = rel.split("/")[0]
        raw = p.read_bytes()
        files[rel] = raw
        txt = raw.decode("utf-8", errors="replace")
        m_name = re.search(r"(?m)^name:\s*(.+)$", txt)
        m_desc = re.search(r"(?m)^description:\s*(.+)$", txt)
        meta[sid] = {
            "name": m_name.group(1).strip().strip('"') if m_name else sid,
            "description": m_desc.group(1).strip().strip('"') if m_desc else f"Skill {sid}",
        }
    return files, meta


def _check_conflicts_and_duplicates(
    existing_files: Dict[str, bytes],
    items: List[CompiledRuleItem],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    duplicates: List[Dict[str, Any]] = []
    conflicts: List[Dict[str, Any]] = []
    decoded = {rel: raw.decode("utf-8", errors="replace") for rel, raw in sorted(existing_files.items())}
    for it in items:
        for rel, body in decoded.items():
            if it.item_kind in ("VERBATIM_LITERAL", "ITEM_TITLE") and it.text in body:
                duplicates.append({"item_id": it.item_id, "existing_skill": rel, "kind": "ALREADY_PRESENT_VERBATIM"})
            if it.item_kind == "VERBATIM_LITERAL":
                low_lit = it.text.lower()
                low_body = body.lower()
                if f'do not write "{low_lit}"' in low_body or f'never use "{low_lit}"' in low_body or f'do not use "{low_lit}"' in low_body:
                    conflicts.append({"item_id": it.item_id, "existing_skill": rel, "reason": "FORBIDDEN_VERBATIM_CONFLICT"})
            if it.item_kind == "ROLE_RULE":
                m_val = re.search(r":\s*`([^`]+)`", it.text)
                if m_val:
                    rval = m_val.group(1)
                    if re.search(rf"(?i)\b(?:never|do not|must not|forbid\w*)\b[^.\n]{{0,50}}\b{re.escape(rval)}\b", body):
                        conflicts.append({"item_id": it.item_id, "existing_skill": rel, "reason": f"ROLE_FORBIDDEN_CONFLICT:{rval}"})
            if it.item_kind == "PRECEDENCE_RULE":
                m_wl = re.search(r"`([^`]+)`\s+supersedes\s+`([^`]+)`", it.text)
                if m_wl:
                    w, l = m_wl.group(1), m_wl.group(2)
                    if re.search(rf"(?i)\b{re.escape(l)}\b\s+supersedes\s+\b{re.escape(w)}\b", body):
                        conflicts.append({"item_id": it.item_id, "existing_skill": rel, "reason": f"REVERSED_PRECEDENCE_CONFLICT:{l}_vs_{w}"})
    return duplicates, conflicts


def compile_r331_skillbank_candidate(
    *,
    source_text: str,
    original_bank_dir: pathlib.Path,
    out_candidate_dir: pathlib.Path,
    source_id: str,
    skill_id: str = "r331-verified-source-rules",
    block_on_conflict: bool = True,
) -> BridgeBuildResult:
    """Compile strictly source-grounded rules into a NEW isolated candidate SkillBank + provenance index."""
    src_sha = sha256_text(source_text)
    # Extract with raw line/span coordinates preserved (normalize_soft_wraps=False)
    ir = extract_b_r33(source_text, normalize_soft_wraps=False)
    items = _extract_source_only_items(source_text, ir)

    existing_files, _ = _load_existing_skillbank(original_bank_dir)
    duplicates, conflicts = _check_conflicts_and_duplicates(existing_files, items)
    blocked = bool(conflicts) and block_on_conflict

    out_candidate_dir.mkdir(parents=True, exist_ok=True)
    skills_dir = out_candidate_dir / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)

    orig_bytes = 0
    for rel, raw in sorted(existing_files.items()):
        orig_bytes += len(raw)
        dst = skills_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(raw)

    lines = [
        "---",
        f"id: {skill_id}",
        f"name: {skill_id}",
        "description: Strictly source-grounded verbatim anchors, primary item titles, substitutions, roles, and document-case precedence.",
        "version: 0.2.0",
        "---",
        "",
        "# Source-Verified Executable Rules (R3.3.1)",
        "",
        f"- source_id: `{source_id}`",
        f"- source_sha256: `{src_sha}`",
        "- Full raw spans and digests are stored externally in `provenance_index.json`.",
        "",
    ]

    by_kind = [
        ("VERBATIM_LITERAL", "## Verbatim Anchored Phrases (Source-Grounded)"),
        ("ITEM_TITLE", "## Primary Source Item Titles (Source-Grounded)"),
        ("SUBSTITUTION_RULE", "## Source Substitution / Alternative Rules"),
        ("ROLE_RULE", "## Verified Source Role Bindings (Provider vs Recipient)"),
        ("PRECEDENCE_RULE", "## Document-Case Precedence Notes (Not Runtime Objects)"),
        ("DENIED_RULE", "## Explicitly Denied Document Overrides"),
    ]
    for kind, hdr in by_kind:
        grp = [it for it in items if it.item_kind == kind]
        if not grp:
            continue
        lines.append(hdr)
        for it in grp:
            vtag = " [PENDING_VERIFICATION: multiple candidate phrasings in source]" if it.verification_status != "VERIFIED_UNIQUE" else ""
            if kind == "VERBATIM_LITERAL":
                lines.append(f'- [{it.item_id}] (L{it.source_line}) Exact verbatim text: "{it.text}"')
            elif kind == "ITEM_TITLE":
                lines.append(f"- [{it.item_id}] (L{it.source_line}, scope={it.scope_id}) `{it.text}`{vtag}")
            else:
                lines.append(f"- [{it.item_id}] (L{it.source_line}, scope={it.scope_id}) {it.text}")
        lines.append("")

    skill_md_bytes = ("\n".join(lines).rstrip() + "\n").encode("utf-8")
    skill_rel = f"{skill_id}/SKILL.md"
    if not blocked:
        dst_new = skills_dir / skill_rel
        dst_new.parent.mkdir(parents=True, exist_ok=True)
        dst_new.write_bytes(skill_md_bytes)

    prov_path = out_candidate_dir / "provenance_index.json"
    prov_doc = {
        "source_id": source_id,
        "source_sha256": src_sha,
        "skill_id": skill_id,
        "skill_rel_path": skill_rel,
        "blocked_due_to_conflict": blocked,
        "conflicts_with_existing": conflicts,
        "duplicate_items_in_existing": duplicates,
        "compiled_items": [asdict(it) for it in items],
        "r33_evidence_index_count": len(ir.evidence_index),
    }
    prov_path.write_text(json.dumps(prov_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    cand_files, _ = _load_existing_skillbank(skills_dir)
    cand_bytes = sum(len(v) for v in cand_files.values())
    return BridgeBuildResult(
        candidate_bank_dir=str(skills_dir),
        provenance_index_path=str(prov_path),
        skill_id=skill_id,
        skill_rel_path=skill_rel,
        original_skill_count=len(existing_files),
        candidate_skill_count=len(cand_files),
        original_total_bytes=orig_bytes,
        candidate_total_bytes=cand_bytes,
        delta_bytes=cand_bytes - orig_bytes,
        compiled_items=items,
        duplicate_items_in_existing=duplicates,
        conflicts_with_existing=conflicts,
        blocked_due_to_conflict=blocked,
        skill_sha256=hashlib.sha256(skill_md_bytes).hexdigest(),
        source_sha256=src_sha,
    )


def audit_bank_entity_and_role_coverage(
    skills_dir: pathlib.Path,
    checks: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Audit raw entity presence AND explicit role/rule presence separately across a SkillBank."""
    files, _ = _load_existing_skillbank(skills_dir)
    decoded = {rel: raw.decode("utf-8", errors="replace") for rel, raw in sorted(files.items())}
    rows = []
    for chk in checks:
        needle = chk["needle"]
        pattern = chk.get("role_pattern")
        entity_files = [rel for rel, txt in decoded.items() if needle in txt]
        role_files = [rel for rel, txt in decoded.items() if pattern and re.search(pattern, txt, re.I)] if pattern else []
        rows.append({
            "check_name": chk["name"],
            "needle": needle,
            "entity_file_count": len(entity_files),
            "entity_present": bool(entity_files),
            "explicit_role_or_rule_file_count": len(role_files),
            "explicit_role_or_rule_present": bool(role_files),
            "sample_files": "|".join((role_files or entity_files)[:3]),
        })
    return rows


def _count_messages_with_backend(messages: List[Dict[str, Any]]) -> Tuple[int, str]:
    """Count message tokens with explicit backend provenance — NEVER mislabel byte/4 fallback as o200k!"""
    try:
        import tiktoken
        enc = tiktoken.get_encoding("o200k_base")
        return len(enc.encode(json.dumps(messages, ensure_ascii=False), disallowed_special=())), "tiktoken:o200k_base"
    except Exception:
        return max(1, len(json.dumps(messages, ensure_ascii=False).encode("utf-8")) // 4), "utf8_bytes_div_4_estimate"


def _tiktoken_count_messages(messages: List[Dict[str, Any]]) -> int:
    toks, _ = _count_messages_with_backend(messages)
    return toks


def run_protocol_driven_mock_delivery(
    *,
    protocol: Dict[str, Any],
    task_id: str,
    arm_name: str,  # DirectDoc | OriginalSkill | R33EnhancedSkill
    public_instruction_text: str,
    skills_dir: Optional[pathlib.Path] = None,
    directdoc_source_text: Optional[str] = None,
    supply_mode: str = "controlled-skill-provision-v1",  # controlled-skill-provision-v1 | autonomous-skill-use-v1 | directdoc-v2
    autonomous_select_ids: Optional[List[str]] = None,
    trace_needles: List[Dict[str, Any]] = (),
    override_request_model: Optional[str] = None,
    override_response_model: Optional[str] = None,
) -> Dict[str, Any]:
    """Run REAL protocol-driven request builder & local MockTransport across ALL 3 arms (ZERO network!).

    Strictly separates expected_request_model (outgoing wire request) from expected_response_model
    (incoming wire response snapshot), and explicitly records token_counter_backend.
    """
    from downstream_eval.integration.request_budget import Ledger, MeteredTransport
    from downstream_eval.integration.skill_use import SkillUseGuard, SkillUseTransport
    from downstream_eval.sgb.controlled_provision import ProvisionGuard
    from downstream_eval.sgb.corrected_skill.guard import digest as guard_digest
    from test_skill_use import FakeActor

    exec_ctrl = protocol["execution_control"]
    b_cfg = protocol["budget"]
    budget = {
        "max_requests": int(b_cfg["max_http_attempts_per_trial_including_retries"]),
        "max_completion_tokens_per_request": int(b_cfg["max_completion_tokens_per_request"]),
        "max_input_tokens_per_request": int(b_cfg["max_input_tokens_per_request"]),
        "max_input_tokens_total": int(b_cfg["max_input_tokens_total_per_trial"]),
        "num_retries": int(b_cfg["num_retries"]),
        "request_timeout_sec": int(b_cfg["request_timeout_sec"]),
    }
    endpoint = exec_ctrl["endpoint"]
    expected_req_model = exec_ctrl.get("expected_request_model") or exec_ctrl["expected_response_model"]
    expected_resp_model = exec_ctrl["expected_response_model"]
    wire_req_model = override_request_model if override_request_model is not None else expected_req_model
    mock_resp_model = override_response_model if override_response_model is not None else expected_resp_model
    wire_params = {
        "model": wire_req_model,
        "temperature": exec_ctrl["temperature"],
        "reasoning_effort": exec_ctrl["reasoning_effort"],
        "max_completion_tokens": budget["max_completion_tokens_per_request"],
    }

    events: List[Dict[str, Any]] = []
    captured_requests: List[Dict[str, Any]] = []

    files, meta, hashes = {}, {}, {}
    if arm_name != "DirectDoc":
        assert skills_dir is not None
        files, meta = _load_existing_skillbank(skills_dir)
        hashes = {rel: guard_digest(raw) for rel, raw in files.items()}

    async def _run() -> Dict[str, Any]:
        with tempfile.TemporaryDirectory() as td:
            tdir = pathlib.Path(td)
            trial_id = f"dryrun-{task_id}-{arm_name}"
            policy = {
                "scope": f"OFFLINE-DRYRUN/{protocol['protocol_id']}/{task_id}/{arm_name}",
                "order": [arm_name],
                "files": {},
                "budget": budget,
                "per_trial_limit": budget["max_requests"],
                "global_limit": budget["max_requests"],
                "endpoint": endpoint,
                "expected_request_model": expected_req_model,
                "expected_response_model": expected_resp_model,
                "strict_response_model_check": True,
                "trials": {arm_name: trial_id},
            }
            ledger = Ledger.create(tdir / "ledger.sqlite3", policy)
            lease = ledger.begin(arm_name, trial_id)
            ledger.attach(arm_name, trial_id, lease)

            if arm_name == "DirectDoc":
                assert directdoc_source_text is not None
                history = [
                    {"role": "user", "content": public_instruction_text + "\n\n# Reference Source Document\n\n" + directdoc_source_text}
                ]

                def fake_dd(request: httpx.Request) -> httpx.Response:
                    raw_b = request.content
                    pl = json.loads(raw_b.decode("utf-8"))
                    toks, backend = _count_messages_with_backend(pl.get("messages", []))
                    captured_requests.append({
                        "request_number": len(captured_requests) + 1,
                        "bytes": len(raw_b),
                        "sha256": hashlib.sha256(raw_b).hexdigest(),
                        "wire_request_model": pl.get("model"),
                        "wire_response_model": mock_resp_model,
                        "measured_tokens": toks,
                        "token_counter_backend": backend,
                        "messages": pl.get("messages", []),
                    })
                    content = json.dumps({"analysis": "dry-run DirectDoc", "plan": "done", "commands": [], "task_complete": True})
                    return httpx.Response(
                        200,
                        json={
                            "id": "dryrun-dd-1", "object": "chat.completion", "created": 0, "model": mock_resp_model,
                            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": toks, "completion_tokens": 25, "total_tokens": toks + 25},
                        },
                    )

                transport = MeteredTransport(ledger, arm_name, trial_id, lease, inner=httpx.MockTransport(fake_dd))
                transport.start_request(f"{trial_id}/request/1")
                transport.input_estimate = _tiktoken_count_messages(history) + 256
                async with httpx.AsyncClient(transport=transport) as client:
                    r1 = await client.post(endpoint, json={**wire_params, "messages": history})
                    assert r1.status_code == 200
                    tok1 = captured_requests[-1]["measured_tokens"]
                    ledger.response(transport.last_number, SimpleNamespace(prompt_tokens=tok1, cache_tokens=0, completion_tokens=25))
                ledger.finish(arm_name, trial_id, lease, {"infra_ok": True, "task_success": True, "skill_read": False})
                return {
                    "supply_mode": "directdoc-v2",
                    "selected_skills": [],
                    "unselected_skills": [],
                    "read_skills": [],
                    "ledger_attempts": len(ledger.snapshot()["attempts"]),
                    "requests": captured_requests,
                }

            # --- Skill Arms: EITHER controlled-skill-provision-v1 (ProvisionGuard, production pilot_driver mode)
            # OR autonomous-skill-use-v1 (SkillUseGuard with explicit omission tracking) ---
            if supply_mode == "controlled-skill-provision-v1":
                guard = ProvisionGuard(
                    {"experiment_id": f"dryrun-{protocol['protocol_id']}", "trial_id": trial_id, "snapshot_id": "dryrun-snap"},
                    files, meta, hashes,
                    event=lambda k, **kw: events.append({"kind": k, **kw}),
                    authorize=lambda *a, **kw: None,
                )
                prov_prompt = guard.instruction()  # Delivers ALL skills deterministically in Turn 1!
                history = [{"role": "user", "content": public_instruction_text + "\n\n" + prov_prompt}]

                def fake_prov(request: httpx.Request) -> httpx.Response:
                    raw_b = request.content
                    pl = json.loads(raw_b.decode("utf-8"))
                    toks, backend = _count_messages_with_backend(pl.get("messages", []))
                    captured_requests.append({
                        "request_number": len(captured_requests) + 1,
                        "bytes": len(raw_b),
                        "sha256": hashlib.sha256(raw_b).hexdigest(),
                        "wire_request_model": pl.get("model"),
                        "wire_response_model": mock_resp_model,
                        "measured_tokens": toks,
                        "token_counter_backend": backend,
                        "messages": pl.get("messages", []),
                    })
                    content = json.dumps({
                        "analysis": "dry-run ProvisionGuard",
                        "plan": "done",
                        "commands": [{"keystrokes": "echo dryrun\n", "duration": 0.1}],
                        "task_complete": True,
                    })
                    return httpx.Response(
                        200,
                        json={
                            "id": "dryrun-prov-1", "object": "chat.completion", "created": 0, "model": mock_resp_model,
                            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                            "usage": {"prompt_tokens": toks, "completion_tokens": 25, "total_tokens": toks + 25},
                        },
                    )

                transport = SkillUseTransport(
                    ledger, arm_name, trial_id, lease,
                    guard=guard, count_tokens=_tiktoken_count_messages,
                    inner=httpx.MockTransport(fake_prov),
                )
                async with httpx.AsyncClient(transport=transport) as client:
                    r1 = await client.post(endpoint, json={**wire_params, "messages": history})
                    assert r1.status_code == 200
                    msg1 = json.loads(r1.text)["choices"][0]["message"]["content"]
                    guard.check_native_response(msg1)
                    tok1 = captured_requests[-1]["measured_tokens"]
                    ledger.response(transport.last_number, SimpleNamespace(prompt_tokens=tok1, cache_tokens=0, completion_tokens=25))
                ledger.finish(arm_name, trial_id, lease, {"infra_ok": True, "task_success": True, "skill_read": True})
                return {
                    "supply_mode": "controlled-skill-provision-v1",
                    "selected_skills": sorted(meta.keys()),
                    "unselected_skills": [],
                    "read_skills": sorted(meta.keys()),
                    "ledger_attempts": len(ledger.snapshot()["attempts"]),
                    "requests": captured_requests,
                }

            # Autonomous selection mode (records omitted/unread skills transparently!)
            guard = SkillUseGuard(
                {"experiment_id": f"dryrun-auto-{protocol['protocol_id']}", "trial_id": trial_id, "snapshot_id": "dryrun-snap"},
                files, meta, hashes,
                event=lambda k, **kw: events.append({"kind": k, **kw}),
                authorize=lambda *a, **kw: None,
            )
            actor = FakeActor(guard, files, lambda k, **kw: events.append({"kind": k, **kw}))
            entries = [
                f"<skill><name>{escape(m['name'])}</name><description>{escape(m['description'])}</description>"
                f"<location>/harbor/skills/{sid}/SKILL.md</location></skill>"
                for sid, m in sorted(meta.items())
            ]
            index_xml = guard.set_index("<available_skills>" + "".join(entries) + "</available_skills>")
            history = [{"role": "user", "content": public_instruction_text + "\n\n" + guard.instruction() + "\n" + index_xml}]
            valid_sel = [sid for sid in (autonomous_select_ids if autonomous_select_ids is not None else sorted(meta)) if sid in meta]
            unselected = [sid for sid in sorted(meta) if sid not in valid_sel]
            turn = {"n": 0}

            def fake_auto(request: httpx.Request) -> httpx.Response:
                raw_b = request.content
                pl = json.loads(raw_b.decode("utf-8"))
                toks, backend = _count_messages_with_backend(pl.get("messages", []))
                captured_requests.append({
                    "request_number": len(captured_requests) + 1,
                    "bytes": len(raw_b),
                    "sha256": hashlib.sha256(raw_b).hexdigest(),
                    "wire_request_model": pl.get("model"),
                    "wire_response_model": mock_resp_model,
                    "measured_tokens": toks,
                    "token_counter_backend": backend,
                    "messages": pl.get("messages", []),
                })
                turn["n"] += 1
                if turn["n"] == 1:
                    sel_obj = {
                        "trial_id": trial_id,
                        "select": {sid: "Selected in autonomous dry-run" for sid in valid_sel},
                        "skip_remaining": "Not selected by autonomous agent simulation" if unselected else None,
                    }
                    content = json.dumps({
                        "analysis": "autonomous select", "plan": "read selected only",
                        "commands": [{"keystrokes": "skill-use-v1 " + json.dumps(sel_obj) + "\n", "duration": 0.2}],
                        "task_complete": False,
                    })
                else:
                    content = json.dumps({
                        "analysis": "done", "plan": "done",
                        "commands": [{"keystrokes": "echo dryrun\n", "duration": 0.1}],
                        "task_complete": True,
                    })
                return httpx.Response(
                    200,
                    json={
                        "id": f"dryrun-auto-{turn['n']}", "object": "chat.completion", "created": 0, "model": mock_resp_model,
                        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": toks, "completion_tokens": 25, "total_tokens": toks + 25},
                    },
                )

            transport = SkillUseTransport(
                ledger, arm_name, trial_id, lease,
                guard=guard, count_tokens=_tiktoken_count_messages,
                inner=httpx.MockTransport(fake_auto),
            )
            async with httpx.AsyncClient(transport=transport) as client:
                r1 = await client.post(endpoint, json={**wire_params, "messages": history})
                msg1 = json.loads(r1.text)["choices"][0]["message"]["content"]
                guard.check_native_response(msg1)
                ledger.response(transport.last_number, SimpleNamespace(prompt_tokens=captured_requests[-1]["measured_tokens"], cache_tokens=0, completion_tokens=25))
                history.append({"role": "assistant", "content": msg1})
                cmd1 = json.loads(msg1)["commands"][0]["keystrokes"]
                _, obs1 = await actor._execute_commands([SimpleNamespace(keystrokes=cmd1, duration_sec=0.2)], None)
                history.append({"role": "user", "content": obs1})
                r2 = await client.post(endpoint, json={**wire_params, "messages": history})
                msg2 = json.loads(r2.text)["choices"][0]["message"]["content"]
                guard.check_native_response(msg2)
                ledger.response(transport.last_number, SimpleNamespace(prompt_tokens=captured_requests[-1]["measured_tokens"], cache_tokens=0, completion_tokens=25))
            ledger.finish(arm_name, trial_id, lease, {"infra_ok": True, "task_success": True, "skill_read": bool(valid_sel)})
            return {
                "supply_mode": "autonomous-skill-use-v1",
                "selected_skills": valid_sel,
                "unselected_skills": unselected,
                "read_skills": valid_sel,
                "ledger_attempts": len(ledger.snapshot()["attempts"]),
                "requests": captured_requests,
            }

    info = asyncio.run(_run())
    last_req = info["requests"][-1]
    msgs = last_req["messages"]
    traces = []
    for nd in trace_needles:
        needle = nd["needle"]
        wire_loc = ""
        deliv_sha = ""
        for m_idx, msg in enumerate(msgs):
            content = str(msg.get("content") or "")
            pos = content.find(needle)
            if pos != -1:
                wire_loc = f"req#{last_req['request_number']}:messages[{m_idx}]:char{pos}"
                deliv_sha = sha256_text(content[pos:pos + len(needle)])
                break
        traces.append({
            "task_id": task_id,
            "arm": arm_name,
            "supply_mode": info["supply_mode"],
            "check_name": nd["name"],
            "needle": needle[:100],
            "expected_sha256": sha256_text(needle)[:16],
            "final_request_location": wire_loc or "ABSENT_IN_WIRE_REQUEST",
            "delivered_sha256": deliv_sha[:16],
            "delivered_exact": bool(wire_loc),
            "truncated": False,
        })

    return {
        "synthetic_offline_dry_run": True,
        "real_agent_or_oracle": False,
        "protocol_id": protocol["protocol_id"],
        "budget_max_requests": budget["max_requests"],
        "budget_max_input_tokens_total": budget["max_input_tokens_total"],
        "task_id": task_id,
        "arm": arm_name,
        "supply_mode": info["supply_mode"],
        "public_instruction_sha256": sha256_text(public_instruction_text),
        "skillbank_count": len(files),
        "selected_skill_count": len(info["selected_skills"]),
        "unselected_skill_count": len(info["unselected_skills"]),
        "unselected_skills": info["unselected_skills"],
        "final_request_number": last_req["request_number"],
        "final_request_bytes": last_req["bytes"],
        "final_request_tokens": last_req["measured_tokens"],
        "final_request_tiktoken_o200k": last_req["measured_tokens"] if last_req["token_counter_backend"] == "tiktoken:o200k_base" else None,
        "token_counter_backend": last_req["token_counter_backend"],
        "wire_request_model": last_req["wire_request_model"],
        "wire_response_model": last_req["wire_response_model"],
        "final_request_sha256": last_req["sha256"],
        "ledger_attempts": info["ledger_attempts"],
        "traces": traces,
    }
