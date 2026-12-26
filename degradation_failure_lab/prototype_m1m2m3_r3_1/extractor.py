"""R3.1 General Real-Document Scoped Extractor (ZERO task/entity/number/line hardcoding).

New real-document capabilities (all purely structural & linguistic):
  1. Distinct artifact typing (NEVER disguises data packets or logs as policies!):
       - NORMATIVE_POLICY (policy/regulation/rules/governance/protocol/guidelines/directive/manual/handbook)
       - DATA_PACKET (packet/recalibration/summary/dataset/metrics with '- key: value' lines)
       - EVENT_LOG (timestamped status log entries: '- YYYY-MM-DD HH:MM: <STATUS> ...')
       - DECISION_PACKAGE (decision package with 'Header: ...' event/attempt scope & status tag)
       - HOTFIX_PATCH / DATA_REPORT / TRANSCRIPT / NOISE_OTHER
  2. Real relation extraction with explicit polarity (AFFIRMATIVE vs DENIED) & conditions ('Only if <cond>, ...'):
       - Elided-subject cross-line supersession inside DATA_PACKET: '- instruction: supersedes v1' -> subject completed from enclosing artifact's local_version (DATA_UPDATE).
       - Explicit numeric percentage cap & cap-override inside NORMATIVE_POLICY: 'No more than X% ...' + 'Y% cap ... superseded by the X% cap' (POLICY_OVERRIDE).
       - Timestamped event-log status supersession inside EVENT_LOG: '<STATUS> supersedes earlier entries' -> links to earlier timestamped statuses in same log (LOG_STATUS_UPDATE).
       - Same-event/same-attempt record replacement inside DECISION_PACKAGE: 'This package supersedes any prior versions for this attempt' -> bound strictly to parsed event_scope (RECORD_SUPERSESSION).
       - Standard explicit version override: 'Version vX overrides Version vY' (with denial & conditional capture!).
       - Explicit cross-decision joint-version coupling: 'Both X and Y must follow the same active policy version.'
"""
from __future__ import annotations

from hashlib import sha256
import re
from typing import Dict, List, Optional, Tuple

from .schema import JointCouplingEdge, PrecedenceEdge, R31BundleIR, ScopedClaim

# --- Structural headings ---
RE_SYSTEM_HEADING = re.compile(r"^#{1,4}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
RE_QUESTION_HEADING = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_TOP_USER_HEADING = re.compile(r"^#{1,3}\s*(?:User Questions?|Examples?|Cases?|Scenarios?)\s*$", re.I)
RE_ARTIFACTS_CONTAINER = re.compile(r"^\[?(?:Component\s+\d+\s*[:—–-]\s*)?Artifacts?\]?\s*$", re.I)
RE_NON_ARTIFACT_COMPONENT = re.compile(r"^\[?Component\s+\d+\s*[:—–-]\s*(.+?)\]?\s*$", re.I)
RE_ARTIFACT_HEADER = re.compile(r"^Artifact\s+([A-Za-z]*\d+[A-Za-z]?)\s*[:—–-]\s*(.+)$", re.I)
RE_TRANSCRIPT_SPEAKER = re.compile(
    r"^(?:\[Turn\s+\d+[^\]]*\]\s*)?Message from:\s*([A-Z][A-Za-z0-9 /\-]{1,45}?)(?:\s*\(([^)]{1,40})\))?\s*$"
)
RE_INTRO_PERSON = re.compile(r"\bHi,\s*I['’]m\s+([A-Z][a-z]{1,25})\b")

# Artifact family classification (purely from artifact title, NEVER disguising packets/logs as policies!)
RE_DECISION_PKG_HEADER = re.compile(r"\b(?:decision\s+package|vote\s+package|adjudication\s+package)\b", re.I)
RE_EVENT_LOG_HEADER = re.compile(r"\b(?:log|timeline|audit\s+trail|event\s+history)\b", re.I)
RE_DATA_PACKET_HEADER = re.compile(r"\b(?:packet|recalibration|telemetry|readings?|sensor\s+data|measurements?|snapshot)\b", re.I)
RE_POLICY_HEADER = re.compile(
    r"\b(?:policy|policies|regulation|rules?|governance|protocol|guidelines?|standards?|handbook|manual|specification|directive|charter|mandate)\b",
    re.I,
)
RE_HOTFIX_HEADER = re.compile(r"\b(?:hotfix|patch\s+note|patch\s+memo|correction\s+note)\b", re.I)
RE_TRANSCRIPT_HEADER = re.compile(r"\b(?:transcript|slack|thread|chat|conversation)\b", re.I)
RE_DATA_REPORT_HEADER = re.compile(
    r"\b(?:report|export|digest|calendar|ticket|invoice|inventory|roster|poll|worksheet|output|plan)\b",
    re.I,
)

# Strictly bounded version tag
RE_STRICT_VERSION = re.compile(r"\b(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])", re.I)
RE_EXPLICIT_VERSION_REF = re.compile(
    r"\b(?:inherits?|adopts?|governed\s+by|applies)\s+(?:policy\s+)?(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])",
    re.I,
)

# Denial & conditional edge modifiers
RE_EDGE_DENIAL = re.compile(
    r"\b(?:it\s+is\s+(?:false|not\s+true|incorrect)\s+that|does\s+not\s+(?:override|supersede|replace)|"
    r"do\s+not\s+(?:override|supersede|replace)|must\s+not\s+(?:override|supersede|replace)|"
    r"cannot\s+(?:override|supersede|replace)|never\s+(?:overrides?|supersedes?|replaces?)|"
    r"not\s+(?:overridden|superseded|replaced)\s+by|fails?\s+to\s+(?:override|supersede))\b",
    re.I,
)
RE_EDGE_CONDITION = re.compile(
    r"(?:^|;\s*)(?:only\s+if|provided\s+that|assuming\s+that|when\s+and\s+only\s+when|if)\s+([^,;.\n]{3,80}?)(?:,|\s+then\b)",
    re.I,
)
RE_TRAILING_CONDITION = re.compile(
    r"\b(?:only\s+if|provided\s+that|when\s+and\s+only\s+when)\s+([^.;\n]{3,80}?)(?:[.;\n]|$)",
    re.I,
)

# Clause negation / historical / withdrawn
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

RE_EXEMPLAR_QUOTE = re.compile(r'(?:such as|for example|for instance|e\.g\.|like)\s*[,:]?\s*["“]([^"”]{6,220})["”]', re.I)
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

# Thresholds (time units + percentage caps!)
RE_THRESHOLD_TIME = re.compile(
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

# General percentage cap rules & explicit numeric cap override (e.g. 'No more than X% from group', 'Y% cap ... superseded by the X% cap')
RE_PERCENT_CAP_DECL = re.compile(
    r"\b(?:no\s+more\s+than|at\s+most|max(?:imum)?(?:\s+of)?|cap(?:ped)?\s+(?:at|of)|up\s+to)\s*(\d+(?:\.\d+)?)\s*%\s*(?:from|of|on|for)?\s*([A-Za-z][A-Za-z0-9\- ]{1,40})?",
    re.I,
)
RE_PERCENT_CAP_MENTION = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)(?:\s+(?:on|for|from)\s+([A-Za-z][A-Za-z0-9\- ]{1,35}))?",
    re.I,
)
RE_PERCENT_CAP_SUPERSEDED = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)[^.\n]{0,120}?\b(?:superseded|overridden|replaced)\s+by\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)?",
    re.I,
)
RE_PERCENT_CAP_SUPERSEDES = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)[^.\n]{0,80}?\b(?:supersedes?|overrides?|replaces?)\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)?",
    re.I,
)

# Data-packet key-value lines & elided-subject supersession ('- instruction: supersedes v1')
RE_KV_LINE = re.compile(r"^[-*]\s*([A-Za-z][A-Za-z0-9_]{1,35})\s*:\s*(.+)$")
RE_ELIDED_SUPERSEDES = re.compile(
    r"^(?:[-*]\s*)?(?:(?:instruction|note|status|update|directive|action)\s*:\s*)?(?:this\s+(?:packet|artifact|record|version|recalibration|update)\s+)?(?:supersedes?|overrides?|replaces?)\s+(?:the\s+)?(?:version\s+)?(v\d+(?:\.\d+)*[a-z]?|artifact\s+[A-Za-z]*\d+)\b",
    re.I,
)

# Event-log timestamped status entries & log-status supersession
RE_LOG_TIMESTAMP_ENTRY = re.compile(
    r"^[-*]\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?)\s*:\s*([A-Z][A-Z0-9 _\-]{1,25}?)(?=\s*[.,;(\n]|\s+(?:for|pending|reasons?|action)\b|$)"
)
RE_LOG_STATUS_SUPERSEDES = re.compile(
    r"\b([A-Z][A-Z0-9_\-]+(?:\s+[A-Z][A-Z0-9_\-]+)?)\s+(?:supersedes?|overrides?|replaces?)\s+(?:all\s+)?(?:earlier|prior|previous)\s+(?:entries|records|statuses|logs|notes)\b"
)

# Decision-package header metadata & same-attempt/same-event replacement
RE_DECISION_PKG_HEADER_LINE = re.compile(r"^Header\s*:\s*(.+)$", re.I)
RE_ATTEMPT_SCOPE = re.compile(r"\b(Attempt\s+\d+|Trial\s+\d+|Round\s+\d+|Session\s+\d+|Batch\s+[A-Za-z0-9\-]+)\b", re.I)
RE_PKG_SELF_SUPERSEDES = re.compile(
    r"\bthis\s+(?:package|packet|record|submission)\s+(?:supersedes?|overrides?|replaces?)\s+(?:any\s+|all\s+)?(?:prior|previous|earlier)\s+(?:versions?|packages?|records?)(?:\s+for\s+this\s+(attempt|event|trial|round|session|batch))?\b",
    re.I,
)

# Natural-language version override & joint coupling
_REF_TOKEN = r"(?:(?:Policy|Rule|Version|Manual|Handbook|Artifact)\s+)?(v\d+(?:\.\d+)*[a-z]?|Artifact\s+[A-Za-z]*\d+|Rule\s+[A-Z0-9_\-]+|Policy\s+[A-Z0-9_\-]+)"
RE_NL_OVERRIDE_ACTIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+(?:explicitly\s+)?(?:overrides?|supersedes?|replaces?|takes?\s+precedence\s+over)\s+{_REF_TOKEN}\b",
    re.I,
)
RE_NL_OVERRIDE_PASSIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+is\s+(?:overridden|superseded|replaced)\s+by\s+{_REF_TOKEN}\b",
    re.I,
)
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
    s = re.sub(r"\b(?:the|an?|this|that|its|their|our|your|final|official|current|approved|valid|any|each|every|works?)\b", " ", raw, flags=re.I)
    s = re.sub(r"[^a-z0-9_\s]+", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    if s.endswith("s") and len(s) > 4 and not s.endswith(("ss", "us", "is")):
        s = s[:-1]
    return s or "generic_object"


def normalize_condition(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    c = re.sub(r"\s+", " ", raw.strip(" .,;:\"'")).lower()
    return c or None


def _extract_edge_condition(sent: str) -> Optional[str]:
    m1 = RE_EDGE_CONDITION.search(sent)
    if m1:
        return normalize_condition(m1.group(1))
    m2 = RE_TRAILING_CONDITION.search(sent)
    if m2:
        return normalize_condition(m2.group(1))
    return None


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
    if RE_DECISION_PKG_HEADER.search(title):
        return "DECISION_PACKAGE"
    if RE_EVENT_LOG_HEADER.search(title) and not RE_POLICY_HEADER.search(title):
        return "EVENT_LOG"
    if RE_DATA_PACKET_HEADER.search(title) and not RE_POLICY_HEADER.search(title):
        return "DATA_PACKET"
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


def parse_document_r31(source_text: str, include_m1: bool = True, include_m2: bool = True) -> R31BundleIR:
    """Parse real or synthetic source document into typed R3.1 claims, polarized/conditional edges & couplings."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    claims: List[ScopedClaim] = []
    edges: List[PrecedenceEdge] = []
    couplings: List[JointCouplingEdge] = []
    seen_claims, seen_edges, seen_couplings = set(), set(), set()

    scope_id = "GLOBAL"
    artifact_id = "SYSTEM_CONTEXT"
    artifact_kind = "NORMATIVE_POLICY"
    header_line = 1
    local_version: Optional[str] = None
    version_source = "NONE"
    artifact_event_scope: Optional[str] = None
    artifact_status_tag: Optional[str] = None
    # Track entries within current artifact for log-status & package-header linking
    log_entries_in_artifact: List[Tuple[str, str, str]] = []  # (uid, status_token, timestamp)
    pkg_records_in_scope: Dict[str, List[Tuple[str, Optional[str], Optional[str]]]] = {}  # scope_id -> [(uid, event_scope, status_tag)]
    last_pct_target_in_artifact: Optional[str] = None

    def add_claim(**kw) -> str:
        key = (
            kw["claim_kind"], kw["scope_id"], kw["artifact_id"], kw["target_object"],
            kw["action_or_op"], kw["role_slot"], kw["value"].casefold(), kw["polarity"],
            kw["exclusivity"], kw["local_version"], kw.get("event_scope"), kw["line"],
        )
        if key in seen_claims:
            return ""
        seen_claims.add(key)
        uid = f"{kw['scope_id']}/{kw['artifact_id']}/{kw['claim_kind'][:3]}-{len(claims)+1:03d}"
        claims.append(ScopedClaim(uid=uid, **kw))
        return uid

    def add_edge(
        edge_kind: str, e_scope: str, target_obj: str, winner: str, loser: str,
        polarity: str, cond: Optional[str], ev_scope: Optional[str], quote: str, ln: int,
        edge_source: str = "AUTO_EXTRACTED", eligible: bool = True,
    ):
        ek = (edge_kind, e_scope, target_obj, winner.casefold(), loser.casefold(), polarity, cond, ev_scope, ln)
        if ek in seen_edges:
            return
        seen_edges.add(ek)
        edges.append(PrecedenceEdge(
            edge_id=f"EDGE-AUTO-{len(edges)+1:03d}",
            edge_kind=edge_kind, scope_id=e_scope, target_object=target_obj,
            winner_ref=winner, loser_ref=loser, polarity=polarity, condition=cond,
            event_scope=ev_scope, evidence_quote=quote[:220], evidence_line=ln,
            edge_source=edge_source, eligible=eligible,
        ))

    def reset_artifact_state():
        nonlocal local_version, version_source, artifact_event_scope, artifact_status_tag, log_entries_in_artifact, last_pct_target_in_artifact
        local_version = None
        version_source = "NONE"
        artifact_event_scope = None
        artifact_status_tag = None
        log_entries_in_artifact = []
        last_pct_target_in_artifact = None

    for ln, raw in enumerate(source_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue

        # --- 1. Structural boundary transitions ---
        if RE_SYSTEM_HEADING.match(line):
            scope_id, artifact_id, artifact_kind, header_line = "GLOBAL", "SYSTEM_CONTEXT", "NORMATIVE_POLICY", ln
            reset_artifact_state()
            continue

        if RE_TOP_USER_HEADING.match(line):
            scope_id, artifact_id, artifact_kind, header_line = "USER_QUESTIONS", "USER_QUESTIONS", "USER_QUESTION", ln
            reset_artifact_state()
            continue

        m_q = RE_QUESTION_HEADING.match(line)
        if m_q:
            scope_id, artifact_id, artifact_kind, header_line = f"Q{m_q.group(1)}", f"Q{m_q.group(1)}_BODY", "USER_QUESTION", ln
            reset_artifact_state()
            continue

        if RE_ARTIFACTS_CONTAINER.match(line):
            artifact_id, artifact_kind, header_line = "ARTIFACTS_CONTAINER", "NOISE_OTHER", ln
            reset_artifact_state()
            continue

        m_art = RE_ARTIFACT_HEADER.match(line)
        if m_art:
            reset_artifact_state()
            artifact_id = f"artifact-{m_art.group(1)}"
            title = m_art.group(2).strip()
            artifact_kind = _classify_artifact_header(title)
            header_line = ln
            vm = RE_STRICT_VERSION.search(title)
            if vm:
                local_version = "v" + vm.group(1).lower()
                version_source = "ARTIFACT_HEADER"
            if re.search(r"\b(?:preliminary|draft|do\s+not\s+use|superseded)\b", title, re.I):
                artifact_status_tag = "ineligible"
            elif re.search(r"\b(?:final|official|use\s+this)\b", title, re.I):
                artifact_status_tag = "official"
            if include_m2:
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(title)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(title):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                            role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            event_scope=None, line=ln, header_line=header_line, quote=line[:220],
                        )
            continue

        m_comp = RE_NON_ARTIFACT_COMPONENT.match(line)
        if m_comp:
            comp_title = m_comp.group(1).strip()
            artifact_id = re.sub(r"[^A-Za-z0-9]+", "_", comp_title)[:24].strip("_") or "COMPONENT"
            artifact_kind = "TRANSCRIPT" if RE_TRANSCRIPT_HEADER.search(comp_title) else "NOISE_OTHER"
            header_line = ln
            reset_artifact_state()
            continue

        m_tr = RE_TRANSCRIPT_SPEAKER.match(line)
        if m_tr:
            artifact_kind = "TRANSCRIPT"
            person_name = m_tr.group(2).strip() if m_tr.group(2) else None
            if include_m1 and person_name:
                add_claim(
                    claim_kind="EXAMPLE_INSTANCE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind="TRANSCRIPT", target_object="person_name", action_or_op="INSTANCE",
                    role_slot="none", value=person_name, unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                    event_scope=None, line=ln, header_line=header_line, quote=line[:220],
                )
            continue

        # --- 2. Real Artifact Family Handlers (DATA_PACKET / EVENT_LOG / DECISION_PACKAGE) ---
        # 2A. DATA_PACKET: structured '- key: value' data fields + elided-subject 'supersedes v1'
        if artifact_kind == "DATA_PACKET":
            if include_m2:
                m_el = RE_ELIDED_SUPERSEDES.match(line)
                if m_el and (local_version or artifact_id):
                    winner = local_version or artifact_id
                    loser = _norm_ref(m_el.group(1))
                    pol = "DENIED" if RE_EDGE_DENIAL.search(line) else "AFFIRMATIVE"
                    cond = _extract_edge_condition(line)
                    add_edge("DATA_UPDATE", scope_id, "data_packet", winner, loser, pol, cond, None, line, ln)
                    continue
            m_kv = RE_KV_LINE.match(line)
            if m_kv and include_m1:
                k_raw, v_raw = m_kv.group(1).strip(), m_kv.group(2).strip()
                if k_raw.lower() not in ("note", "instruction", "comment", "comments"):
                    add_claim(
                        claim_kind="DATA_FIELD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="DATA_PACKET", target_object=normalize_object(k_raw), action_or_op="KV",
                        role_slot="none", value=v_raw[:80].strip(), unit="none", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                        event_scope=None, line=ln, header_line=header_line, quote=line[:220],
                    )
            continue

        # 2B. EVENT_LOG: timestamped status entries + '<STATUS> supersedes earlier entries'
        if artifact_kind == "EVENT_LOG":
            m_log = RE_LOG_TIMESTAMP_ENTRY.match(line)
            if m_log and include_m1:
                ts, st_tok = m_log.group(1).strip(), re.sub(r"\s+", " ", m_log.group(2).strip())
                uid = add_claim(
                    claim_kind="EVENT_ENTRY", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind="EVENT_LOG", target_object="event_status", action_or_op="LOG_STATUS",
                    role_slot="none", value=st_tok, unit="status", polarity="REQUIRED",
                    exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                    event_scope=ts, line=ln, header_line=header_line, quote=line[:220],
                )
                if uid:
                    log_entries_in_artifact.append((uid, st_tok, ts))
                continue
            if include_m2:
                for m_ls in RE_LOG_STATUS_SUPERSEDES.finditer(line):
                    win_tok = m_ls.group(1).strip()
                    pol = "DENIED" if RE_EDGE_DENIAL.search(line) else "AFFIRMATIVE"
                    cond = _extract_edge_condition(line)
                    # Link matching winner entries to earlier timestamped entries in this log artifact
                    win_entries = [e for e in log_entries_in_artifact if e[1] == win_tok]
                    if win_entries:
                        w_uid, _, w_ts = win_entries[0]
                        for l_uid, l_tok, l_ts in log_entries_in_artifact:
                            if l_uid != w_uid and l_ts < w_ts:
                                add_edge("LOG_STATUS_UPDATE", scope_id, "event_status", w_uid, l_uid, pol, cond, w_ts, line, ln)
            continue

        # 2C. DECISION_PACKAGE: event/attempt header + same-attempt replacement ('supersedes any prior versions for this attempt')
        if artifact_kind == "DECISION_PACKAGE":
            m_hdr = RE_DECISION_PKG_HEADER_LINE.match(line)
            if m_hdr:
                hbody = m_hdr.group(1).strip()
                m_att = RE_ATTEMPT_SCOPE.search(hbody)
                artifact_event_scope = normalize_object(m_att.group(1)) if m_att else normalize_object(hbody[:40])
                if include_m1:
                    uid = add_claim(
                        claim_kind="DECISION_RECORD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="DECISION_PACKAGE", target_object="decision_package", action_or_op="PACKAGE",
                        role_slot="none", value=artifact_id, unit="none",
                        polarity="EXCLUDED" if artifact_status_tag == "ineligible" else "REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                        event_scope=artifact_event_scope, line=ln, header_line=header_line, quote=hbody[:220],
                        active=(artifact_status_tag != "ineligible"),
                    )
                    if uid:
                        pkg_records_in_scope.setdefault(scope_id, []).append((uid, artifact_event_scope, artifact_status_tag))
                continue
            if include_m2 and RE_PKG_SELF_SUPERSEDES.search(line):
                pol = "DENIED" if RE_EDGE_DENIAL.search(line) else "AFFIRMATIVE"
                cond = _extract_edge_condition(line)
                cur_pkgs = pkg_records_in_scope.get(scope_id, [])
                # Current artifact's own record uid
                my_recs = [r for r in cur_pkgs if r[0].startswith(f"{scope_id}/{artifact_id}/")]
                if my_recs:
                    my_uid, my_ev, _ = my_recs[-1]
                    # Strictly bind supersession to records in the SAME scope AND SAME event_scope!
                    # Also record a scoped rule edge targeting prior versions in my_ev (even if prior attempt was different -> no cross-attempt pollution!)
                    matched_prior = False
                    for prev_uid, prev_ev, _ in cur_pkgs:
                        if prev_uid != my_uid and my_ev and prev_ev == my_ev:
                            add_edge("RECORD_SUPERSESSION", scope_id, "decision_package", my_uid, prev_uid, pol, cond, my_ev, line, ln)
                            matched_prior = True
                    if not matched_prior:
                        # Record explicit scoped supersession capability for this event_scope without falsely overriding other attempts!
                        add_edge("RECORD_SUPERSESSION", scope_id, "decision_package", my_uid, f"prior@{my_ev or 'same_event'}", pol, cond, my_ev, line, ln)
            continue

        # --- 3. Exemplar phrases & standalone titles ---
        if include_m1:
            for m_in in RE_INTRO_PERSON.finditer(line):
                add_claim(
                    claim_kind="EXAMPLE_INSTANCE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="person_name", action_or_op="INSTANCE",
                    role_slot="none", value=m_in.group(1), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                    event_scope=None, line=ln, header_line=header_line, quote=m_in.group(0),
                )
            for m_ex in RE_EXEMPLAR_QUOTE.finditer(line):
                add_claim(
                    claim_kind="PHRASE_ANCHOR", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="greeting_or_phrase", action_or_op="PHRASE",
                    role_slot="none", value=m_ex.group(1).strip(), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                    event_scope=None, line=ln, header_line=header_line, quote=m_ex.group(0)[:220],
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
                            event_scope=None, line=ln, header_line=header_line, quote=line,
                        )

        if artifact_kind != "NORMATIVE_POLICY":
            if include_m2 and artifact_kind in ("DATA_REPORT", "NOISE_OTHER"):
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(line)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(line):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                            role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            event_scope=None, line=ln, header_line=header_line, quote=line[:220],
                        )
            continue

        # --- 4. Inside NORMATIVE_POLICY: sentence-scoped rules, caps, edges & couplings ---
        for sent in split_sentences(line):
            eff_ver, eff_vsrc = local_version, version_source
            m_xref = RE_EXPLICIT_VERSION_REF.search(sent)
            if m_xref:
                eff_ver, eff_vsrc = "v" + m_xref.group(1).lower(), "EXPLICIT_REF"
            else:
                m_sv = RE_STRICT_VERSION.search(sent)
                if m_sv:
                    eff_ver, eff_vsrc = "v" + m_sv.group(1).lower(), "RULE_LINE"

            is_active = not bool(RE_WITHDRAWN_CLAIM.search(sent))
            edge_pol = "DENIED" if RE_EDGE_DENIAL.search(sent) else "AFFIRMATIVE"
            edge_cond = _extract_edge_condition(sent)

            if include_m2:
                # 4a. Explicit percentage cap declarations ('No more than X% from group' & standalone 'Y% cap on group')
                for m_pc in RE_PERCENT_CAP_DECL.finditer(sent):
                    val = str(float(m_pc.group(1)))
                    raw_tgt = (m_pc.group(2) or "").strip()
                    raw_tgt = re.split(r"[(,;.]", raw_tgt)[0].strip()
                    tgt = normalize_object(raw_tgt.split()[0] if raw_tgt else "percentage_cap")
                    last_pct_target_in_artifact = tgt
                    add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=val, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                    )

                for m_pm in RE_PERCENT_CAP_MENTION.finditer(sent):
                    val = str(float(m_pm.group(1)))
                    raw_t = (m_pm.group(2) or "").strip()
                    tgt = normalize_object(raw_t.split()[0]) if raw_t else (last_pct_target_in_artifact or "percentage_cap")
                    # Skip duplicate if exact same value/target already captured in this artifact
                    if not any(c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == val for c in claims):
                        add_claim(
                            claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                            role_slot="none", value=val, unit="percent", polarity="REQUIRED",
                            exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                            event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                        )

                # 4b. Explicit numeric percentage cap override ('Y% cap on group ... superseded by the X% cap')
                for m_ps in RE_PERCENT_CAP_SUPERSEDED.finditer(sent):
                    old_v, new_v = str(float(m_ps.group(1))), str(float(m_ps.group(2)))
                    m_ment = RE_PERCENT_CAP_MENTION.search(sent)
                    raw_t = (m_ment.group(2) if (m_ment and m_ment.group(2)) else "") or ""
                    tgt = normalize_object(raw_t.split()[0]) if raw_t.strip() else (last_pct_target_in_artifact or "percentage_cap")
                    old_matches = [c.uid for c in claims if c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == old_v]
                    old_uid = old_matches[0] if old_matches else add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=old_v, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                    )
                    new_matches = [c.uid for c in claims if c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == new_v]
                    new_uid = new_matches[0] if new_matches else add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=new_v, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                    )
                    if old_uid and new_uid:
                        add_edge("POLICY_OVERRIDE", scope_id, tgt, new_uid, old_uid, edge_pol, edge_cond, None, sent, ln)

                for m_pa in RE_PERCENT_CAP_SUPERSEDES.finditer(sent):
                    new_v, old_v = str(float(m_pa.group(1))), str(float(m_pa.group(2)))
                    tgt = last_pct_target_in_artifact or "percentage_cap"
                    old_matches = [c.uid for c in claims if c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == old_v]
                    old_uid = old_matches[0] if old_matches else add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=old_v, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                    )
                    new_matches = [c.uid for c in claims if c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == new_v]
                    new_uid = new_matches[0] if new_matches else add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=new_v, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                    )
                    if old_uid and new_uid:
                        add_edge("POLICY_OVERRIDE", scope_id, tgt, new_uid, old_uid, edge_pol, edge_cond, None, sent, ln)

                # 4c. Version/Rule/Policy explicit override (with polarity & condition!)
                for m_ov in RE_NL_OVERRIDE_ACTIVE.finditer(sent):
                    w, l_ref = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                    add_edge("POLICY_OVERRIDE", scope_id, "any", w, l_ref, edge_pol, edge_cond, None, sent, ln, eligible=is_active)
                for m_ov in RE_NL_OVERRIDE_PASSIVE.finditer(sent):
                    l_ref, w = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                    add_edge("POLICY_OVERRIDE", scope_id, "any", w, l_ref, edge_pol, edge_cond, None, sent, ln, eligible=is_active)

                # 4d. Cross-decision Joint Coupling
                for m_jc in RE_NL_JOINT_COUPLING.finditer(sent):
                    k1, k2 = normalize_object(m_jc.group(1)), normalize_object(m_jc.group(2))
                    ck = (scope_id, tuple(sorted([k1, k2])), ln)
                    if ck not in seen_couplings:
                        seen_couplings.add(ck)
                        couplings.append(JointCouplingEdge(
                            coupling_id=f"COUP-AUTO-{len(couplings)+1:03d}",
                            scope_id=scope_id, target_keys=sorted([k1, k2]), shared_attribute="local_version",
                            evidence_quote=sent[:220], evidence_line=ln, edge_source="AUTO_EXTRACTED",
                        ))

            if RE_HISTORICAL_REVOKED.search(sent):
                continue

            # 4e. Role-Action claims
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                            line=ln, header_line=header_line, quote=sent[:220], active=is_active,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                            line=ln, header_line=header_line, quote=sent[:220], active=is_active,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                            line=ln, header_line=header_line, quote=sent[:220], active=is_active,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                            line=ln, header_line=header_line, quote=sent[:220], active=is_active,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                            line=ln, header_line=header_line, quote=sent[:220], active=is_active,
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
                                local_version=eff_ver, version_source=eff_vsrc, event_scope=None,
                                line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                            )

            # 4f. Scoped status policies & time thresholds
            if include_m2:
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(sent)})
                if st_hits:
                    is_neg = bool(RE_STATUS_NEG_BEFORE_ALLOW.search(sent))
                    is_ex = is_neg or bool(RE_STATUS_EXCLUDE_CUE.search(sent))
                    is_al = (not is_neg) and bool(RE_STATUS_ALLOW_CUE.search(sent))
                    pol = "EXCLUDED" if (is_ex and not is_al) else ("ALLOWED" if (is_al and not is_ex) else None)
                    if pol is not None:
                        for sv in st_hits:
                            add_claim(
                                claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                                artifact_kind=artifact_kind, target_object="generic_record", action_or_op="STATUS",
                                role_slot="none", value=sv, unit="none", polarity=pol,
                                exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                                event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                            )

                for tm in RE_THRESHOLD_TIME.finditer(sent):
                    val = str(float(tm.group(1)))
                    unit = tm.group(2).lower().rstrip("s")
                    obj_norm = _extract_threshold_object(sent)
                    add_claim(
                        claim_kind="THRESHOLD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object=obj_norm, action_or_op="GT",
                        role_slot="none", value=val, unit=unit, polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                    )

    return R31BundleIR(
        consumable=True,
        source_sha256=src_hash,
        claims=claims,
        precedence_edges=edges,
        joint_couplings=couplings,
    )
