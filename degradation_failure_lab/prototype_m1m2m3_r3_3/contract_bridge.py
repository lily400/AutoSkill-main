"""R3.3 Public Task Contract Bridge (Reuses Frozen R3 contract_parser Read-Only).

Strictly separates:
  - Layer 1: Upstream source facts (ScopedClaim, provenance='UPSTREAM_SOURCE')
  - Layer 2: Public task contract constraints (PublicContractSpec, provenance='PUBLIC_CONTRACT')
  - Layer 3: Runtime query inputs (decision_packages, etc.)

NEVER mutates upstream source claims or SkillBank files!
"""
from __future__ import annotations

import re
from typing import List, Optional, Tuple

from prototype_m1m2m3_r3.contract_parser import parse_public_contract as _r3_parse_public_contract
from prototype_m1m2m3_r3.scoped_parser import (
    RE_STATUS_ALLOW_CUE,
    RE_STATUS_EXCLUDE_CUE,
    RE_STATUS_NEG_BEFORE_ALLOW,
    RE_STATUS_WORD,
    split_sentences,
)

from .normalize import normalize_object
from .schema import PublicConstraintItem, PublicContractSpec, ScopedClaim, sha256_text

RE_CONTRACT_STATUS_NOUN = re.compile(
    r"\b(?:ignore|exclude|reject|discard|drop|accept|allow|permit)\s+"
    r"(?:any\s+|all\s+)?([A-Za-z][A-Za-z0-9_\-]{2,25}s?)\s+(?:with\s+status|marked|whose\s+status|in\s+status)\b",
    re.I,
)
RE_STATUS_BEFORE_NOUN = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|invalid|unauthorized)\s+"
    r"([A-Za-z][A-Za-z0-9_\-]{2,25})\b",
    re.I,
)
CONTRACT_NON_NOUN = {
    "are", "is", "must", "may", "can", "should", "status", "statuses", "state",
    "or", "and", "not", "if", "when", "only", "by", "from", "to", "for", "of",
}


def _extract_contract_object(sent: str, status_word: str) -> str:
    m1 = RE_CONTRACT_STATUS_NOUN.search(sent)
    if m1:
        cand = normalize_object(m1.group(1))
        if cand and cand not in ("record", "package", "item", "generic_object"):
            return cand
        return "any_package"
    for m2 in RE_STATUS_BEFORE_NOUN.finditer(sent):
        if m2.group(1).lower() == status_word.lower() and m2.group(2).lower() not in CONTRACT_NON_NOUN:
            cand = normalize_object(m2.group(2))
            if cand and cand not in ("record", "package", "item", "generic_object"):
                return cand
    return "any_package"


def parse_public_contract_r33(contract_text: Optional[str]) -> PublicContractSpec:
    """Reuse frozen R3 contract_parser while attaching per-constraint provenance & target-object scope."""
    if not contract_text or not contract_text.strip():
        return PublicContractSpec()

    base = _r3_parse_public_contract(contract_text)
    items: List[PublicConstraintItem] = []

    for ln, raw in enumerate(contract_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        for sent in split_sentences(line):
            qsha = sha256_text(sent)
            # Status constraints with object binding
            st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
            if st_hits:
                is_neg = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                is_ex = is_neg or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                is_al = (not is_neg) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                pol = "EXCLUDED" if (is_ex and not is_al) else ("ALLOWED" if (is_al and not is_ex) else None)
                if pol is not None:
                    for sv in st_hits:
                        items.append(PublicConstraintItem(
                            constraint_id=f"PC-ST-{len(items)+1:03d}",
                            constraint_kind="STATUS_POLICY",
                            target_object=_extract_contract_object(sent, sv),
                            value=sv,
                            polarity=pol,
                            line=ln,
                            quote=sent[:220],
                            quote_sha256=qsha,
                        ))

    if base.provider_exclusivity_required:
        items.append(PublicConstraintItem(
            constraint_id=f"PC-EX-{len(items)+1:03d}",
            constraint_kind="PROVIDER_EXCLUSIVITY",
            target_object="any_package",
            value="EXPLICIT_ONLY",
            polarity="REQUIRED",
            line=0,
            quote="provider_exclusivity_required=True (via R3 contract_parser)",
            quote_sha256=base.contract_sha256 or "",
        ))
    if base.override_policy != "NONE":
        items.append(PublicConstraintItem(
            constraint_id=f"PC-OV-{len(items)+1:03d}",
            constraint_kind="OVERRIDE_POLICY",
            target_object="any_package",
            value=base.override_policy,
            polarity="REQUIRED",
            line=0,
            quote=f"override_policy={base.override_policy} (via R3 contract_parser)",
            quote_sha256=base.contract_sha256 or "",
        ))

    return PublicContractSpec(
        contract_sha256=base.contract_sha256,
        provider_exclusivity_required=base.provider_exclusivity_required,
        excluded_statuses=tuple(base.excluded_statuses),
        allowed_statuses=tuple(base.allowed_statuses),
        override_policy=base.override_policy,
        gating_required=base.gating_required,
        fallback_artifact_types=tuple(base.fallback_artifact_types),
        greeting_required_verbatim=base.greeting_required_verbatim,
        exact_title_slot=base.exact_title_slot,
        keyword_title_slot=base.keyword_title_slot,
        constraints=tuple(items),
    )


def infer_package_target_object(
    claims: List[ScopedClaim],
    scope_id: str,
) -> Tuple[Optional[str], str]:
    """Automatically infer target_object from scoped provider ROLE_ACTION claims when query omits it.

    Returns (inferred_object_or_None, reason). NEVER guesses when 2+ distinct objects compete!
    """
    prov = [c for c in claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.active and c.polarity != "FORBIDDEN"]
    scoped = [c for c in prov if c.scope_id == scope_id]
    if not scoped and scope_id != "GLOBAL":
        scoped = [c for c in prov if c.scope_id == "GLOBAL"]
    distinct_objs = sorted({c.target_object for c in scoped if c.target_object})
    if len(distinct_objs) == 1:
        return distinct_objs[0], "AUTO_UNIQUE_PROVIDER_OBJECT"
    if len(distinct_objs) > 1:
        return None, "AMBIGUOUS_MULTIPLE_PROVIDER_OBJECTS"
    return None, "NO_PROVIDER_OBJECT"
