"""R3.3.1 General Public Contract Parser with Safe Entry-Point Soft-Wrap Normalization.

Design guarantees:
  1. Safe soft-wrap normalization runs at the real entry point while preserving raw SHA-256,
     normalized SHA-256, and original 1-based line + char-offset mapping.
  2. NEVER joins across Markdown headings, list items, code fences, tables, blank lines,
     horizontal rules, or independent sentences/rules.
  3. Explicitly distinguishes 3 exclusivity states:
       - EXCLUSIVITY_CONFIRMED   : affirmative exclusive provider-role rule parsed cleanly
       - NO_EXCLUSIVITY          : no exclusivity cue OR explicitly negated/open-role rule
       - EXCLUSIVITY_UNRESOLVED  : role-exclusivity cue detected (or conflicting exclusivity cues)
                                   but cannot be reliably confirmed -> NEVER silently accept arbitrary roles!
  4. Handles active/passive/conditional/reworded role exclusivity, negated exclusivity,
     status exclusions ('ignore', 'disregard', 'exclude', 'reject', 'discard', 'drop',
     'skip', 'omit', 'filter out', 'ineligible', 'not eligible', 'must not use/accept'),
     and explicit exception clauses ('unless ...', 'except ...').
  5. Zero task-ID, role-name, or sample-ID hardcoding.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import re
from typing import Any, Dict, List, Optional, Tuple

from prototype_m1m2m3_r3.scoped_parser import RE_SUPERSEDE, RE_SUPERSEDE_ELIG_GUARD, split_sentences
from prototype_m1m2m3_r3_3.normalize import normalize_object
from prototype_m1m2m3_r3_3.schema import PublicConstraintItem, PublicContractSpec, sha256_text

# --- Structural boundary guards for safe soft-wrap normalization ---
RE_MD_STRUCTURAL = re.compile(
    r"^\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|\||```|~~~|>\s|---+$|\*\*\*+$|___+$|[A-Za-z0-9_ ]{1,30}:\s*$)"
)
RE_SENT_END = re.compile(r'[.!?:"”’)\]]\s*$')

# --- General semantic patterns (zero task/role-name hardcoding) ---
_ITEM_NOUN = r"(?:packages?|records?|packets?|submissions?|dossiers?|messages?|permits?|certificates?|orders?|reports?|entries|documents?|forms?|tickets?|artifacts?|bundles?|filings?|approvals?|verdicts?|notices?)"
_AUTH_ADJ = r"(?:authoritative|official(?:\s+issuing)?|designated|authorized|approved|governing|accredited|primary(?:\s+issuing)?|sole(?:\s+issuing)?|recogni[sz]ed|canonical|valid\s+issuing)"
_ROLE_NOUN = r"(?:role|source|issuer|authority|office|officer|agent|sender|provider|body|desk|committee|coordinator|director|clerk|entity)"
_ELIG_ADJ = r"(?:eligible|valid|accepted|authoritative|qualifying|considered|admissible|binding|usable)"
_ISSUE_VERB = r"(?:from|sent\s+by|issued\s+by|submitted\s+by|provided\s+by|supplied\s+by|released\s+by|originating\s+from|signed\s+by|produced\s+by|filed\s+by|authored\s+by)"

# Explicit NEGATED / OPEN-ROLE exclusivity (must be checked BEFORE affirmative exclusivity!)
RE_EXCL_NEGATED = re.compile(
    rf"\b(?:"
    rf"not\s+only\s+{_ITEM_NOUN}\s+{_ISSUE_VERB}|"
    rf"(?:do\s+not|need\s+not|does\s+not|no\s+longer)\s+(?:require|need|restrict|limit)[^.\n]{{0,70}}\b{_ROLE_NOUN}\b|"
    rf"{_ITEM_NOUN}\s+(?:from\s+)?any\s+(?:valid\s+)?{_ROLE_NOUN}\s+(?:are|is|may\s+be)\s+{_ELIG_ADJ}|"
    rf"need\s+not\s+(?:come|originate|be\s+issued|be\s+sent)\s+(?:only\s+|exclusively\s+|solely\s+)?(?:from|by)\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN}|"
    rf"no\s+{_ROLE_NOUN}\s+(?:exclusivity|restriction)\s+(?:applies|is\s+required)|"
    rf"non-{_AUTH_ADJ}\s+{_ROLE_NOUN}s?\s+(?:are|is|may\s+be)\s+(?:also\s+)?{_ELIG_ADJ}"
    rf")\b",
    re.I,
)

# Affirmative provider exclusivity (active, passive, conditional, reworded)
RE_EXCL_AFFIRMATIVE = re.compile(
    rf"\b(?:"
    rf"(?:only|exclusively|solely)\s+{_ITEM_NOUN}\s+{_ISSUE_VERB}\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN}\s+(?:are|is|shall\s+be|will\s+be|count\s+as)\s+{_ELIG_ADJ}|"
    rf"(?:a\s+|an\s+|the\s+)?{_ITEM_NOUN}\s+(?:is|are)\s+{_ELIG_ADJ}\s+(?:only|exclusively|solely)\s+(?:when|if)\s+"
    rf"(?:(?:its\s+)?(?:source[_\s]?role|issuer|sender|origin|provider|role)\s+(?:is|matches|equals)\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN}|"
    rf"(?:it\s+is\s+|they\s+are\s+)?(?:sent|issued|submitted|provided|supplied|released|filed|authored|signed)\s+by\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN})|"
    rf"{_ITEM_NOUN}\s+must\s+(?:originate|come|be\s+issued|be\s+sent|be\s+submitted)\s+(?:only\s+|exclusively\s+|solely\s+)?(?:from|by)\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN}|"
    rf"(?:accept|consider|use|admit)\s+(?:only|exclusively|solely)\s+{_ITEM_NOUN}\s+{_ISSUE_VERB}\s+(?:the\s+)?{_AUTH_ADJ}\s+{_ROLE_NOUN}|"
    rf"(?:reject|ignore|disregard|exclude|discard)\s+(?:any\s+|all\s+)?{_ITEM_NOUN}\s+(?:not\s+{_ISSUE_VERB}|from\s+(?:non-{_AUTH_ADJ}|other|unauthorized|unofficial))\s+(?:the\s+)?(?:{_AUTH_ADJ}\s+)?{_ROLE_NOUN}s?"
    rf")\b",
    re.I,
)

# Ambiguous/unconfirmed exclusivity cue (e.g., mentions restricting eligibility by role/issuer,
# or 'only ... may issue/submit ...', without matching a confirmed positive or negative pattern)
RE_EXCL_AMBIGUOUS_CUE = re.compile(
    rf"\b(?:"
    rf"(?:only|exclusively|solely|restricted\s+to|limited\s+to)[^.\n]{{0,80}}\b(?:source[_\s]?role|{_ROLE_NOUN}|{_AUTH_ADJ})\b[^.\n]{{0,60}}\b(?:{_ELIG_ADJ}|eligibility|submit|issue|provide|accept|reject|eligible)|"
    rf"(?:{_ELIG_ADJ}|eligibility)[^.\n]{{0,50}}\b(?:only|exclusively|solely|restricted\s+to|limited\s+to)[^.\n]{{0,80}}\b(?:source[_\s]?role|{_ROLE_NOUN}|{_AUTH_ADJ})\b|"
    rf"\b(?:source[_\s]?role|issuing\s+role|originating\s+role)\b[^.\n]{{0,60}}\b(?:only|exclusively|solely|restricted|must\s+match|must\s+be)\b"
    rf")\b",
    re.I,
)

# Status words & exclusion/allow cues (general verbs including Disregard, Omit, Skip, Filter out, Ineligible)
RE_STATUS_WORD_V2 = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|canceled|non-final|non-authoritative|unofficial|invalid|unauthorized|superseded|expired|void|official|final|approved)\b",
    re.I,
)
NON_FINAL_STATUS_SET = {
    "draft", "preliminary", "corrupt", "provisional", "revoked", "cancelled", "canceled",
    "non-final", "non-authoritative", "unofficial", "invalid", "unauthorized", "expired", "void",
}
RE_STATUS_EXCLUDE_V2 = re.compile(
    r"\b(?:ignore|disregard|exclude|reject|discard|drop|skip|omit|filter\s+out|disallow|forbid|prohibit|"
    r"must\s+not\s+(?:use|accept|consider|select|count|apply)|do\s+not\s+(?:use|accept|consider|select|count|apply)|"
    r"not\s+(?:eligible|valid|accepted|admissible|usable)|ineligible|invalid\s+for\s+selection)\b",
    re.I,
)
RE_STATUS_ALLOW_V2 = re.compile(
    r"\b(?:are\s+eligible|is\s+eligible|are\s+valid|is\s+valid|are\s+accepted|is\s+accepted|may\s+be\s+used|are\s+permitted|allow(?:ed)?)\b",
    re.I,
)
RE_STATUS_NEG_BEFORE_ALLOW_V2 = re.compile(
    r"\b(?:never|not|no|cannot|must\s+not|may\s+not|shall\s+not)\s+(?:be\s+)?(?:eligible|valid|accepted|allowed|permitted|used|considered)\b",
    re.I,
)
RE_EXCEPTION_CLAUSE = re.compile(
    r"\b(?:unless|except(?:\s+(?:when|if|for))?|provided\s+that\s+not|save\s+for)\s+([^.;\n]{3,120})",
    re.I,
)

RE_CONTRACT_STATUS_NOUN = re.compile(
    rf"\b(?:ignore|disregard|exclude|reject|discard|drop|skip|omit|accept|allow|permit)\s+"
    rf"(?:any\s+|all\s+)?([A-Za-z][A-Za-z0-9_\-]{{2,25}}s?)\s+(?:with\s+(?:non-final\s+)?status|marked|whose\s+status|in\s+status)\b",
    re.I,
)
RE_STATUS_BEFORE_NOUN = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|canceled|non-final|non-authoritative|invalid|unauthorized|expired|void)\s+"
    r"([A-Za-z][A-Za-z0-9_\-]{2,25})\b",
    re.I,
)
CONTRACT_NON_NOUN = {
    "are", "is", "must", "may", "can", "should", "status", "statuses", "state",
    "or", "and", "not", "if", "when", "only", "by", "from", "to", "for", "of",
}

RE_SUPERSEDE_ELIG_GUARD_V2 = re.compile(
    rf"\b(?:(?:only\s+(?:among|between|within|for)\s+(?:valid\s+|qualified\s+)?eligible\s+{_ITEM_NOUN})|"
    rf"(?:after\s+(?:filtering|checking|verifying)\s+(?:for\s+)?eligibility)|"
    rf"(?:eligibility\s+(?:must\s+be\s+checked\s+)?before\s+supersed\w*)|"
    rf"(?:ineligible\s+{_ITEM_NOUN}\s+(?:cannot|must\s+not|may\s+not)\s+supersede))\b",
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


@dataclass(frozen=True)
class SoftWrapLineMap:
    normalized_line: int
    raw_start_line: int
    raw_end_line: int
    raw_char_start: int
    raw_char_end: int
    joined_breaks: int


@dataclass(frozen=True)
class PublicContractV2Spec:
    raw_sha256: str = ""
    normalized_sha256: str = ""
    soft_wraps_joined: int = 0
    line_map: Tuple[SoftWrapLineMap, ...] = ()
    # 3-state exclusivity: NO_EXCLUSIVITY | EXCLUSIVITY_CONFIRMED | EXCLUSIVITY_UNRESOLVED
    exclusivity_status: str = "NO_EXCLUSIVITY"
    provider_exclusivity_required: bool = False
    exclusivity_evidence_lines: Tuple[int, ...] = ()
    exclusivity_notes: Tuple[str, ...] = ()
    excluded_statuses: Tuple[str, ...] = ()
    allowed_statuses: Tuple[str, ...] = ()
    status_exceptions: Tuple[Dict[str, Any], ...] = ()
    override_policy: str = "NONE"
    gating_required: bool = False
    fallback_artifact_types: Tuple[str, ...] = ()
    greeting_required_verbatim: bool = False
    exact_title_slot: Optional[str] = None
    keyword_title_slot: Optional[str] = None
    constraints: Tuple[PublicConstraintItem, ...] = ()

    def to_r33_contract(self) -> PublicContractSpec:
        """Convert to R3.3 PublicContractSpec (NOTE: solver_v2 also inspects exclusivity_status!)."""
        return PublicContractSpec(
            contract_sha256=self.raw_sha256,
            provider_exclusivity_required=(self.exclusivity_status == "EXCLUSIVITY_CONFIRMED"),
            excluded_statuses=self.excluded_statuses,
            allowed_statuses=self.allowed_statuses,
            override_policy=self.override_policy,
            gating_required=self.gating_required,
            fallback_artifact_types=self.fallback_artifact_types,
            greeting_required_verbatim=self.greeting_required_verbatim,
            exact_title_slot=self.exact_title_slot,
            keyword_title_slot=self.keyword_title_slot,
            constraints=self.constraints,
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def normalize_contract_soft_wraps(text: str) -> Tuple[str, List[SoftWrapLineMap], int]:
    """Safely join intra-paragraph/intra-bullet soft wraps while preserving exact raw line/offset mapping.

    HARD GUARDS (NEVER joins across):
      - Blank lines
      - Code fences (``` or ~~~) and everything inside code blocks
      - Headings (# ...)
      - New list items (-, *, +, 1.)
      - Tables (| ...)
      - Blockquotes (> ...)
      - Horizontal rules (---, ***, ___)
      - Lines ending with terminal sentence punctuation (. ! ? : " ” ) ])
    """
    raw_lines = text.splitlines(keepends=True)
    out_lines: List[str] = []
    lmap: List[SoftWrapLineMap] = []
    total_joins = 0
    in_code_fence = False
    char_pos = 0
    i = 0

    while i < len(raw_lines):
        raw_ln = raw_lines[i]
        ln_start = char_pos
        ln_end = char_pos + len(raw_ln)
        stripped = raw_ln.strip()

        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_code_fence = not in_code_fence
            out_lines.append(raw_ln)
            lmap.append(SoftWrapLineMap(len(out_lines), i + 1, i + 1, ln_start, ln_end, 0))
            char_pos = ln_end
            i += 1
            continue

        if in_code_fence or not stripped or stripped.startswith("#") or stripped.startswith("|"):
            out_lines.append(raw_ln)
            lmap.append(SoftWrapLineMap(len(out_lines), i + 1, i + 1, ln_start, ln_end, 0))
            char_pos = ln_end
            i += 1
            continue

        buf = raw_ln.rstrip("\r\n")
        eol = raw_ln[len(buf):]
        end_line_idx = i
        end_char = ln_end
        joins_here = 0

        # Only join a continuation line when current line does NOT end a sentence/clause cleanly
        # AND next line is NOT blank / structural / code fence / heading / new list item / table / independent capitalized sentence after punctuation.
        while (
            end_line_idx + 1 < len(raw_lines)
            and buf.strip()
            and not RE_SENT_END.search(buf)
        ):
            nxt_raw = raw_lines[end_line_idx + 1]
            nxt_s = nxt_raw.strip()
            if not nxt_s or RE_MD_STRUCTURAL.match(nxt_raw):
                break
            # Do NOT join if current line is a heading/table/rule/standalone key-value header
            if buf.lstrip().startswith(("#", "|", "```", "~~~", ">")):
                break
            # Join with single space
            buf = buf.rstrip(" \t") + " " + nxt_s
            eol = nxt_raw[len(nxt_raw.rstrip("\r\n")):]
            end_line_idx += 1
            end_char += len(nxt_raw)
            joins_here += 1
            total_joins += 1

        out_lines.append(buf + eol)
        lmap.append(SoftWrapLineMap(len(out_lines), i + 1, end_line_idx + 1, ln_start, end_char, joins_here))
        char_pos = end_char
        i = end_line_idx + 1

    return "".join(out_lines), lmap, total_joins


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


def parse_public_contract_v2(contract_text: Optional[str]) -> PublicContractV2Spec:
    """Parse public task contract with safe soft-wrap normalization & 3-state exclusivity handling."""
    if not contract_text or not contract_text.strip():
        return PublicContractV2Spec()

    raw_sha = sha256_text(contract_text)
    norm_text, line_map, joins = normalize_contract_soft_wraps(contract_text)
    norm_sha = sha256_text(norm_text)

    excl_affirm_lines: List[int] = []
    excl_neg_lines: List[int] = []
    excl_ambig_lines: List[int] = []
    excl_notes: List[str] = []

    excl_statuses = set()
    allow_statuses = set()
    status_exceptions: List[Dict[str, Any]] = []
    override_policy = "NONE"
    gating_required = False
    fb_set = set()
    greeting_verbatim = False
    exact_title_slot: Optional[str] = None
    keyword_title_slot: Optional[str] = None
    items: List[PublicConstraintItem] = []

    norm_lines = norm_text.splitlines()
    for idx, raw_ln in enumerate(norm_lines):
        lm = line_map[idx] if idx < len(line_map) else SoftWrapLineMap(idx + 1, idx + 1, idx + 1, 0, 0, 0)
        line = raw_ln.strip()
        if not line or line.startswith("```") or line.startswith("~~~"):
            continue

        for sent in split_sentences(line):
            qsha = sha256_text(sent)

            # 1. Exclusivity analysis (check negation FIRST so 'not only from...' is never misread as exclusive!)
            if RE_EXCL_NEGATED.search(sent):
                excl_neg_lines.append(lm.raw_start_line)
                excl_notes.append(f"L{lm.raw_start_line}:NEGATED_EXCLUSIVITY")
                items.append(PublicConstraintItem(
                    constraint_id=f"PC-EXN-{len(items)+1:03d}",
                    constraint_kind="PROVIDER_EXCLUSIVITY",
                    target_object="any_package",
                    value="NO_EXCLUSIVITY",
                    polarity="ALLOWED",
                    line=lm.raw_start_line,
                    quote=sent[:240],
                    quote_sha256=qsha,
                ))
            elif RE_EXCL_AFFIRMATIVE.search(sent):
                excl_affirm_lines.append(lm.raw_start_line)
                excl_notes.append(f"L{lm.raw_start_line}:AFFIRMATIVE_EXCLUSIVITY")
                items.append(PublicConstraintItem(
                    constraint_id=f"PC-EX-{len(items)+1:03d}",
                    constraint_kind="PROVIDER_EXCLUSIVITY",
                    target_object="any_package",
                    value="EXPLICIT_ONLY",
                    polarity="REQUIRED",
                    line=lm.raw_start_line,
                    quote=sent[:240],
                    quote_sha256=qsha,
                ))
            elif RE_EXCL_AMBIGUOUS_CUE.search(sent):
                excl_ambig_lines.append(lm.raw_start_line)
                excl_notes.append(f"L{lm.raw_start_line}:UNRESOLVED_EXCLUSIVITY_CUE")

            # 2. Status exclusions, allowances & explicit exceptions
            # Split off trailing exception clause so exception wording doesn't pollute main exclusion polarity!
            exc_match = RE_EXCEPTION_CLAUSE.search(sent)
            main_part = sent[:exc_match.start()].strip() if exc_match else sent
            exc_text = exc_match.group(1).strip() if exc_match else None

            st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD_V2.finditer(main_part)})
            if st_hits:
                is_neg = bool(RE_STATUS_NEG_BEFORE_ALLOW_V2.search(main_part))
                is_ex = is_neg or bool(RE_STATUS_EXCLUDE_V2.search(main_part))
                is_al = (not is_neg) and bool(RE_STATUS_ALLOW_V2.search(main_part))
                pol = "EXCLUDED" if (is_ex and not is_al) else ("ALLOWED" if (is_al and not is_ex) else None)
                if pol is not None:
                    target_hits = [s for s in st_hits if (s in NON_FINAL_STATUS_SET if pol == "EXCLUDED" else True)]
                    for sv in target_hits:
                        if pol == "EXCLUDED":
                            excl_statuses.add(sv)
                        else:
                            allow_statuses.add(sv)
                        items.append(PublicConstraintItem(
                            constraint_id=f"PC-ST-{len(items)+1:03d}",
                            constraint_kind="STATUS_POLICY",
                            target_object=_extract_contract_object(main_part, sv),
                            value=sv,
                            polarity=pol,
                            line=lm.raw_start_line,
                            quote=sent[:240],
                            quote_sha256=qsha,
                        ))
                        if exc_text:
                            status_exceptions.append({
                                "status": sv,
                                "main_polarity": pol,
                                "exception_clause": exc_text,
                                "line": lm.raw_start_line,
                            })

            # 3. Override policy (eligibility-before-supersede)
            if RE_SUPERSEDE.search(sent):
                if RE_SUPERSEDE_ELIG_GUARD.search(sent) or RE_SUPERSEDE_ELIG_GUARD_V2.search(sent):
                    override_policy = "ELIGIBILITY_BEFORE_SUPERSEDE"
                elif override_policy == "NONE":
                    override_policy = "UNSPECIFIED"

            # 4. Auxiliary public contract attributes
            if RE_CONTRACT_GATING_ROLE.search(sent):
                gating_required = True
            for m_fb in RE_CONTRACT_FALLBACK.finditer(sent):
                fb_set.add(m_fb.group(1))
            if RE_CONTRACT_VERBATIM_GREETING.search(sent):
                greeting_verbatim = True
            m_ex = RE_CONTRACT_EXACT_TITLE.search(sent)
            if m_ex:
                exact_title_slot = m_ex.group(1).lower()
            m_kw = RE_CONTRACT_KEYWORD_TITLE.search(sent)
            if m_kw:
                keyword_title_slot = m_kw.group(1).lower()

    # Determine 3-state exclusivity cleanly:
    # - Conflicting affirmative + negated exclusivity -> EXCLUSIVITY_UNRESOLVED
    # - Ambiguous cue without clean confirmation -> EXCLUSIVITY_UNRESOLVED
    # - Affirmative only -> EXCLUSIVITY_CONFIRMED
    # - Negated only or neither -> NO_EXCLUSIVITY
    if excl_affirm_lines and excl_neg_lines:
        excl_status = "EXCLUSIVITY_UNRESOLVED"
        excl_notes.append("CONFLICTING_AFFIRMATIVE_AND_NEGATED_EXCLUSIVITY")
    elif excl_affirm_lines:
        excl_status = "EXCLUSIVITY_CONFIRMED"
    elif excl_ambig_lines:
        excl_status = "EXCLUSIVITY_UNRESOLVED"
    else:
        excl_status = "NO_EXCLUSIVITY"

    return PublicContractV2Spec(
        raw_sha256=raw_sha,
        normalized_sha256=norm_sha,
        soft_wraps_joined=joins,
        line_map=tuple(line_map),
        exclusivity_status=excl_status,
        provider_exclusivity_required=(excl_status == "EXCLUSIVITY_CONFIRMED"),
        exclusivity_evidence_lines=tuple(sorted(set(excl_affirm_lines + excl_neg_lines + excl_ambig_lines))),
        exclusivity_notes=tuple(excl_notes),
        excluded_statuses=tuple(sorted(excl_statuses)),
        allowed_statuses=tuple(sorted(allow_statuses)),
        status_exceptions=tuple(status_exceptions),
        override_policy=override_policy,
        gating_required=gating_required,
        fallback_artifact_types=tuple(sorted(fb_set)),
        greeting_required_verbatim=greeting_verbatim,
        exact_title_slot=exact_title_slot,
        keyword_title_slot=keyword_title_slot,
        constraints=tuple(items),
    )
