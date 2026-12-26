"""R2 Paraphrase-Resilient, Arm-Blind Public Contract Parser.

Extracts constraints explicitly stated in the public downstream contract (instruction.md or synthetic
minimal contract), keeping their provenance strictly tagged as DOWNSTREAM_PUBLIC_CONTRACT.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import re
from typing import Any, Dict, List, Optional

from .m1_extractor import split_sentences
from .m2_extractor import (
    RE_STATUS_ALLOW_CUE,
    RE_STATUS_EXCLUDE_CUE,
    RE_STATUS_NEG_BEFORE_ALLOW,
    RE_STATUS_WORD,
    RE_SUPERSEDE,
    RE_SUPERSEDE_ELIG_GUARD,
)

# General syntactic paraphrases for exclusive authoritative provider in public contracts
RE_CONTRACT_PROVIDER_EXCL = re.compile(
    r"\b(?:"
    r"only\s+(?:packages?|records?|packets?|submissions?|dossiers?|messages?)\s+from\s+(?:the\s+)?(?:authoritative|designated|authorized|approved)\s+(?:role|source|issuer)\s+(?:are|is)\s+(?:eligible|valid|accepted)|"
    r"(?:a\s+|an\s+|the\s+)?(?:package|record|packet|submission|dossier|message)\s+is\s+(?:eligible|valid|accepted)\s+only\s+(?:when|if)\s+(?:sent|issued|submitted|provided|supplied|released)\s+by\s+(?:the\s+)?(?:authoritative|designated|authorized|approved)\s+(?:role|source|issuer)|"
    r"(?:packages?|records?|packets?)\s+must\s+(?:originate|come)\s+(?:only\s+|exclusively\s+|solely\s+)?from\s+(?:the\s+)?(?:authoritative|designated|authorized|approved)\s+(?:role|source|issuer)|"
    r"accept\s+only\s+(?:packages?|records?|packets?)\s+(?:from|sent\s+by|issued\s+by)\s+(?:the\s+)?(?:authoritative|designated|authorized|approved)\s+(?:role|source|issuer)"
    r")\b",
    re.I,
)

RE_CONTRACT_GATING_ROLE = re.compile(
    r"\b(?:proceed\s+only\s+if|only\s+proceed\s+(?:if|when))[^.\n]{0,120}\b(?:initiating\s+role|initiator\s+role|initiator)\s+matches\b",
    re.I,
)
RE_CONTRACT_FALLBACK = re.compile(
    r"\b(?:or\s+(?:from|via)\s+a\s+(?:valid|approved)\s+`?([a-z][a-z0-9_]{2,40})`?\s+artifact)\b",
    re.I,
)
RE_CONTRACT_VERBATIM_GREETING = re.compile(
    r"\b(?:start\s+with|begin\s+with|must\s+include)\b[^.\n]{0,60}\b(?:greeting|opening\s+phrase|salutation)\b[^.\n]{0,40}\bverbatim\b",
    re.I,
)
RE_CONTRACT_EXACT_TITLE = re.compile(
    r"(\w+)\s+(?:recipe\s+)?title\s+must\s+match\b[^.\n]{0,60}\bexactly\b",
    re.I,
)
RE_CONTRACT_KEYWORD_TITLE = re.compile(
    r"(\w+)\s+(?:recipe\s+)?title\s+must\b[^.\n]{0,80}\bmatch\s+by\s+keywords\b",
    re.I,
)


@dataclass
class PublicContract:
    contract_sha256: Optional[str] = None
    provider_exclusivity_required: bool = False
    provider_exclusivity_lines: List[int] = field(default_factory=list)
    excluded_statuses: List[str] = field(default_factory=list)
    allowed_statuses: List[str] = field(default_factory=list)
    status_lines: List[int] = field(default_factory=list)
    override_policy: str = "NONE"  # NONE | ELIGIBILITY_BEFORE_SUPERSEDE | UNSPECIFIED
    override_lines: List[int] = field(default_factory=list)
    gating_required: bool = False
    gating_lines: List[int] = field(default_factory=list)
    fallback_artifact_types: List[str] = field(default_factory=list)
    fallback_lines: List[int] = field(default_factory=list)
    greeting_required_verbatim: bool = False
    greeting_lines: List[int] = field(default_factory=list)
    exact_title_slot: Optional[str] = None
    keyword_title_slot: Optional[str] = None
    title_lines: List[int] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_public_contract(contract_text: Optional[str]) -> PublicContract:
    """Parse downstream public contract cleanly without any knowledge of arm or task ID."""
    if not contract_text:
        return PublicContract()

    pc = PublicContract(contract_sha256=sha256(contract_text.encode("utf-8")).hexdigest())
    excl_set = set()
    allow_set = set()
    fb_set = set()

    for ln, raw in enumerate(contract_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        for sent in split_sentences(line):
            if RE_CONTRACT_PROVIDER_EXCL.search(sent):
                pc.provider_exclusivity_required = True
                pc.provider_exclusivity_lines.append(ln)

            st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
            if st_hits:
                is_neg_allow = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                is_excl = is_neg_allow or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                is_allow = (not is_neg_allow) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                if is_excl and not is_allow:
                    excl_set.update(st_hits)
                    pc.status_lines.append(ln)
                elif is_allow and not is_excl:
                    allow_set.update(st_hits)
                    pc.status_lines.append(ln)

            if RE_SUPERSEDE.search(sent):
                if RE_SUPERSEDE_ELIG_GUARD.search(sent):
                    pc.override_policy = "ELIGIBILITY_BEFORE_SUPERSEDE"
                elif pc.override_policy == "NONE":
                    pc.override_policy = "UNSPECIFIED"
                pc.override_lines.append(ln)

            if RE_CONTRACT_GATING_ROLE.search(sent):
                pc.gating_required = True
                pc.gating_lines.append(ln)

            for m_fb in RE_CONTRACT_FALLBACK.finditer(sent):
                fb_set.add(m_fb.group(1))
                pc.fallback_lines.append(ln)

            if RE_CONTRACT_VERBATIM_GREETING.search(sent):
                pc.greeting_required_verbatim = True
                pc.greeting_lines.append(ln)

            m_ex = RE_CONTRACT_EXACT_TITLE.search(sent)
            if m_ex:
                pc.exact_title_slot = m_ex.group(1).lower()
                pc.title_lines.append(ln)

            m_kw = RE_CONTRACT_KEYWORD_TITLE.search(sent)
            if m_kw:
                pc.keyword_title_slot = m_kw.group(1).lower()
                pc.title_lines.append(ln)

    pc.excluded_statuses = sorted(excl_set)
    pc.allowed_statuses = sorted(allow_set)
    pc.fallback_artifact_types = sorted(fb_set)
    return pc
