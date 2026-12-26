"""R3 Arm-Blind, Paraphrase-Resilient Public Contract Parser."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from hashlib import sha256
import re
from typing import Any, Dict, List, Optional

from .scoped_parser import (
    RE_STATUS_ALLOW_CUE,
    RE_STATUS_EXCLUDE_CUE,
    RE_STATUS_NEG_BEFORE_ALLOW,
    RE_STATUS_WORD,
    RE_SUPERSEDE,
    RE_SUPERSEDE_ELIG_GUARD,
    split_sentences,
)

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
RE_CONTRACT_EXACT_TITLE = re.compile(r"(\w+)\s+(?:recipe\s+)?title\s+must\s+match\b[^.\n]{0,60}\bexactly\b", re.I)
RE_CONTRACT_KEYWORD_TITLE = re.compile(r"(\w+)\s+(?:recipe\s+)?title\s+must\b[^.\n]{0,80}\bmatch\s+by\s+keywords\b", re.I)


@dataclass
class PublicContract:
    contract_sha256: Optional[str] = None
    provider_exclusivity_required: bool = False
    excluded_statuses: List[str] = field(default_factory=list)
    allowed_statuses: List[str] = field(default_factory=list)
    override_policy: str = "NONE"  # NONE | ELIGIBILITY_BEFORE_SUPERSEDE | UNSPECIFIED
    gating_required: bool = False
    fallback_artifact_types: List[str] = field(default_factory=list)
    greeting_required_verbatim: bool = False
    exact_title_slot: Optional[str] = None
    keyword_title_slot: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def parse_public_contract(contract_text: Optional[str]) -> PublicContract:
    if not contract_text:
        return PublicContract()
    pc = PublicContract(contract_sha256=sha256(contract_text.encode("utf-8")).hexdigest())
    excl_set, allow_set, fb_set = set(), set(), set()

    for raw in contract_text.splitlines():
        line = raw.strip()
        if not line:
            continue
        for sent in split_sentences(line):
            if RE_CONTRACT_PROVIDER_EXCL.search(sent):
                pc.provider_exclusivity_required = True
            st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
            if st_hits:
                is_neg = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                is_ex = is_neg or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                is_al = (not is_neg) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                if is_ex and not is_al:
                    excl_set.update(st_hits)
                elif is_al and not is_ex:
                    allow_set.update(st_hits)
            if RE_SUPERSEDE.search(sent):
                if RE_SUPERSEDE_ELIG_GUARD.search(sent):
                    pc.override_policy = "ELIGIBILITY_BEFORE_SUPERSEDE"
                elif pc.override_policy == "NONE":
                    pc.override_policy = "UNSPECIFIED"
            if RE_CONTRACT_GATING_ROLE.search(sent):
                pc.gating_required = True
            for m_fb in RE_CONTRACT_FALLBACK.finditer(sent):
                fb_set.add(m_fb.group(1))
            if RE_CONTRACT_VERBATIM_GREETING.search(sent):
                pc.greeting_required_verbatim = True
            m_ex = RE_CONTRACT_EXACT_TITLE.search(sent)
            if m_ex:
                pc.exact_title_slot = m_ex.group(1).lower()
            m_kw = RE_CONTRACT_KEYWORD_TITLE.search(sent)
            if m_kw:
                pc.keyword_title_slot = m_kw.group(1).lower()

    pc.excluded_statuses = sorted(excl_set)
    pc.allowed_statuses = sorted(allow_set)
    pc.fallback_artifact_types = sorted(fb_set)
    return pc
