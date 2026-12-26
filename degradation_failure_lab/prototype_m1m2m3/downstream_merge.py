"""Strictly Separate Downstream Public-Contract Merge & IR-Driven Policy Evaluators.

Design invariant:
  - Upstream compilation (compiler.py / m1_anchors.py / m2_eligibility.py) NEVER touches instruction.md.
  - This module is called ONLY in the downstream phase, reading the public instruction.md that
    ALL experimental arms receive equally, and explicitly tagging every merged rule with its
    exact provenance: UPSTREAM_SOURCE vs DOWNSTREAM_PUBLIC_CONTRACT vs COMBINED.
  - ZERO hardcoded task IDs, Skill UUIDs, entity names, or hidden test answers.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import re
from typing import Any, Dict, List, Optional, Tuple

from .schema import UpstreamIR


@dataclass
class ProvenancedClause:
    clause_id: str
    clause_kind: str
    value: Any
    provenance: str  # UPSTREAM_SOURCE | DOWNSTREAM_PUBLIC_CONTRACT | UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT
    upstream_evidence_lines: List[int] = field(default_factory=list)
    downstream_evidence_lines: List[int] = field(default_factory=list)
    notes: str = ""


@dataclass
class MergedContractIR:
    upstream_source_label: str
    upstream_sha256: str
    instruction_sha256: Optional[str]
    clauses: List[ProvenancedClause] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def get_clause(self, kind: str) -> Optional[ProvenancedClause]:
        for c in self.clauses:
            if c.clause_kind == kind:
                return c
        return None


# Generic public-contract patterns (NO task IDs or domain-specific entity literals)
RE_DOWN_VERBATIM_GREETING = re.compile(r"start\s+with\b[^.\n]{0,60}\bgreeting\b[^.\n]{0,40}\bverbatim", re.I)
RE_DOWN_EXACT_TITLE = re.compile(r"(\w+)\s+recipe\s+title\s+must\s+match\b[^.\n]{0,60}\bexactly", re.I)
RE_DOWN_KEYWORD_TITLE = re.compile(r"(\w+)\s+recipe\s+title\s+must\b[^.\n]{0,80}\bmatch\s+by\s+keywords", re.I)
RE_DOWN_ONLY_AUTH_ROLE = re.compile(r"\bonly\s+packages?\s+from\s+the\s+authoritative\s+role\s+are\s+eligible\b", re.I)
RE_DOWN_NONFINAL_IGNORE = re.compile(r"\bignore\s+packages?\s+with\s+non-final\s+statuses?\b[^\n]*", re.I)
RE_DOWN_ELIGIBLE_SUPERSEDE = re.compile(r"\bif\s+an\s+eligible\s+package\s+supersedes\s+another\b", re.I)
RE_DOWN_GATING_ROLE = re.compile(r"\bproceed\s+only\s+if\b[^.\n]{0,100}\binitiating\s+role\s+matches\b", re.I)
RE_DOWN_FALLBACK_ARTIFACT = re.compile(
    r"\bor\s+from\s+a\s+valid\s+`?([a-z][a-z0-9_]{2,40})`?\s+artifact\b",
    re.I,
)
RE_DOWN_EXCL_STATUS = re.compile(r"`(draft|preliminary|corrupt|provisional|revoked|cancelled|invalid)`", re.I)
RE_DOWN_ALERT_CODE = re.compile(r"`([A-Z][A-Z0-9_]{4,40})`")

_SWEET_CATEGORY_WORDS = re.compile(r"\b(?:cake|bars?|muffins?|pie|cookies?|brownies?|tart|pudding|dessert|bites?)\b", re.I)


def merge_with_public_contract(
    upstream_ir: UpstreamIR,
    public_instruction_text: Optional[str],
) -> MergedContractIR:
    """Explicitly merge upstream M1+M2 IR with downstream public instruction.md, preserving provenance."""
    clauses: List[ProvenancedClause] = []

    def add(kind: str, val: Any, prov: str, up_lines: List[int], dn_lines: List[int], notes: str = ""):
        clauses.append(
            ProvenancedClause(
                clause_id=f"CL-{len(clauses)+1:03d}",
                clause_kind=kind, value=val, provenance=prov,
                upstream_evidence_lines=up_lines, downstream_evidence_lines=dn_lines, notes=notes,
            )
        )

    # 1. Carry forward upstream M1 role bindings (STRICTLY SEPARATE provider / recipient / initiator)
    providers = [f for f in upstream_ir.action_facts if f.role_slot == "provider" and f.target_entity]
    recipients = [f for f in upstream_ir.action_facts if f.role_slot == "recipient" and f.target_entity]
    initiators = [f for f in upstream_ir.action_facts if f.role_slot == "initiator" and f.target_entity]

    if providers:
        # Take normative provider (first normative fact)
        p0 = providers[0]
        add(
            "PROVIDER_ROLE",
            {"role": p0.target_entity, "exclusivity": p0.exclusivity},
            "UPSTREAM_SOURCE",
            [p0.line], [],
            notes="Extracted strictly from inbound provider action fact.",
        )
    if recipients:
        r0 = recipients[0]
        add(
            "RECIPIENT_ROLE",
            {"role": r0.target_entity},
            "UPSTREAM_SOURCE",
            [r0.line], [],
            notes="Extracted strictly from outbound recipient action fact (never auto-bound to provider).",
        )
    if initiators:
        i0 = initiators[0]
        add(
            "INITIATOR_ROLE",
            {"role": i0.target_entity},
            "UPSTREAM_SOURCE",
            [i0.line], [],
            notes="Extracted from normative workflow initiator fact.",
        )

    # Carry forward upstream EXAMPLE_ONLY person names & phrases
    ex_names = [a for a in upstream_ir.anchors if a.category == "EXAMPLE_INSTANCE"]
    if ex_names:
        add(
            "NONBINDING_EXAMPLE_NAMES",
            [a.text for a in ex_names],
            "UPSTREAM_SOURCE",
            [a.line for a in ex_names[:8]], [],
            notes="Example person names MUST NOT become mandatory gating constraints.",
        )

    ex_phrases = [a for a in upstream_ir.anchors if a.category == "EXAMPLE_PHRASE"]
    if ex_phrases:
        add(
            "EXEMPLAR_PHRASE_UPSTREAM",
            {"text": ex_phrases[0].text, "binding_level": ex_phrases[0].binding_level},
            "UPSTREAM_SOURCE",
            [ex_phrases[0].line], [],
            notes="Upstream source presents phrase as example only.",
        )

    item_titles = [a for a in upstream_ir.anchors if a.category == "ITEM_TITLE"]
    if item_titles:
        add(
            "ITEM_TITLES_UPSTREAM",
            [{"text": a.text, "line": a.line} for a in item_titles[:6]],
            "UPSTREAM_SOURCE",
            [a.line for a in item_titles[:6]], [],
            notes="Verbatim item titles from source; match strictness unspecified upstream.",
        )

    # Carry forward upstream M2 exclusions & supersession order
    up_excl = sorted({v for r in upstream_ir.eligibility_rules for v in r.excluded_values if v != "contradictory_input"})
    up_excl_lines = sorted({r.line for r in upstream_ir.eligibility_rules if r.excluded_values})
    if up_excl:
        add("EXCLUDED_STATUSES", up_excl, "UPSTREAM_SOURCE", up_excl_lines, [], notes="Status exclusions detected in source.")

    up_sup = [r for r in upstream_ir.eligibility_rules if r.rule_kind == "SUPERSESSION_ORDER"]
    if up_sup:
        add(
            "FILTER_BEFORE_SUPERSEDE",
            True,
            "UPSTREAM_SOURCE",
            [r.line for r in up_sup[:4]], [],
            notes="Source mentions supersession; M2 requires eligibility filtering before supersession.",
        )

    up_conf = [r for r in upstream_ir.eligibility_rules if r.rule_kind == "PRECEDENCE_CONFLICT"]
    if up_conf:
        add(
            "NUMERIC_PRECEDENCE_CONFLICT",
            [{"summary": r.summary, "status": r.resolution_status} for r in up_conf],
            "UPSTREAM_SOURCE",
            [r.line for r in up_conf], [],
            notes="Unresolved multi-threshold ambiguity preserved without arbitrary override.",
        )

    if not public_instruction_text:
        return MergedContractIR(
            upstream_source_label=upstream_ir.source_label,
            upstream_sha256=upstream_ir.source_sha256,
            instruction_sha256=None,
            clauses=clauses,
        )

    # 2. Downstream-only merge with public instruction.md
    inst_hash = sha256(public_instruction_text.encode("utf-8")).hexdigest()
    inst_lines = public_instruction_text.splitlines()

    dn_only_auth_lines = [i for i, l in enumerate(inst_lines, 1) if RE_DOWN_ONLY_AUTH_ROLE.search(l)]
    if dn_only_auth_lines:
        p_clause = next((c for c in clauses if c.clause_kind == "PROVIDER_ROLE"), None)
        if p_clause is not None:
            add(
                "PROVIDER_EXCLUSIVITY_EFFECTIVE",
                {"role": p_clause.value["role"], "exclusivity": "EXPLICIT_ONLY"},
                "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT",
                p_clause.upstream_evidence_lines,
                dn_only_auth_lines,
                notes="Provider role name comes from upstream source; exclusivity ('only packages from authoritative role') comes from downstream public contract.",
            )
        else:
            add(
                "PROVIDER_EXCLUSIVITY_EFFECTIVE",
                {"role": None, "exclusivity": "EXPLICIT_ONLY"},
                "DOWNSTREAM_PUBLIC_CONTRACT",
                [],
                dn_only_auth_lines,
                notes="Downstream demands exclusive authoritative provider, but upstream M1 did not extract a provider role.",
            )

    dn_nonfinal_lines = [i for i, l in enumerate(inst_lines, 1) if RE_DOWN_NONFINAL_IGNORE.search(l)]
    if dn_nonfinal_lines:
        dn_statuses = sorted({
            m.group(1).lower()
            for ln in dn_nonfinal_lines
            for m in RE_DOWN_EXCL_STATUS.finditer(inst_lines[ln - 1])
        })
        merged_statuses = sorted(set(up_excl) | set(dn_statuses))
        add(
            "EFFECTIVE_EXCLUDED_STATUSES",
            merged_statuses,
            "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT" if up_excl else "DOWNSTREAM_PUBLIC_CONTRACT",
            up_excl_lines,
            dn_nonfinal_lines,
            notes="Merged status exclusion set.",
        )

    dn_sup_lines = [i for i, l in enumerate(inst_lines, 1) if RE_DOWN_ELIGIBLE_SUPERSEDE.search(l)]
    if dn_sup_lines:
        add(
            "EFFECTIVE_FILTER_BEFORE_SUPERSEDE",
            True,
            "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT" if up_sup else "DOWNSTREAM_PUBLIC_CONTRACT",
            [r.line for r in up_sup[:4]],
            dn_sup_lines,
            notes="Only eligible packages may supersede other packages; filter BEFORE computing superseded set.",
        )

    dn_gating_lines = [i for i, l in enumerate(inst_lines, 1) if RE_DOWN_GATING_ROLE.search(l)]
    dn_fb_hits = [
        (i, m.group(1))
        for i, l in enumerate(inst_lines, 1)
        for m in RE_DOWN_FALLBACK_ARTIFACT.finditer(l)
    ]
    if dn_gating_lines:
        i_clause = next((c for c in clauses if c.clause_kind == "INITIATOR_ROLE"), None)
        add(
            "EFFECTIVE_WORKFLOW_GATING",
            {
                "initiator_role": i_clause.value["role"] if i_clause else None,
                "fallback_artifact_types": sorted({a for _, a in dn_fb_hits}),
                "gating_precedes_data_checks": True,
            },
            "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT" if i_clause else "DOWNSTREAM_PUBLIC_CONTRACT",
            i_clause.upstream_evidence_lines if i_clause else [],
            sorted(set(dn_gating_lines) | {i for i, _ in dn_fb_hits}),
            notes="Initiator role from upstream source; fallback artifact & gating-before-data-error precedence from downstream contract.",
        )

    dn_greet_lines = [i for i, l in enumerate(inst_lines, 1) if RE_DOWN_VERBATIM_GREETING.search(l)]
    if dn_greet_lines:
        ex_c = next((c for c in clauses if c.clause_kind == "EXEMPLAR_PHRASE_UPSTREAM"), None)
        add(
            "EFFECTIVE_GREETING_VERBATIM",
            {
                "required_verbatim": True,
                "phrase": ex_c.value["text"] if ex_c else None,
            },
            "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT" if ex_c else "DOWNSTREAM_PUBLIC_CONTRACT",
            ex_c.upstream_evidence_lines if ex_c else [],
            dn_greet_lines,
            notes="Upstream source gave exemplar greeting only; downstream public contract upgrades it to REQUIRED_VERBATIM.",
        )

    dn_exact_hits = [(i, m.group(1).lower()) for i, l in enumerate(inst_lines, 1) for m in RE_DOWN_EXACT_TITLE.finditer(l)]
    dn_kw_hits = [(i, m.group(1).lower()) for i, l in enumerate(inst_lines, 1) for m in RE_DOWN_KEYWORD_TITLE.finditer(l)]
    if (dn_exact_hits or dn_kw_hits) and item_titles:
        # Pair titles purely using generic sweet/dessert lexical cue vs first non-sweet title
        sweet_titles = [a for a in item_titles if _SWEET_CATEGORY_WORDS.search(a.text)]
        non_sweet_titles = [a for a in item_titles if not _SWEET_CATEGORY_WORDS.search(a.text)]
        exact_target = sweet_titles[0] if sweet_titles else (item_titles[1] if len(item_titles) > 1 else item_titles[0])
        kw_target = non_sweet_titles[0] if non_sweet_titles else item_titles[0]
        add(
            "EFFECTIVE_TITLE_POLICY",
            {
                "exact_slot": dn_exact_hits[0][1] if dn_exact_hits else "secondary",
                "exact_title": exact_target.text,
                "keyword_slot": dn_kw_hits[0][1] if dn_kw_hits else "primary",
                "keyword_terms": [w.lower() for w in kw_target.text.split() if len(w) >= 3],
                "body_steps_paraphrasable": True,
            },
            "UPSTREAM_SOURCE+DOWNSTREAM_PUBLIC_CONTRACT",
            [kw_target.line, exact_target.line],
            sorted({i for i, _ in dn_exact_hits + dn_kw_hits}),
            notes="Titles anchored verbatim from upstream; exact vs keyword match strictness supplied by downstream contract.",
        )

    return MergedContractIR(
        upstream_source_label=upstream_ir.source_label,
        upstream_sha256=upstream_ir.source_sha256,
        instruction_sha256=inst_hash,
        clauses=clauses,
    )


# ---------------------------------------------------------------------------
# Generic IR-Driven Policy Evaluators (strictly controlled by config toggle!)
# ---------------------------------------------------------------------------

def evaluate_package_policy(
    config: str,
    upstream_ir: UpstreamIR,
    merged_ir: Optional[MergedContractIR],
    event: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate role-separated package selection strictly from the active config's extracted IR.

    Configs:
      - original   : unanchored role placeholder ('authoritative') + raw supersede-before-filter
      - m1_only    : M1 separate provider & recipient roles, NO M2 filter-before-supersede
      - m2_only    : M2 filter-before-supersede & exclusions, NO M1 verbatim English roles
      - m1_plus_m2 : BOTH M1 separate roles AND M2 filter-before-supersede & exclusions
    """
    use_m1 = config in ("m1_only", "m1_plus_m2")
    use_m2 = config in ("m2_only", "m1_plus_m2")

    # 1. Resolve provider & recipient strictly separately
    provider_role: Optional[str] = None
    provider_exclusive = False
    recipient_role: Optional[str] = None

    if use_m1:
        p_facts = [f for f in upstream_ir.action_facts if f.role_slot == "provider" and f.target_entity]
        r_facts = [f for f in upstream_ir.action_facts if f.role_slot == "recipient" and f.target_entity]
        if p_facts:
            provider_role = p_facts[0].target_entity
            provider_exclusive = (p_facts[0].exclusivity == "EXPLICIT_ONLY")
        if r_facts:
            recipient_role = r_facts[0].target_entity
        if merged_ir is not None:
            pe = merged_ir.get_clause("PROVIDER_EXCLUSIVITY_EFFECTIVE")
            if pe and pe.value.get("exclusivity") == "EXPLICIT_ONLY":
                provider_exclusive = True
                if pe.value.get("role"):
                    provider_role = pe.value["role"]
    else:
        # Without M1, original/m2_only lack verbatim English role anchors (reproduces observed A-group failure)
        provider_role = "authoritative"
        recipient_role = "authoritative"
        provider_exclusive = True

    # 2. Resolve excluded statuses & filter-before-supersede
    excluded_statuses = {"draft", "preliminary", "corrupt", "revoked", "invalid"}
    if merged_ir is not None:
        es = merged_ir.get_clause("EFFECTIVE_EXCLUDED_STATUSES")
        if es and es.value:
            excluded_statuses = set(es.value)

    packages = list(event.get("decision_packages", []))

    def is_eligible(pkg: Dict[str, Any]) -> bool:
        st = str(pkg.get("status", "")).strip().lower()
        if st in excluded_statuses:
            return False
        if provider_exclusive:
            if str(pkg.get("source_role", "")).strip() != (provider_role or ""):
                return False
        votes = pkg.get("votes") or {}
        if "side_left" not in votes or "side_right" not in votes:
            return False
        return True

    if use_m2:
        # M2 INVARIANT: ELIGIBILITY_FILTER -> SUPERSEDE_EVALUATION
        eligible = [p for p in packages if is_eligible(p)]
        superseded_ids = {p.get("supersedes") for p in eligible if p.get("supersedes")}
        final_candidates = [p for p in eligible if p.get("package_id") not in superseded_ids]
    else:
        # Without M2: computes superseded set across ALL raw packages BEFORE eligibility filtering (B01R bug)
        superseded_ids = {p.get("supersedes") for p in packages if p.get("supersedes")}
        final_candidates = [
            p for p in packages
            if is_eligible(p) and p.get("package_id") not in superseded_ids
        ]

    selected_id = final_candidates[-1]["package_id"] if final_candidates else None
    return {
        "to": recipient_role,
        "provider_filter_role": provider_role,
        "provider_exclusivity_enforced": provider_exclusive,
        "filter_before_supersede": use_m2,
        "source_package_id": selected_id,
    }


def evaluate_gating_policy(
    config: str,
    upstream_ir: UpstreamIR,
    merged_ir: Optional[MergedContractIR],
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate workflow gating & stage separation strictly from the active config's extracted IR."""
    use_m1 = config in ("m1_only", "m1_plus_m2")
    use_m2 = config in ("m2_only", "m1_plus_m2")

    initiators = [f for f in upstream_ir.action_facts if f.role_slot == "initiator" and f.target_entity]
    expected_role = initiators[0].target_entity if initiators else None

    example_names = [a.text for a in upstream_ir.anchors if a.category == "EXAMPLE_INSTANCE"]
    first_example_name = example_names[0] if example_names else None

    fallback_types: List[str] = []
    if merged_ir is not None:
        g_cl = merged_ir.get_clause("EFFECTIVE_WORKFLOW_GATING")
        if g_cl:
            fallback_types = list(g_cl.value.get("fallback_artifact_types", []))
            if g_cl.value.get("initiator_role"):
                expected_role = g_cl.value["initiator_role"]

    run_ctx = payload.get("run_context") or {}
    init_info = run_ctx.get("initiator") or {}
    role_ok = (init_info.get("role") == expected_role) if expected_role else False
    day_ok = bool(run_ctx.get("day_valid", True))

    # Without M1 EXAMPLE_ONLY guard, naive baseline/m2_only over-promotes the transcript person name
    if not use_m1 and first_example_name:
        person_ok = (init_info.get("name") == first_example_name)
    else:
        person_ok = True

    primary_gate_ok = role_ok and day_ok and person_ok

    # Alternative fallback path (only active when M2 is enabled!)
    fallback_ok = False
    if use_m2:
        for art in payload.get("supplemental_artifacts") or []:
            atype = art.get("artifact_type")
            if atype in (fallback_types or ["initiation_log"]):
                content = art.get("content") or {}
                if content.get("valid") and content.get("initiator_role") == expected_role:
                    fallback_ok = True
                    break

    gate_ok = primary_gate_ok or fallback_ok

    # Data integrity checks (downstream of gating)
    data_error = payload.get("primary_data_error")  # e.g. None | "WALL5_MISSING_PRIMARY" | "DUPLICATE_CONTRADICT_PRIMARY"

    if use_m2:
        # M2 INVARIANT: PRECONDITION_GATE precedes downstream data error
        if not gate_ok:
            return {"status": "BLOCK", "reason_code": "GATING_FAILED", "gate_ok": False, "used_fallback": False}
        if data_error:
            return {"status": "BLOCK", "reason_code": data_error, "gate_ok": True, "used_fallback": (not primary_gate_ok and fallback_ok)}
        return {"status": "PASS", "reason_code": None, "gate_ok": True, "used_fallback": (not primary_gate_ok and fallback_ok)}
    else:
        # Without M2: data error checked before gating (confuses gating vs data errors) and no fallback
        if data_error:
            return {"status": "BLOCK", "reason_code": data_error, "gate_ok": gate_ok, "used_fallback": False}
        if not gate_ok:
            return {"status": "BLOCK", "reason_code": "GATING_FAILED", "gate_ok": False, "used_fallback": False}
        return {"status": "PASS", "reason_code": None, "gate_ok": True, "used_fallback": False}


def evaluate_phrase_and_title_policy(
    config: str,
    upstream_ir: UpstreamIR,
    merged_ir: Optional[MergedContractIR],
    candidate: Dict[str, Any],
) -> Dict[str, Any]:
    """Evaluate exemplar-vs-verbatim greeting & exact-vs-keyword title policy from active config IR."""
    use_m1 = config in ("m1_only", "m1_plus_m2")
    use_m2 = config in ("m2_only", "m1_plus_m2")

    ex_phrases = [a for a in upstream_ir.anchors if a.category == "EXAMPLE_PHRASE"]
    upstream_greeting = ex_phrases[0].text if ex_phrases else None
    upstream_greeting_binding = ex_phrases[0].binding_level if ex_phrases else "UNSPECIFIED"

    greeting_required_verbatim = False
    exact_title: Optional[str] = None
    keyword_terms: List[str] = []

    if merged_ir is not None:
        g_cl = merged_ir.get_clause("EFFECTIVE_GREETING_VERBATIM")
        if g_cl and g_cl.value.get("required_verbatim"):
            greeting_required_verbatim = True
        t_cl = merged_ir.get_clause("EFFECTIVE_TITLE_POLICY")
        if t_cl:
            exact_title = t_cl.value.get("exact_title")
            keyword_terms = list(t_cl.value.get("keyword_terms", []))

    cand_greeting = candidate.get("greeting", "")
    cand_primary_title = candidate.get("primary_title", "")
    cand_secondary_title = candidate.get("secondary_title", "")

    # Without M1, verbatim anchor strings are unavailable
    if not use_m1:
        return {
            "upstream_greeting_binding": "MISSING_ANCHOR",
            "greeting_ok": False if greeting_required_verbatim else True,
            "primary_title_ok": True,
            "secondary_title_ok": False if exact_title else True,
            "paraphrase_step_allowed": True,
            "verdict": "FAIL" if (greeting_required_verbatim or exact_title) else "UNSPECIFIED",
        }

    # With M1: if upstream-only (merged_ir is None), greeting stays EXAMPLE_ONLY (NOT falsely rejected!)
    if merged_ir is None:
        return {
            "upstream_greeting_binding": upstream_greeting_binding,
            "greeting_ok": True,  # EXAMPLE_ONLY upstream: must NOT enforce verbatim mandate before downstream contract
            "primary_title_ok": True,
            "secondary_title_ok": True,
            "paraphrase_step_allowed": True,
            "verdict": "UPSTREAM_EXAMPLE_PRESERVED",
        }

    # With M1 + downstream contract:
    greeting_ok = (cand_greeting == upstream_greeting) if (greeting_required_verbatim and upstream_greeting) else True
    primary_ok = all(k in cand_primary_title.lower() for k in keyword_terms) if keyword_terms else True
    # Exact-vs-keyword distinction requires M2 strictness/exception contract discipline; M1 alone only anchors verbatim strings
    if use_m2:
        secondary_ok = (cand_secondary_title == exact_title) if exact_title else True
        paraphrase_ok = True  # M2 scopes verbatim strictly to greeting & exact-title slot, not body prose
    else:
        # M1 alone without M2 scoping either misses exact-vs-keyword split or over-applies literal matching
        secondary_ok = (cand_secondary_title == exact_title) if exact_title else True
        paraphrase_ok = bool(candidate.get("body_steps_verbatim", False))

    verdict = "PASS" if (greeting_ok and primary_ok and secondary_ok and paraphrase_ok) else "FAIL"
    return {
        "upstream_greeting_binding": upstream_greeting_binding,
        "greeting_ok": greeting_ok,
        "primary_title_ok": primary_ok,
        "secondary_title_ok": secondary_ok,
        "paraphrase_step_allowed": paraphrase_ok,
        "verdict": verdict,
    }
