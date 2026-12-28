"""Configurable Skill repair scope and 10-layer semantic/adversarial acceptance framework (AUD-008).

Supports scoped edits (body, description, examples, triggers, constraints) while strictly
forbidding unauthorized mutations of immutable identity fields (id/uuid, source_identity,
original_evidence, version, run_id). Description edits are tracked as a separate intervention
channel from body edits so retrieval-metadata changes are never conflated with body repairs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import re
from typing import Any

ALLOWED_REPAIR_SCOPES = frozenset(("body", "description", "examples", "triggers", "constraints"))
IMMUTABLE_FRONTMATTER_KEYS = frozenset((
    "id", "uuid", "skill_id", "source_identity", "source_sha256",
    "original_evidence", "version", "run_id", "generator_run_id",
))


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def split_frontmatter(raw: bytes) -> tuple[str, dict[str, str], list[str], str, str]:
    """Parse YAML frontmatter lines preserving order and exact newline convention."""
    text = raw.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    sep = newline + "---" + newline
    if not text.startswith("---" + newline) or sep not in text:
        raise ValueError("Invalid Skill frontmatter structure")
    header_raw, body = text[len("---" + newline):].split(sep, 1)
    header_lines = header_raw.split(newline)
    kv: dict[str, str] = {}
    for line in header_lines:
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", line)
        if m:
            kv[m.group(1)] = m.group(2).strip()
    return header_raw, kv, header_lines, body, newline


def _render_frontmatter(header_lines: list[str], body: str, newline: str) -> bytes:
    return ("---" + newline + newline.join(header_lines) + newline + "---" + newline + body).encode("utf-8")


@dataclass
class ScopedRepairSpec:
    allowed_scopes: frozenset[str] = field(default_factory=lambda: frozenset(("body",)))
    body_replacements: list[tuple[str, str]] = field(default_factory=list)
    description_replacement: tuple[str, str] | None = None
    allow_immutable_override: bool = False  # Must stay False unless explicitly authorized


def apply_scoped_repair(original: bytes, spec: ScopedRepairSpec) -> tuple[bytes, dict[str, Any]]:
    """Apply configured Skill repair while enforcing immutability & separating description vs body edits."""
    unknown_scopes = set(spec.allowed_scopes) - ALLOWED_REPAIR_SCOPES
    if unknown_scopes:
        raise ValueError(f"Unsupported repair scopes: {sorted(unknown_scopes)}")

    _, old_kv, header_lines, body, newline = split_frontmatter(original)
    new_header_lines = list(header_lines)
    interventions: list[str] = []

    if spec.description_replacement is not None:
        if "description" not in spec.allowed_scopes:
            raise ValueError("description modification is not permitted in allowed_scopes")
        old_desc, new_desc = spec.description_replacement
        if not old_desc or old_desc == new_desc:
            raise ValueError("description replacement must be non-empty and change text")
        matched_idx = [
            i for i, ln in enumerate(new_header_lines)
            if re.match(r"^description\s*:", ln) and old_desc in ln
        ]
        if len(matched_idx) != 1:
            raise ValueError("description patch must match exactly one description frontmatter line")
        idx = matched_idx[0]
        if new_header_lines[idx].count(old_desc) != 1:
            raise ValueError("description patch target must appear exactly once")
        new_header_lines[idx] = new_header_lines[idx].replace(old_desc, new_desc, 1)
        interventions.append("metadata_description")

    new_body = body
    if spec.body_replacements:
        body_scopes = spec.allowed_scopes & frozenset(("body", "examples", "triggers", "constraints"))
        if not body_scopes:
            raise ValueError("body/section modification is not permitted in allowed_scopes")
        for old, new in spec.body_replacements:
            if not old or old == new or new_body.count(old) != 1:
                raise ValueError("Body patch must match one exact Skill body range and change content")
            new_body = new_body.replace(old, new, 1)
        interventions.append("body_content")

    repaired = _render_frontmatter(new_header_lines, new_body, newline)
    _, new_kv, _, _, _ = split_frontmatter(repaired)

    if not spec.allow_immutable_override:
        for key in IMMUTABLE_FRONTMATTER_KEYS:
            if old_kv.get(key) != new_kv.get(key):
                raise ValueError(f"Immutable frontmatter field modified: {key}")

    if _sha256_bytes(repaired) == _sha256_bytes(original):
        raise ValueError("Repair produced zero byte changes")

    audit_record = {
        "original_sha256": _sha256_bytes(original),
        "repaired_sha256": _sha256_bytes(repaired),
        "allowed_scopes": sorted(spec.allowed_scopes),
        "intervention_channels": interventions,
        "description_modified": "metadata_description" in interventions,
        "body_modified": "body_content" in interventions,
        "immutable_fields_verified": {k: new_kv.get(k) for k in sorted(IMMUTABLE_FRONTMATTER_KEYS) if k in old_kv},
    }
    return repaired, audit_record


def _detect_internal_contradiction(text: str) -> list[str]:
    """Deterministic contradiction heuristic: detects explicit MUST/ALWAYS + FORBIDDEN/NEVER on same phrase."""
    findings: list[str] = []
    norm = re.sub(r"\s+", " ", text)
    # Pattern 1: explicit "MUST always X ... MUST strictly forbid X" or "always allow X ... forbid X"
    pos_matches = re.findall(
        r"(?i)\b(?:must\s+(?:always\s+)?allow|always\s+allow|required\s+to\s+allow|always\s+include|must\s+include)\s+([A-Za-z0-9_'\-\s]{1,40}?)(?=[.,;!\n]| and | or |$)",
        norm,
    )
    neg_matches = re.findall(
        r"(?i)\b(?:must\s+(?:strictly\s+)?forbid|strictly\s+forbid|never\s+allow|must\s+never\s+allow|prohibit|must\s+exclude|always\s+exclude)\s+([A-Za-z0-9_'\-\s]{1,40}?)(?=[.,;!\n]| and | or |$)",
        norm,
    )
    pos_norm = {p.strip().lower() for p in pos_matches if p.strip()}
    neg_norm = {n.strip().lower() for n in neg_matches if n.strip()}
    for overlap in sorted(pos_norm & neg_norm):
        findings.append(f"Direct allow/forbid contradiction on target {overlap!r}")
    return findings


def _extract_numeric_claims(text: str) -> list[tuple[str, str, float, str]]:
    """Extract simple '(subject_hint, op, value, unit)' numeric boundary statements for cross-skill checks."""
    out = []
    pat = re.compile(
        r"(?i)([A-Za-z_][A-Za-z0-9_\- ]{1,30}?)\s*(>=|<=|>|<|==|=)\s*(\d+(?:\.\d+)?)\s*(days?|hours?|nm|kg|g|ml|%|s|ms)?\b"
    )
    for m in pat.finditer(text):
        subj = re.sub(r"\s+", " ", m.group(1).strip().lower())
        op = m.group(2)
        val = float(m.group(3))
        unit = (m.group(4) or "").lower().rstrip("s")
        out.append((subj, op, val, unit))
    return out


def run_ten_layer_acceptance(
    *,
    original_bytes: bytes,
    repaired_bytes: bytes,
    source_text: str | None = None,
    source_sha256: str | None = None,
    expected_source_sha256: str | None = None,
    required_literals: list[str] | None = None,
    forbidden_literals: list[str] | None = None,
    required_numeric_rules: list[str] | None = None,
    required_conditions_or_exceptions: list[str] | None = None,
    required_precedence_rules: list[str] | None = None,
    peer_skills: dict[str, bytes] | None = None,
    positive_checks: list[dict[str, Any]] | None = None,
    negative_checks: list[dict[str, Any]] | None = None,
    wrong_version_mutations: list[tuple[str, str]] | None = None,
    preserved_correct_anchors: list[str] | None = None,
    semantic_verification_complete: bool = False,
) -> dict[str, Any]:
    """Execute the 10-layer Skill repair acceptance suite.

    Deterministic layers return PASS / FAIL / NOT_CONFIGURED.
    Non-deterministic semantic completeness returns REVIEW_REQUIRED or UNKNOWN unless backed
    by an explicit verified semantic review, never claiming semantic correctness from regex alone.
    """
    layers: dict[str, dict[str, Any]] = {}

    # Layer 1: File integrity & immutable fields
    l1_errors = []
    try:
        _, old_kv, _, old_body, _ = split_frontmatter(original_bytes)
        _, new_kv, _, new_body, _ = split_frontmatter(repaired_bytes)
        if _sha256_bytes(original_bytes) == _sha256_bytes(repaired_bytes):
            l1_errors.append("No byte change between original and repaired Skill")
        for key in IMMUTABLE_FRONTMATTER_KEYS:
            if old_kv.get(key) != new_kv.get(key):
                l1_errors.append(f"Immutable field changed: {key}")
    except Exception as exc:
        l1_errors.append(str(exc))
        new_body = ""
        new_kv = {}
    full_text = repaired_bytes.decode("utf-8", errors="replace")
    layers["1_file_integrity"] = {"status": "PASS" if not l1_errors else "FAIL", "errors": l1_errors}

    # Layer 2: Source evidence binding
    l2_errors = []
    if source_text is None:
        layers["2_source_evidence_binding"] = {"status": "UNKNOWN", "errors": ["No source_text provided"]}
    else:
        actual_src_sha = _sha256_bytes(source_text.encode("utf-8"))
        if expected_source_sha256 and actual_src_sha != expected_source_sha256:
            l2_errors.append("Source document SHA-256 mismatch")
        if source_sha256 and actual_src_sha != source_sha256:
            l2_errors.append("Recorded source_sha256 disagrees with source_text")
        # Check for obviously fabricated ALL_CAPS magic tokens introduced in diff that do not appear in source
        old_text = original_bytes.decode("utf-8", errors="replace")
        added_tokens = set(re.findall(r"\b[A-Z][A-Z0-9_]{5,}\b", full_text)) - set(re.findall(r"\b[A-Z][A-Z0-9_]{5,}\b", old_text))
        ungrounded = sorted(tok for tok in added_tokens if tok not in source_text)
        if ungrounded:
            l2_errors.append(f"Ungrounded new uppercase identifiers not found in source: {ungrounded}")
        layers["2_source_evidence_binding"] = {"status": "PASS" if not l2_errors else "FAIL", "errors": l2_errors}

    # Layer 3: Fixed literal constants
    l3_errors = []
    for lit in (required_literals or []):
        if lit not in full_text:
            l3_errors.append(f"Missing required verbatim literal: {lit!r}")
    for bad in (forbidden_literals or []):
        if bad in full_text:
            l3_errors.append(f"Forbidden/mistranslated literal still present: {bad!r}")
    if required_literals is None and forbidden_literals is None:
        layers["3_literal_constants"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        layers["3_literal_constants"] = {"status": "PASS" if not l3_errors else "FAIL", "errors": l3_errors}

    # Layer 4: Parameter & numeric boundaries
    l4_errors = []
    if required_numeric_rules is None:
        layers["4_numeric_and_param_boundaries"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        for rule in required_numeric_rules:
            if rule not in full_text:
                l4_errors.append(f"Missing numeric/parameter boundary: {rule!r}")
        layers["4_numeric_and_param_boundaries"] = {"status": "PASS" if not l4_errors else "FAIL", "errors": l4_errors}

    # Layer 5: Conditions & exceptions
    l5_errors = []
    if required_conditions_or_exceptions is None:
        layers["5_conditions_and_exceptions"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        for cond in required_conditions_or_exceptions:
            if cond not in full_text:
                l5_errors.append(f"Missing condition/exception clause: {cond!r}")
        layers["5_conditions_and_exceptions"] = {"status": "PASS" if not l5_errors else "FAIL", "errors": l5_errors}

    # Layer 6: Rule precedence
    l6_errors = []
    if required_precedence_rules is None:
        layers["6_rule_precedence"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        for prec in required_precedence_rules:
            if prec not in full_text:
                l6_errors.append(f"Missing precedence clause: {prec!r}")
        layers["6_rule_precedence"] = {"status": "PASS" if not l6_errors else "FAIL", "errors": l6_errors}

    # Layer 7: Internal & cross-Skill conflict detection
    l7_errors = _detect_internal_contradiction(full_text)
    if peer_skills:
        my_nums = _extract_numeric_claims(full_text)
        for peer_id, peer_raw in sorted(peer_skills.items()):
            peer_text = peer_raw.decode("utf-8", errors="replace")
            l7_errors.extend(
                f"Cross-skill contradiction with {peer_id}: {msg}"
                for msg in _detect_internal_contradiction(full_text + "\n" + peer_text)
                if msg not in l7_errors
            )
            peer_nums = _extract_numeric_claims(peer_text)
            for s1, op1, v1, u1 in my_nums:
                for s2, op2, v2, u2 in peer_nums:
                    if s1 == s2 and u1 == u2 and (op1 != op2 or v1 != v2):
                        l7_errors.append(
                            f"Cross-skill numeric boundary conflict on '{s1}' ({op1}{v1}{u1} vs peer {peer_id} {op2}{v2}{u2})"
                        )
    layers["7_cross_skill_conflict"] = {"status": "PASS" if not l7_errors else "FAIL", "errors": l7_errors}

    # Layer 8: Positive & negative checks
    l8_errors = []
    if positive_checks is None and negative_checks is None:
        layers["8_positive_and_negative_cases"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        for chk in (positive_checks or []):
            needle = chk["expect_present"]
            if needle not in full_text:
                l8_errors.append(f"Positive check failed ({chk.get('name', needle)}): missing {needle!r}")
        for chk in (negative_checks or []):
            needle = chk["expect_absent"]
            if needle in full_text:
                l8_errors.append(f"Negative check failed ({chk.get('name', needle)}): found forbidden {needle!r}")
        layers["8_positive_and_negative_cases"] = {"status": "PASS" if not l8_errors else "FAIL", "errors": l8_errors}

    # Layer 9: Wrong-version injection negative test (must REJECT injected wrong version)
    l9_errors = []
    if not wrong_version_mutations:
        layers["9_wrong_version_injection"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        for bad_before, bad_after in wrong_version_mutations:
            if bad_before not in full_text:
                l9_errors.append(f"Wrong-version mutation anchor not found: {bad_before!r}")
                continue
            mutated = full_text.replace(bad_before, bad_after, 1).encode("utf-8")
            # Re-run deterministic layers 3/4/5/6/8 against mutated copy; at least one MUST fail!
            mut_failed = False
            for lit in (required_literals or []):
                if lit not in mutated.decode("utf-8"):
                    mut_failed = True
            for bad in (forbidden_literals or []):
                if bad in mutated.decode("utf-8"):
                    mut_failed = True
            for rule in (required_numeric_rules or []):
                if rule not in mutated.decode("utf-8"):
                    mut_failed = True
            for chk in (negative_checks or []):
                if chk["expect_absent"] in mutated.decode("utf-8"):
                    mut_failed = True
            if not mut_failed:
                l9_errors.append(
                    f"Acceptance gate failed to reject wrong-version mutation ({bad_before!r} -> {bad_after!r})"
                )
        layers["9_wrong_version_injection"] = {"status": "PASS" if not l9_errors else "FAIL", "errors": l9_errors}

    # Layer 10: Existing correct knowledge regression check
    l10_errors = []
    if preserved_correct_anchors is None:
        layers["10_existing_knowledge_regression"] = {"status": "NOT_CONFIGURED", "errors": []}
    else:
        old_text = original_bytes.decode("utf-8", errors="replace")
        for anchor in preserved_correct_anchors:
            if anchor not in old_text:
                l10_errors.append(f"Regression anchor absent from original Skill: {anchor!r}")
            elif anchor not in full_text:
                l10_errors.append(f"Existing correct knowledge regressed/lost: {anchor!r}")
        layers["10_existing_knowledge_regression"] = {"status": "PASS" if not l10_errors else "FAIL", "errors": l10_errors}

    passed_layers = [k for k, v in layers.items() if v["status"] == "PASS"]
    failed_layers = [k for k, v in layers.items() if v["status"] == "FAIL"]
    unknown_layers = [k for k, v in layers.items() if v["status"] == "UNKNOWN"]
    not_configured_layers = [k for k, v in layers.items() if v["status"] == "NOT_CONFIGURED"]
    configured_layers = [k for k, v in layers.items() if v["status"] != "NOT_CONFIGURED"]

    any_fail = bool(failed_layers)
    any_unknown = bool(unknown_layers)

    if any_fail:
        overall = "FAIL"
    elif any_unknown:
        overall = "UNKNOWN"
    elif not_configured_layers:
        # NEVER report full pass when any declared acceptance layer is NOT_CONFIGURED!
        overall = "PARTIAL_NOT_CONFIGURED" if not semantic_verification_complete else "PARTIAL_REVIEWED_WITH_UNCONFIGURED_LAYERS"
    elif semantic_verification_complete:
        overall = "PASS_DETERMINISTIC_AND_REVIEWED"
    else:
        # Never claim full semantic correctness solely from regex/deterministic checks!
        overall = "REVIEW_REQUIRED"

    return {
        "overall_status": overall,
        "deterministic_passed": (not any_fail) and (not any_unknown) and bool(configured_layers),
        "all_ten_layers_passed": (len(passed_layers) == len(layers)) and not not_configured_layers,
        "configured_layer_count": len(configured_layers),
        "passed_layer_count": len(passed_layers),
        "not_configured_layer_count": len(not_configured_layers),
        "passed_layers": passed_layers,
        "failed_layers": failed_layers,
        "unknown_layers": unknown_layers,
        "not_configured_layers": not_configured_layers,
        "semantic_status": "VERIFIED" if (semantic_verification_complete and not any_fail) else ("FAIL" if any_fail else "REVIEW_REQUIRED"),
        "layers": layers,
    }
