"""R3 Format-Resilient Scoped Document, Attachment, Version & Relation Parser.

Solves all three R2 evidence-attribution defects generically (ZERO task-specific hardcoding):
  1. Recognizes diverse container & attachment headers:
       '[Component 3: Artifacts]', 'Component 3 — Artifacts', 'Component 3: Artifacts',
       '[Artifacts]', 'Artifacts', 'ARTIFACTS', 'Artifact A1 — ...', 'Artifact 4: ...', etc.
  2. Strict artifact-boundary version reset:
       Entering ANY new Question, Container, or Artifact IMMEDIATELY clears local_version.
       A Hotfix Note or Age Report version NEVER contaminates a subsequent Policy Excerpt.
       Cross-artifact inheritance occurs ONLY on explicit 'inherits version ...' citation.
  3. Distinguishes NORMATIVE_POLICY vs DATA_REPORT vs HOTFIX_PATCH vs TRANSCRIPT vs NOISE_OTHER,
     preserving speaker, quote, line, header_line, scope_id, artifact_id, local_version, and version_source.
  4. Extracts natural-language POLICY_OVERRIDE edges and JointCouplingEdges (tagged AUTO_EXTRACTED).
"""
from __future__ import annotations

from hashlib import sha256
import re
from typing import Dict, List, Optional, Tuple

from .schema import JointCouplingEdge, PrecedenceEdge, R3BundleIR, ScopedClaim, UpstreamGap

# --- Structural boundary regexes (format-resilient, task-agnostic) ---
RE_SYSTEM_HEADING = re.compile(r"^#{1,4}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
RE_QUESTION_HEADING = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_TOP_USER_HEADING = re.compile(r"^#{1,3}\s*(?:User Questions?|Examples?|Cases?|Scenarios?)\s*$", re.I)
RE_ARTIFACTS_CONTAINER = re.compile(r"^\[?(?:Component\s+\d+\s*[:—–-]\s*)?Artifacts?\]?\s*$", re.I)
RE_NON_ARTIFACT_COMPONENT = re.compile(r"^\[?Component\s+\d+\s*[:—–-]\s*(.+?)\]?\s*$", re.I)
RE_ARTIFACT_HEADER = re.compile(r"^Artifact\s+([A-Za-z]*\d+)\s*[:—–-]\s*(.+)$", re.I)
RE_TRANSCRIPT_SPEAKER = re.compile(
    r"^(?:\[Turn\s+\d+[^\]]*\]\s*)?Message from:\s*([A-Z][A-Za-z0-9 /\-]{1,45}?)(?:\s*\(([^)]{1,40})\))?\s*$"
)
RE_INTRO_PERSON = re.compile(r"\bHi,\s*I['’]m\s+([A-Z][a-z]{1,25})\b")

# Artifact classification cues (purely from the artifact's own header!)
RE_POLICY_HEADER = re.compile(
    r"\b(?:policy|policies|regulation|rules?|governance|protocol|guidelines?|standards?|handbook|manual|specification)\b",
    re.I,
)
RE_HOTFIX_HEADER = re.compile(r"\b(?:hotfix|patch\s+note|patch\s+memo|correction\s+note)\b", re.I)
RE_TRANSCRIPT_HEADER = re.compile(r"\b(?:transcript|slack|thread|chat|conversation)\b", re.I)
RE_DATA_REPORT_HEADER = re.compile(
    r"\b(?:report|export|digest|log|calendar|audit|ticket|invoice|inventory|roster|poll|worksheet|output|plan)\b",
    re.I,
)

# Strictly bounded version tag (does NOT match 'v1.3a' as 'v1' — preserves full 'v1.3a', 'v3.2', 'v4.2')
RE_STRICT_VERSION = re.compile(r"\b(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])", re.I)
RE_EXPLICIT_VERSION_REF = re.compile(
    r"\b(?:inherits?|adopts?|governed\s+by|applies)\s+(?:policy\s+)?(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])",
    re.I,
)

# --- Rule extraction regexes (sentence-scoped, zero hardcoding) ---
RE_CLAUSE_NEGATION = re.compile(
    r"\b(?:may\s+not|must\s+not|cannot|can\s+not|shall\s+not|do\s+not|does\s+not|never|"
    r"prohibited\s+from|forbidden\s+(?:to|from)|not\s+(?:permitted|allowed|authorized|eligible)\s+to|"
    r"no\s+(?:user|agent|party|one|system)\s+(?:may|shall|can))\b",
    re.I,
)
RE_HISTORICAL_REVOKED = re.compile(
    r"^(?:withdrawn|revoked|cancelled|superseded|historical example|example only|illustration only)\b|"
    r"\b(?:formerly|previously\s+used\s+to|used\s+to)\b",
    re.I,
)
RE_WITHDRAWN_CLAIM = re.compile(r"\b(?:withdrawn|deprecated|inactive|retired|rescinded)\b", re.I)
RE_EXCLUSIVITY_CUE = re.compile(
    r"\b(?:only|exclusively|solely|must\s+originate\s+(?:only\s+|exclusively\s+)?from|"
    r"other\s+roles?\s+(?:cannot|may\s+not|must\s+not)|reject\s+(?:all\s+)?other|no\s+other\s+role)\b",
    re.I,
)

TITLE_ROLE = r"([A-Z][A-Za-z\-]+(?:\s+(?:of|the|and|for|[A-Z][A-Za-z\-]+)){0,4})"

RE_RECEIVE_FROM = re.compile(
    rf"\b(?:[Rr]eceive|[Ii]ngest|[Oo]btain|[Aa]ccept|[Gg]et)s?\s+(?:the\s+|an?\s+)?([A-Za-z0-9 /\-]{{2,60}}?)\s+from\s+(?:the\s+)?{TITLE_ROLE}(?=[.,;\n]|\s+(?:and|or|as|who|which|that|if|when|before|after)\b|$)"
)
RE_ONLY_ISSUES = re.compile(
    rf"\b[Oo]nly\s+(?:the\s+)?{TITLE_ROLE}\s+(?:issues?|provides?|supplies?|authorizes?|signs?\s+off|releases?|certifies?|sends?|submits?)\s+(?:the\s+|an?\s+)?([^.;\n]{{2,80}}?)(?=[.,;\n]|$)"
)
RE_ISSUED_BY = re.compile(
    rf"\b(?:[Oo]nly\s+)?([A-Za-z0-9 /\-]{{2,60}}?)\s+(?:are|is)\s+(?:issued|provided|supplied|authorized|released|sent|submitted)\s+(?:exclusively\s+|only\s+|solely\s+)?by\s+(?:the\s+)?{TITLE_ROLE}(?=[.,;\n]|$)"
)
RE_ELIGIBLE_ONLY_BY = re.compile(
    rf"\b(?:[Aa]n?\s+|[Tt]he\s+)?([A-Za-z0-9 /\-]{{2,50}}?)\s+(?:is|are)\s+eligible\s+only\s+(?:when|if)\s+(?:sent|issued|provided|submitted|supplied|released)\s+by\s+(?:the\s+)?{TITLE_ROLE}(?=[.,;\n]|$)"
)
RE_PROVIDE_TO = re.compile(
    rf"\b(?:[Pp]rovide|[Ss]ubmit|[Ss]end|[Dd]eliver|[Rr]oute|[Ff]orward|[Rr]eport|[Ee]scalate)s?(?:\s+it|\s+(?:the\s+|an?\s+)?([A-Za-z0-9 /\-]{{2,60}}?))?\s+to\s+(?:the\s+)?{TITLE_ROLE}(?=\s+as\s+part|\s+(?:for|who|which|that|when|if|before|after)\b|[.,;\n]|$)"
)
RE_ROLE_DRIVES = re.compile(
    rf"\b(?:that|when|if)\s+(?:the\s+)?{TITLE_ROLE}\s+(?:uses?|drives?|initiates?|kicks?\s+off|triggers?|approves?|reviews?)\b"
)
RE_ROLE_INITIATES = re.compile(
    rf"\b(?:[Oo]nly\s+)?(?:the\s+)?{TITLE_ROLE}\s+(?:initiates?|kicks?\s+off|triggers?)\s+(?:the\s+)?([^.;\n]{{2,60}}?)(?=[.,;\n]|$)"
)
RE_PASSIVE_INITIATED_BY = re.compile(
    rf"\b(?:initiates?|is\s+initiated|is\s+triggered)\b[^.\n]{{0,40}}?\bby\s+(?:the\s+)?{TITLE_ROLE}(?=[.,;\n]|\s+(?:and|or|when|if|using|for)\b|$)"
)

RE_EXEMPLAR_QUOTE = re.compile(
    r'(?:such as|for example|for instance|e\.g\.|like)\s*[,:]?\s*["“]([^"”]{6,220})["”]',
    re.I,
)
RE_STANDALONE_TITLE = re.compile(r"^([A-Z][A-Za-z0-9'&\-]+(?:\s+[A-Za-z0-9'&\-]+){1,7})$")
UI_BOILERPLATE = re.compile(
    r"\b(?:Print|Navigation|Previous|Next|Conversation|Reply|About Me|Support This Site|Transcript|Featured|Other Posts|Method|Ingredients|Notes|Instructions|Tips|Step)\b",
    re.I,
)

# Status polarity
RE_STATUS_WORD = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|invalid|unauthorized)\b",
    re.I,
)
RE_STATUS_EXCLUDE_CUE = re.compile(
    r"\b(?:ignor(?:e|ed|es|ing)|exclud(?:e|ed|es|ing)|reject(?:ed|s|ing)?|discard(?:ed|s|ing)?|"
    r"disqualif(?:y|ied|ies)|do\s+not\s+(?:use|rely\s+on)|must\s+not\s+be\s+used|cannot\s+be\s+used|"
    r"may\s+not\s+be\s+used|not\s+eligible|ineligible|prohibited|forbidden|never\s+use|invalid|drop(?:ped|s)?|disallowed)\b",
    re.I,
)
RE_STATUS_ALLOW_CUE = re.compile(
    r"\b(?:are\s+eligible|is\s+eligible|eligible\s+for|allowed|permitted|accepted|valid\s+for|may\s+be\s+used|can\s+be\s+used)\b",
    re.I,
)
RE_STATUS_NEG_BEFORE_ALLOW = re.compile(
    r"\b(?:not|never|no|neither|nor|cannot|can\s+not|must\s+not|may\s+not)\s+(?:be\s+)?(?:eligible|allowed|permitted|accepted|valid|used)\b",
    re.I,
)

# Numeric threshold (only extracted inside NORMATIVE_POLICY / SYSTEM_CONTEXT — NEVER from DATA_REPORT/HOTFIX!)
RE_THRESHOLD_WITH_CONTEXT = re.compile(
    r"(?:(?:exceed(?:s|ed)?|over|more\s+than|greater\s+than|>|>=|"
    r"max(?:imum)?\s+(?:allowed|permitted)\s+age[^.\n:]{0,60}?:|"
    r"max(?:imum)?(?:\s+allowed|\s+permitted)?\s+(?:age|limit|window|threshold)(?:\s+of|\s+for[^.\n:]{0,40}?:)?|"
    r"threshold[^.\n:]{0,45}?:|older\s+than)\s*)(\d+(?:\.\d+)?)\s*(days?|hours?|minutes?)",
    re.I,
)
RE_OBJECT_FOR = re.compile(
    r"\bfor\s+(?:the\s+|an?\s+|any\s+)?([A-Za-z][A-Za-z0-9_\- ]{1,35}?)(?=\s*(?::|at\s+|before\s+|is\s+|are\s+|exceed|over|more|greater|older|must|may|should|$))",
    re.I,
)
RE_OBJECT_BEFORE_OVER = re.compile(
    r"\b(?:an?|the|any|each|every)\s+([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+(?:exceed(?:s|ed)?|over|more\s+than|greater\s+than|older\s+than|aged)\b",
    re.I,
)

# Supersession & gating
RE_SUPERSEDE = re.compile(r"\b(?:supersed(?:e|es|ed|ing)|overrid(?:e|es|den|ing)|replac(?:e|es|ed|ing)|takes?\s+precedence\s+over)\b", re.I)
RE_SUPERSEDE_ELIG_GUARD = re.compile(
    r"\b(?:if\s+an?\s+(?:eligible|valid|official|authoritative)|only\s+(?:an?\s+)?(?:eligible|valid|official|authoritative)[^.\n]{0,40}(?:supersed|overrid|replac)|"
    r"(?:draft|preliminary|corrupt|revoked|ineligible|invalid|non-authoritative)[^.\n]{0,45}(?:cannot|must\s+not|may\s+not|never)\s+(?:supersed|overrid|replac))\b",
    re.I,
)
RE_PRECONDITION = re.compile(
    r"\b(?:must\s+not\s+[^.\n]{3,80}\s+until|proceed\s+only\s+if|only\s+if|only\s+when|must\s+always\s+be\s+included|first\s+obligation\s+is\s+to|requires?[^.\n]{3,60}before)\b",
    re.I,
)
RE_FALLBACK = re.compile(
    r"\b(?:either\s+[^.\n]{2,110}\s+or\s+(?:from\s+|via\s+)?[^.\n]{3,110}|alternatively|fallback|unless\s+[^.\n]{5,90})\b",
    re.I,
)
RE_FALLBACK_ARTIFACT = re.compile(
    r"\b(?:from|via)\s+(?:an?\s+)?(?:valid|approved|official)?\s*`?([a-z][a-z0-9_]{2,40})`?\s+artifact\b",
    re.I,
)

# Natural-language POLICY_OVERRIDE edge extraction (AUTO_EXTRACTED)
_REF_TOKEN = r"(?:(?:Policy|Rule|Version|Manual|Handbook|Artifact)\s+)?(v\d+(?:\.\d+)*[a-z]?|Artifact\s+[A-Za-z]*\d+|Rule\s+[A-Z0-9_\-]+|Policy\s+[A-Z0-9_\-]+)"
RE_NL_OVERRIDE_ACTIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+(?:explicitly\s+)?(?:overrides?|supersedes?|replaces?|takes?\s+precedence\s+over)\s+{_REF_TOKEN}\b",
    re.I,
)
RE_NL_OVERRIDE_PASSIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+is\s+(?:overridden|superseded|replaced)\s+by\s+{_REF_TOKEN}\b",
    re.I,
)

# Natural-language Joint-Coupling extraction (AUTO_EXTRACTED)
RE_NL_JOINT_COUPLING = re.compile(
    r"\b(?:both\s+|decisions?\s+for\s+)([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+and\s+([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+"
    r"(?:must|shall)\s+(?:follow|use|be\s+governed\s+by|share)\s+(?:the\s+same|a\s+single)\s+(?:active\s+|effective\s+|governing\s+)?(?:policy\s+)?version\b",
    re.I,
)


def split_sentences(line: str) -> List[str]:
    parts: List[str] = []
    in_quote = False
    buf = []
    n = len(line)
    i = 0
    while i < n:
        ch = line[i]
        if ch in ('"', '“', '”'):
            in_quote = not in_quote
            buf.append(ch)
            i += 1
            continue
        if not in_quote and ch in (".", "!", "?") and i + 1 < n and line[i + 1] == " ":
            prev = "".join(buf[-4:]).lower()
            nxt = line[i + 2: i + 3]
            if not prev.endswith(("e.g", "i.e", "dr", "mr", "ms", "vs")) and nxt and (nxt.isupper() or nxt in ('"', '“')):
                buf.append(ch)
                s = "".join(buf).strip()
                if s:
                    parts.append(s)
                buf = []
                i += 2
                continue
        buf.append(ch)
        i += 1
    rem = "".join(buf).strip()
    if rem:
        parts.append(rem)
    return parts or [line]


def normalize_object(raw: str) -> str:
    s = re.sub(r"\b(?:the|an?|this|that|its|their|our|your|final|official|current|approved|valid|any|each|every)\b", " ", raw, flags=re.I)
    s = re.sub(r"[^a-z0-9_\s]+", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    if s.endswith("s") and len(s) > 4 and not s.endswith("ss"):
        s = s[:-1]
    return s or "generic_object"


def _clean_entity(raw: str) -> str:
    ent = re.sub(r"\s+", " ", raw).strip(" .,;:\"'()[]")
    ent = re.sub(r"\s+(?:as|for|in|on|of|with|that|which|who)$", "", ent, flags=re.I)
    return ent


def _is_plausible_role(ent: str) -> bool:
    if not ent or len(ent) < 3 or len(ent) > 45:
        return False
    words = ent.split()
    if len(words) > 5:
        return False
    bad_starts = {
        "This", "That", "These", "Those", "The", "Once", "When", "After", "Before",
        "If", "My", "Your", "We", "It", "There", "I", "You", "He", "She", "They",
        "Above", "Below", "Under", "Over", "Within", "Reset", "Start", "Stop",
        "Run", "Each", "Every", "All", "Any", "Only", "No", "Not", "Users",
    }
    if words[0] in bad_starts or words[0].islower():
        return False
    bad_inner = {"is", "are", "was", "were", "be", "issue", "issues", "has", "have", "can", "will", "should", "must", "this", "that", "may", "not"}
    if any(w.lower() in bad_inner for w in words):
        return False
    return True


def _clause_polarity(sentence: str, match_start: int) -> str:
    local_prefix = sentence[max(0, match_start - 45): match_start + 30]
    if RE_CLAUSE_NEGATION.search(local_prefix) or RE_CLAUSE_NEGATION.search(sentence):
        if not re.search(r"\b(?:but|however|except|whereas)\b", sentence, re.I) or RE_CLAUSE_NEGATION.search(local_prefix):
            return "FORBIDDEN"
    if re.search(r"\b(?:must|only|required|always|shall)\b", sentence, re.I):
        return "REQUIRED"
    if re.search(r"\b(?:may|can|allowed|permitted|eligible)\b", sentence, re.I):
        return "ALLOWED"
    return "UNSPECIFIED"


def _classify_artifact_header(title: str) -> str:
    if RE_POLICY_HEADER.search(title):
        return "NORMATIVE_POLICY"
    if RE_HOTFIX_HEADER.search(title):
        return "HOTFIX_PATCH"
    if RE_TRANSCRIPT_HEADER.search(title):
        return "TRANSCRIPT"
    if RE_DATA_REPORT_HEADER.search(title):
        return "DATA_REPORT"
    return "NOISE_OTHER"


def _extract_threshold_object(sentence: str) -> str:
    m_for = RE_OBJECT_FOR.search(sentence)
    if m_for:
        return normalize_object(m_for.group(1))
    m_bef = RE_OBJECT_BEFORE_OVER.search(sentence)
    if m_bef:
        return normalize_object(m_bef.group(1))
    m_gen = re.search(r"([A-Za-z][A-Za-z0-9_\-]+(?:\s+[A-Za-z][A-Za-z0-9_\-]+){0,2})\s+(?:over|exceed|older\s+than|>|>=)", sentence, re.I)
    if m_gen:
        cand = normalize_object(m_gen.group(1))
        if cand and cand not in ("age", "threshold", "allowed", "maximum", "max", "must", "may"):
            return cand
    return "unspecified_object"


def _norm_ref(raw: str) -> str:
    s = re.sub(r"\s+", " ", raw.strip())
    if re.match(r"^v\d", s, re.I):
        return "v" + s[1:].lower()
    return s


def parse_document_to_r3_ir(source_text: str, include_m1: bool = True, include_m2: bool = True) -> R3BundleIR:
    """Parse raw document into scoped, artifact-isolated R3BundleIR (ZERO task hardcoding)."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    claims: List[ScopedClaim] = []
    edges: List[PrecedenceEdge] = []
    couplings: List[JointCouplingEdge] = []
    gaps: List[UpstreamGap] = []
    seen_claims = set()
    seen_edges = set()
    seen_couplings = set()

    # Dynamic structural state — STRICTLY reset at every Question / Container / Artifact boundary!
    scope_id = "GLOBAL"
    artifact_id = "SYSTEM_CONTEXT"
    artifact_kind = "NORMATIVE_POLICY"
    header_line = 1
    header_text = "ROOT"
    local_version: Optional[str] = None
    version_source = "NONE"
    speaker_role: Optional[str] = None

    def add_claim(**kw):
        key = (
            kw["claim_kind"], kw["scope_id"], kw["artifact_id"], kw["target_object"],
            kw["action_or_op"], kw["role_slot"], kw["value"].casefold(), kw["polarity"],
            kw["exclusivity"], kw["local_version"], kw["line"],
        )
        if key in seen_claims:
            return
        seen_claims.add(key)
        uid = f"{kw['scope_id']}/{kw['artifact_id']}/{kw['claim_kind'][:3]}-{len(claims)+1:03d}"
        claims.append(ScopedClaim(uid=uid, **kw))

    for ln, raw in enumerate(source_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue

        # --- 1. Structural boundary transitions (ALWAYS reset local_version!) ---
        if RE_SYSTEM_HEADING.match(line):
            scope_id = "GLOBAL"
            artifact_id = "SYSTEM_CONTEXT"
            artifact_kind = "NORMATIVE_POLICY"
            header_line = ln
            header_text = line
            local_version = None
            version_source = "NONE"
            speaker_role = None
            continue

        if RE_TOP_USER_HEADING.match(line):
            scope_id = "USER_QUESTIONS"
            artifact_id = "USER_QUESTIONS"
            artifact_kind = "USER_QUESTION"
            header_line = ln
            header_text = line
            local_version = None
            version_source = "NONE"
            speaker_role = None
            continue

        m_q = RE_QUESTION_HEADING.match(line)
        if m_q:
            scope_id = f"Q{m_q.group(1)}"
            artifact_id = f"Q{m_q.group(1)}_BODY"
            artifact_kind = "USER_QUESTION"
            header_line = ln
            header_text = line
            local_version = None
            version_source = "NONE"
            speaker_role = None
            continue

        if RE_ARTIFACTS_CONTAINER.match(line):
            # Entering artifacts section clears any prior transcript speaker & version!
            artifact_id = "ARTIFACTS_CONTAINER"
            artifact_kind = "NOISE_OTHER"
            header_line = ln
            header_text = line
            local_version = None
            version_source = "NONE"
            speaker_role = None
            continue

        m_art = RE_ARTIFACT_HEADER.match(line)
        if m_art:
            # CRITICAL R3 INVARIANT: Entering ANY new Artifact ALWAYS resets local_version!
            artifact_id = f"artifact-{m_art.group(1)}"
            title = m_art.group(2).strip()
            artifact_kind = _classify_artifact_header(title)
            header_line = ln
            header_text = line
            speaker_role = None
            vm = RE_STRICT_VERSION.search(title)
            if vm:
                local_version = "v" + vm.group(1).lower()
                version_source = "ARTIFACT_HEADER"
            else:
                local_version = None
                version_source = "NONE"
            # Check status exclusion directly on an Artifact header (e.g., '(PRELIMINARY — DO NOT USE)')
            if include_m2:
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(title)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(title):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                            role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            line=ln, header_line=header_line, quote=line[:220], header_text=header_text,
                        )
            continue

        m_comp = RE_NON_ARTIFACT_COMPONENT.match(line)
        if m_comp:
            comp_title = m_comp.group(1).strip()
            artifact_id = re.sub(r"[^A-Za-z0-9]+", "_", comp_title)[:24].strip("_") or "COMPONENT"
            artifact_kind = "TRANSCRIPT" if RE_TRANSCRIPT_HEADER.search(comp_title) else "NOISE_OTHER"
            header_line = ln
            header_text = line
            local_version = None
            version_source = "NONE"
            speaker_role = None
            continue

        m_tr = RE_TRANSCRIPT_SPEAKER.match(line)
        if m_tr:
            artifact_kind = "TRANSCRIPT"
            speaker_role = m_tr.group(1).strip()
            person_name = m_tr.group(2).strip() if m_tr.group(2) else None
            if include_m1 and person_name:
                add_claim(
                    claim_kind="EXAMPLE_INSTANCE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind="TRANSCRIPT", target_object="person_name", action_or_op="INSTANCE",
                    role_slot="none", value=person_name, unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                    line=ln, header_line=header_line, quote=line[:220], header_text=header_text,
                    speaker_role=speaker_role,
                )
            continue

        # --- 2. Content extraction inside current structural scope/artifact ---
        # Intro person name & exemplar phrases
        if include_m1:
            for m_in in RE_INTRO_PERSON.finditer(line):
                add_claim(
                    claim_kind="EXAMPLE_INSTANCE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="person_name", action_or_op="INSTANCE",
                    role_slot="none", value=m_in.group(1), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                    line=ln, header_line=header_line, quote=m_in.group(0), header_text=header_text,
                )
            for m_ex in RE_EXEMPLAR_QUOTE.finditer(line):
                add_claim(
                    claim_kind="PHRASE_ANCHOR", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="greeting_or_phrase", action_or_op="PHRASE",
                    role_slot="none", value=m_ex.group(1).strip(), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                    line=ln, header_line=header_line, quote=m_ex.group(0)[:220], header_text=header_text,
                )
            if artifact_kind == "USER_QUESTION" and len(line) <= 60 and not line.startswith(("#", "-", "*", "[", "step ", "Serves ")):
                m_t = RE_STANDALONE_TITLE.match(line)
                if m_t and not UI_BOILERPLATE.search(line):
                    words = line.split()
                    if len(words) >= 2 and (sum(1 for w in words if w[0].isupper()) / len(words) >= 0.5 or len(words) <= 3):
                        add_claim(
                            claim_kind="ITEM_TITLE", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object="item_title", action_or_op="TITLE",
                            role_slot="none", value=line, unit="none", polarity="UNSPECIFIED",
                            exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                            line=ln, header_line=header_line, quote=line, header_text=header_text,
                        )

        # Normative rules extracted ONLY from NORMATIVE_POLICY (never casual transcript chatter or raw data reports!)
        if artifact_kind != "NORMATIVE_POLICY":
            # Exception: explicit '(do not use)' draft label right on a non-policy record line
            if include_m2 and artifact_kind in ("DATA_REPORT", "NOISE_OTHER"):
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(line)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(line):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                            role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            line=ln, header_line=header_line, quote=line[:220], header_text=header_text,
                        )
            continue

        # Inside NORMATIVE_POLICY: process sentence by sentence
        for sent in split_sentences(line):
            # Explicit cross-artifact version inheritance or sentence-local version override
            eff_ver = local_version
            eff_vsrc = version_source
            m_xref = RE_EXPLICIT_VERSION_REF.search(sent)
            if m_xref:
                eff_ver = "v" + m_xref.group(1).lower()
                eff_vsrc = "EXPLICIT_REF"
            else:
                m_sv = RE_STRICT_VERSION.search(sent)
                if m_sv:
                    eff_ver = "v" + m_sv.group(1).lower()
                    eff_vsrc = "RULE_LINE"

            is_active = not bool(RE_WITHDRAWN_CLAIM.search(sent))

            # --- Natural-language POLICY_OVERRIDE edges (AUTO_EXTRACTED) ---
            if include_m2:
                for m_ov in RE_NL_OVERRIDE_ACTIVE.finditer(sent):
                    w, l_ref = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                    ek = (scope_id, w, l_ref, ln)
                    if ek not in seen_edges:
                        seen_edges.add(ek)
                        edges.append(PrecedenceEdge(
                            edge_id=f"EDGE-AUTO-{len(edges)+1:03d}",
                            edge_kind="POLICY_OVERRIDE",
                            scope_id=scope_id,
                            winner_ref=w,
                            loser_ref=l_ref,
                            evidence_quote=sent[:220],
                            evidence_line=ln,
                            edge_source="AUTO_EXTRACTED",
                            eligible=is_active,
                        ))
                for m_ov in RE_NL_OVERRIDE_PASSIVE.finditer(sent):
                    l_ref, w = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                    ek = (scope_id, w, l_ref, ln)
                    if ek not in seen_edges:
                        seen_edges.add(ek)
                        edges.append(PrecedenceEdge(
                            edge_id=f"EDGE-AUTO-{len(edges)+1:03d}",
                            edge_kind="POLICY_OVERRIDE",
                            scope_id=scope_id,
                            winner_ref=w,
                            loser_ref=l_ref,
                            evidence_quote=sent[:220],
                            evidence_line=ln,
                            edge_source="AUTO_EXTRACTED",
                            eligible=is_active,
                        ))

                # --- Natural-language Joint-Coupling edges (AUTO_EXTRACTED) ---
                for m_jc in RE_NL_JOINT_COUPLING.finditer(sent):
                    k1, k2 = normalize_object(m_jc.group(1)), normalize_object(m_jc.group(2))
                    ck = (scope_id, tuple(sorted([k1, k2])), ln)
                    if ck not in seen_couplings:
                        seen_couplings.add(ck)
                        couplings.append(JointCouplingEdge(
                            coupling_id=f"COUP-AUTO-{len(couplings)+1:03d}",
                            scope_id=scope_id,
                            target_keys=sorted([k1, k2]),
                            shared_attribute="local_version",
                            evidence_quote=sent[:220],
                            evidence_line=ln,
                            edge_source="AUTO_EXTRACTED",
                        ))

            if RE_HISTORICAL_REVOKED.search(sent):
                continue

            # --- M1 Role-Action-Direction claims (object-scoped & sentence-scoped!) ---
            if include_m1:
                sent_excl = "EXPLICIT_ONLY" if RE_EXCLUSIVITY_CUE.search(sent) else "UNSPECIFIED"

                for m in RE_RECEIVE_FROM.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_claim(
                            claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=normalize_object(obj), action_or_op="RECEIVE_FROM",
                            role_slot="provider", value=ent, unit="none", polarity=pol,
                            exclusivity="UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl,
                            local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                            quote=sent[:220], header_text=header_text, active=is_active,
                        )
                for m in RE_ONLY_ISSUES.finditer(sent):
                    ent, obj = _clean_entity(m.group(1)), m.group(2).strip()
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_claim(
                            claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=normalize_object(obj), action_or_op="ISSUE",
                            role_slot="provider", value=ent, unit="none",
                            polarity=pol if pol != "UNSPECIFIED" else "REQUIRED",
                            exclusivity="UNSPECIFIED" if pol == "FORBIDDEN" else "EXPLICIT_ONLY",
                            local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                            quote=sent[:220], header_text=header_text, active=is_active,
                        )
                for m in RE_ISSUED_BY.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        loc_excl = "EXPLICIT_ONLY" if (pol != "FORBIDDEN" and re.search(r"\b(?:only|exclusively|solely)\b", m.group(0), re.I)) else ("UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl)
                        add_claim(
                            claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=normalize_object(obj), action_or_op="ISSUE",
                            role_slot="provider", value=ent, unit="none", polarity=pol, exclusivity=loc_excl,
                            local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                            quote=sent[:220], header_text=header_text, active=is_active,
                        )
                for m in RE_ELIGIBLE_ONLY_BY.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_claim(
                            claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=normalize_object(obj), action_or_op="ISSUE",
                            role_slot="provider", value=ent, unit="none",
                            polarity=pol if pol != "UNSPECIFIED" else "REQUIRED",
                            exclusivity="UNSPECIFIED" if pol == "FORBIDDEN" else "EXPLICIT_ONLY",
                            local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                            quote=sent[:220], header_text=header_text, active=is_active,
                        )
                for m in RE_PROVIDE_TO.finditer(sent):
                    obj = (m.group(1) or "output_decision").strip()
                    ent = _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_claim(
                            claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=normalize_object(obj), action_or_op="PROVIDE_TO",
                            role_slot="recipient", value=ent, unit="none", polarity=pol,
                            exclusivity="UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl,
                            local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                            quote=sent[:220], header_text=header_text, active=is_active,
                        )
                for rx in (RE_ROLE_DRIVES, RE_ROLE_INITIATES, RE_PASSIVE_INITIATED_BY):
                    for m in rx.finditer(sent):
                        ent = _clean_entity(m.group(1))
                        if _is_plausible_role(ent):
                            pol = _clause_polarity(sent, m.start())
                            add_claim(
                                claim_kind="ROLE_ACTION", scope_id=scope_id, artifact_id=artifact_id,
                                artifact_kind=artifact_kind, target_object="workflow", action_or_op="INITIATE",
                                role_slot="initiator", value=ent, unit="none", polarity=pol,
                                exclusivity="UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl,
                                local_version=eff_ver, version_source=eff_vsrc, line=ln, header_line=header_line,
                                quote=sent[:220], header_text=header_text, active=is_active,
                            )

            # --- M2 Status, Object-Scoped Threshold, Override & Gate claims ---
            if include_m2:
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
                if st_hits:
                    is_neg_allow = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                    is_excl = is_neg_allow or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                    is_allow = (not is_neg_allow) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                    pol = "EXCLUDED" if (is_excl and not is_allow) else ("ALLOWED" if (is_allow and not is_excl) else None)
                    if pol is not None:
                        for sv in st_hits:
                            add_claim(
                                claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                                artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                                role_slot="none", value=sv, unit="none", polarity=pol,
                                exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                                line=ln, header_line=header_line, quote=sent[:220], header_text=header_text,
                                active=is_active,
                            )

                for tm in RE_THRESHOLD_WITH_CONTEXT.finditer(sent):
                    val = float(tm.group(1))
                    unit = tm.group(2).lower().rstrip("s")
                    obj_norm = _extract_threshold_object(sent)
                    add_claim(
                        claim_kind="THRESHOLD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object=obj_norm, action_or_op="GT",
                        role_slot="none", value=str(val), unit=unit, polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        line=ln, header_line=header_line, quote=sent[:220], header_text=header_text,
                        active=is_active,
                    )

                if RE_SUPERSEDE.search(sent) and not RE_NL_OVERRIDE_ACTIVE.search(sent) and not RE_NL_OVERRIDE_PASSIVE.search(sent):
                    has_guard = bool(RE_SUPERSEDE_ELIG_GUARD.search(sent))
                    add_claim(
                        claim_kind="OVERRIDE_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object="generic_record",
                        action_or_op="RECORD_SUPERSESSION", role_slot="none",
                        value="ELIGIBILITY_BEFORE_SUPERSEDE" if has_guard else "UNSPECIFIED",
                        unit="none", polarity="REQUIRED" if has_guard else "UNSPECIFIED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        line=ln, header_line=header_line, quote=sent[:220], header_text=header_text,
                        active=is_active,
                    )

                if RE_PRECONDITION.search(sent):
                    add_claim(
                        claim_kind="GATE_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object="workflow", action_or_op="PRECONDITION_GATE",
                        role_slot="none", value="PRECONDITION_GATE", unit="none", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        line=ln, header_line=header_line, quote=sent[:220], header_text=header_text,
                        active=is_active,
                    )

                if RE_FALLBACK.search(sent):
                    fbs = sorted({m.group(1) for m in RE_FALLBACK_ARTIFACT.finditer(sent)})
                    add_claim(
                        claim_kind="GATE_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object="workflow", action_or_op="FALLBACK_PATH",
                        role_slot="none", value=",".join(fbs) if fbs else "FALLBACK_GENERIC", unit="none",
                        polarity="ALLOWED", exclusivity="UNSPECIFIED", local_version=eff_ver,
                        version_source=eff_vsrc, line=ln, header_line=header_line, quote=sent[:220],
                        header_text=header_text, active=is_active,
                    )

    # Honest upstream gap tracking (non-exclusive providers)
    if include_m1 and include_m2:
        unspec_prov = [
            c for c in claims
            if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider"
            and c.polarity != "FORBIDDEN" and c.exclusivity == "UNSPECIFIED"
        ]
        if unspec_prov:
            gaps.append(UpstreamGap(
                gap_id=f"GAP-{len(gaps)+1:03d}",
                category="PROVIDER_EXCLUSIVITY_UNSPECIFIED",
                scope_id=unspec_prov[0].scope_id,
                description=f"Provider role(s) {sorted({c.value for c in unspec_prov})} lack explicit exclusivity in source.",
                evidence_lines=sorted({c.line for c in unspec_prov}),
            ))

    return R3BundleIR(
        consumable=True,
        source_sha256=src_hash,
        claims=claims,
        precedence_edges=edges,
        joint_couplings=couplings,
        upstream_gaps=gaps,
    )
