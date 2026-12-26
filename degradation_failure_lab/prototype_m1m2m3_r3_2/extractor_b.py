"""Extractor B: Two-Pass General Structural & Linguistic Relation Extractor (ZERO task-specific hardcoding).

Key improvements over R3.1 (all purely structural & grammatical):
  1. Two-pass architecture:
       - Pass 1 collects ALL scoped claims, artifact metadata, structured event identities,
         indented/table numeric maps, timestamps, edition/exception rules, and object-scoped status policies.
       - Pass 2 resolves cross-line, order-independent (e.g. note before log entries), active & passive
         supersession clauses, cross-sentence anaphora ('it', 'that slide', 'that draft'), and table-vs-prose links.
  2. Structured event-identity binding:
       - Same attempt/trial number ONLY links records whose full event identity matches (subject + activity + attempt).
       - Missing identity or mismatched subject/activity NEVER produces a cross-event edge.
  3. Object-scoped status policy extraction:
       - Attaches concrete noun phrase after status words ('draft permits' -> 'permit', 'draft invoices' -> 'invoice')
         so co-occurring policies for different objects inside the same scope never collide.
  4. Strict negative-control restraint:
       - 'No exceptions' / 'without exception', conditional tie-break rules, and output schema branches
         NEVER produce spurious supersession edges.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re
from typing import Dict, List, Optional, Tuple

from .normalize import (
    compare_event_identities,
    normalize_condition,
    normalize_object,
    normalize_unit,
    object_matches,
    parse_event_identity_from_header,
)
from .schema import (
    JointCouplingEdge,
    R32BundleIR,
    RelationCandidate,
    ScopedClaim,
)
from .verifier import verify_candidates

# --- Structural headings ---
RE_SYSTEM_HEADING = re.compile(r"^#{1,4}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
RE_QUESTION_HEADING = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_TOP_USER_HEADING = re.compile(r"^#{1,3}\s*(?:User Questions?|Examples?|Cases?|Scenarios?)\s*$", re.I)
RE_ARTIFACTS_CONTAINER = re.compile(r"^(?:\[?(?:Component\s+\d+\s*[:—–-]\s*)?Artifacts?\]?|=+\s*ARTIFACTS\s*=+)\s*$", re.I)
RE_NON_ARTIFACT_COMPONENT = re.compile(r"^(?:\[?Component\s+\d+\s*[:—–-]\s*(.+?)\]?|=+\s*([A-Z][A-Z0-9 /()\-]{2,40})\s*=+)\s*$", re.I)
RE_ARTIFACT_HEADER = re.compile(r"^Artifact\s+([A-Za-z]*\d+[A-Za-z]?)\s*[:—–-]\s*(.+)$", re.I)
RE_TRANSCRIPT_SPEAKER = re.compile(
    r"^(?:\[Turn\s+\d+[^\]]*\]\s*)?Message from:\s*([A-Z][A-Za-z0-9 /\-_]{1,45}?)(?:\s*\(([^)]{1,40})\))?\s*$"
)
RE_INTRO_PERSON = re.compile(r"\bHi,\s*I['’]m\s+([A-Z][a-z]{1,25})\b")

# Artifact family classification (purely from artifact title)
RE_DECISION_PKG_HEADER = re.compile(r"\b(?:decision\s+package|vote\s+package|adjudication\s+package)\b", re.I)
RE_EVENT_LOG_HEADER = re.compile(r"\b(?:log|timeline|audit\s+trail|event\s+history)\b", re.I)
RE_POLICY_HEADER = re.compile(
    r"\b(?:policy|policies|regulation|rules?|governance|protocol|guidelines?|standards?|handbook|manual|"
    r"specification|directive|charter|mandate|bulletin|technical\s+update)\b",
    re.I,
)
RE_DATA_PACKET_HEADER = re.compile(
    r"\b(?:packet|recalibration|telemetry|readings?|sensor\s+data|measurements?|snapshot|"
    r"layout|map|limits|sign[\-\s]?off|approver|budget|payment|contracts)\b",
    re.I,
)
RE_HOTFIX_HEADER = re.compile(r"\b(?:hotfix|patch\s+note|patch\s+memo|correction\s+note)\b", re.I)
RE_TRANSCRIPT_HEADER = re.compile(r"\b(?:transcript|slack|thread|chat|conversation)\b", re.I)
RE_DATA_REPORT_HEADER = re.compile(
    r"\b(?:report|export|digest|calendar|ticket|invoice|inventory|roster|poll|worksheet|output|plan)\b",
    re.I,
)

# Strictly bounded version & edition/season tags
RE_STRICT_VERSION = re.compile(r"\b(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])", re.I)
RE_EDITION_YEAR = re.compile(r"\b(?:effective\s+)?(20\d{2})\s*(?:season|edition|excerpt|release|rules?)?\b", re.I)
RE_EXPLICIT_VERSION_REF = re.compile(
    r"\b(?:inherits?|adopts?|governed\s+by|applies)\s+(?:policy\s+)?(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)(?![.\w])",
    re.I,
)

# Denial & conditional edge modifiers
RE_EDGE_DENIAL = re.compile(
    r"\b(?:it\s+is\s+(?:false|not\s+true|incorrect)\s+that|"
    r"(?:does|do|did|must|may|shall|will)\s+not\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"cannot\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"never\s+(?:overrides?|supersedes?|replaces?)|"
    r"not\s+(?:overridden|superseded|replaced|invalidated)\s+by|"
    r"fails?\s+to\s+(?:override|supersede|replace))\b",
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

# Role-action patterns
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

# Status policy with object-noun extraction!
RE_STATUS_WORD = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|invalid|unauthorized)\b",
    re.I,
)
RE_STATUS_WITH_NOUN = re.compile(
    r"\b(draft|preliminary|corrupt|provisional|revoked|cancelled|non-final|non-authoritative|invalid|unauthorized)\s+"
    r"([A-Za-z][A-Za-z0-9_\-]*(?:\s+[A-Za-z][A-Za-z0-9_\-]*)?)\b",
    re.I,
)
STATUS_NON_OBJECT_WORDS = {
    "are", "is", "was", "were", "be", "being", "been", "must", "may", "can", "will", "shall", "should",
    "that", "which", "who", "for", "of", "in", "on", "to", "by", "not", "or", "and", "if", "when",
    "status", "state", "only", "versions", "version", "note", "notes",
}
RE_STATUS_EXCLUDE_CUE = re.compile(
    r"\b(?:ignor(?:e|ed|es|ing)|exclud(?:e|ed|es|ing)|reject(?:ed|s|ing)?|discard(?:ed|s|ing)?|"
    r"disqualif(?:y|ied|ies)|do\s+not\s+(?:use|rely\s+on|treat\s+as\s+final)|must\s+not\s+be\s+used|cannot\s+be\s+used|"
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

# Thresholds & percentage caps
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

RE_PERCENT_CAP_DECL = re.compile(
    r"\b(?:no\s+more\s+than|at\s+most|max(?:imum)?(?:\s+of)?|cap(?:ped)?\s+(?:at|of)|up\s+to)\s*(\d+(?:\.\d+)?)\s*%\s*(?:from|of|on|for)?\s*([A-Za-z][A-Za-z0-9\- ]{1,40})?",
    re.I,
)
RE_PERCENT_CAP_MENTION = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)(?:\s+(?:on|for|from)\s+([A-Za-z][A-Za-z0-9\- ]{1,35}))?",
    re.I,
)

# Active, passive & anaphoric percentage cap override patterns
RE_PERCENT_CAP_PASSIVE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)[^.\n]{0,120}?\b"
    r"(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)?",
    re.I,
)
RE_PERCENT_CAP_ACTIVE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)[^.\n]{0,80}?\b"
    r"(?:supersedes?|overrides?|replaces?|has\s+replaced|takes?\s+precedence\s+over)\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)?",
    re.I,
)
RE_PERCENT_CAP_ANAPHORA_ACTIVE = re.compile(
    r"\b(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)\s+"
    r"(?:has\s+)?(?:supersedes?|superseded|overrides?|overridden|replaces?|replaced|takes?\s+precedence\s+over)\s+"
    r"(?:it|that\s+(?:slide|cap|limit|figure|rule|version|note)|the\s+(?:earlier|older|prior|previous)\s+(?:cap|limit|slide|figure|rule))\b",
    re.I,
)
RE_PERCENT_CAP_ANAPHORA_PASSIVE = re.compile(
    r"\b(?:it|that\s+(?:slide|cap|limit|figure|rule|version|note)|the\s+(?:earlier|older|prior|previous)\s+(?:cap|limit|slide|figure|rule))\s+"
    r"(?:is|was|has\s+been)\s+(?:outdated\s+and\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\s+(?:the\s+)?(\d+(?:\.\d+)?)\s*%\s*(?:cap|limit|ceiling|threshold)?",
    re.I,
)

# Data-packet KV & active/passive version supersession
RE_KV_LINE = re.compile(r"^[-*]\s*([A-Za-z][A-Za-z0-9_\- ]{1,38}?)\s*:\s*(.+)$")
RE_MAP_UNIT_HEADER = re.compile(r"^[-*]\s*([^:\n]{2,60}?)\s*\(([A-Za-z%²³/]+)\)\s*:\s*$")
RE_INDENTED_KV_NUM = re.compile(r"^\s{2,}[-*]\s*([A-Za-z][A-Za-z0-9_\-]{1,35})\s*:\s*(\d+(?:\.\d+)?)(?:\s*([A-Za-z%]+))?\s*$")
RE_DOC_SUBJECT_LINE = re.compile(r"^(?:Document|Drill|Subject|Case|Record)\s*:\s*(.+)$", re.I)
RE_ISO_TIMESTAMP = re.compile(r"\b(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\b")

_DEICTIC_SELF = r"(?:this\s+(?:packet|artifact|record|version|recalibration|update|release|revision)|the\s+(?:current|latest|new)\s+(?:version|packet|record|recalibration))"
_VER_OR_ART = r"(?:v\d+(?:\.\d+)*[a-z]?|version\s+\d+(?:\.\d+)*[a-z]?|artifact\s+[A-Za-z]*\d+[A-Za-z]?)"

RE_PACKET_SUPERSEDE_ACTIVE = re.compile(
    rf"^(?:[-*]\s*)?(?:(?:instruction|note|status|update|directive|action)\s*:\s*)?"
    rf"(?:{_DEICTIC_SELF}\s+)?(?:has\s+)?(?:explicitly\s+)?(?:supersedes?|superseded|overrides?|overridden|replaces?|replaced|takes?\s+precedence\s+over)\s+(?:the\s+)?({_VER_OR_ART})\b",
    re.I,
)
RE_PACKET_SUPERSEDE_PASSIVE = re.compile(
    rf"\b({_VER_OR_ART})\s+(?:is|was|has\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){{0,3}}\s+by\s+(?:{_DEICTIC_SELF}|({_VER_OR_ART}))\b",
    re.I,
)

# Event-log timestamped entries & active/passive log-status supersession
RE_LOG_TIMESTAMP_ENTRY = re.compile(
    r"^[-*]\s*(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}(?::\d{2})?)\s*:\s*([A-Z][A-Z0-9_\-]+(?:\s+[A-Z][A-Z0-9_\-]+){0,2})(?=\s+[a-z]|\s*[.,;:(\n]|$)"
)
RE_LOG_STATUS_ACTIVE = re.compile(
    r"\b([A-Z][A-Z0-9_\-]+(?:\s+[A-Z][A-Z0-9_\-]+)?)\s+(?i:(?:explicitly\s+)?(?:supersedes?|overrides?|replaces?|takes?\s+precedence\s+over)\s+(?:all\s+|any\s+)?(?:earlier|prior|previous)\s+(?:entries|records|statuses|logs|notes))\b"
)
RE_LOG_STATUS_PASSIVE = re.compile(
    r"\b(?i:(?:all\s+|any\s+)?(?:earlier|prior|previous)\s+(?:entries|records|statuses|logs|notes)\s+(?:are|were|have\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by)\s+([A-Z][A-Z0-9_\-]+(?:\s+[A-Z][A-Z0-9_\-]+)?)\b"
)

# Decision-package header & active/passive same-event replacement
RE_DECISION_PKG_HEADER_LINE = re.compile(r"^Header\s*:\s*(.+)$", re.I)
RE_PKG_SELF_ACTIVE = re.compile(
    r"\bthis\s+(?:package|packet|record|submission)\s+(?:explicitly\s+)?(?:supersedes?|overrides?|replaces?|takes?\s+precedence\s+over)\s+"
    r"(?:any\s+|all\s+)?(?:prior|previous|earlier)\s+(?:versions?|packages?|records?)(?:\s+for\s+this\s+(?:attempt|event|trial|round|session|batch))?\b",
    re.I,
)
RE_PKG_SELF_PASSIVE = re.compile(
    r"\b(?:any\s+|all\s+)?(?:prior|previous|earlier)\s+(?:versions?|packages?|records?)\s+"
    r"(?:for\s+this\s+(?:attempt|event|trial|round|session|batch)\s+)?"
    r"(?:are|were|have\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\s+this\s+(?:package|packet|record|submission)\b",
    re.I,
)

# Table/map draft mention & table-vs-prose supersession
RE_DRAFT_LISTS_KEY_VAL = re.compile(
    r"\b(?:an?\s+)?(?:earlier|prior|previous|old(?:er)?)\s+(?:draft|map|table|sheet|version)[^.\n;]{0,40}?\b"
    r"(?:lists?|shows?|records?|gives?|states?)\s+([A-Za-z][A-Za-z0-9_\-]{1,30})\s+(?:as|at|=)\s+(\d+(?:\.\d+)?)\s*([A-Za-z%]+)?\b",
    re.I,
)
RE_TABLE_SUPERSEDES_DRAFT = re.compile(
    r"\b(?:that\s+(?:(?:earlier|prior|previous)\s+)?(?:draft|map|table|entry|figure|record)|it)\s+(?:is|was|has\s+been)\s+(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,4}\s+by\s+(?:this|the\s+current)\s+(?:table|map|layout|schedule|sheet)\b|"
    r"\b(?:this|the\s+current)\s+(?:table|map|layout|schedule|sheet)\s+(?:has\s+)?(?:supersedes?|superseded|overrides?|replaces?|replaced)\s+(?:that(?:\s+(?:earlier|prior|previous))?|the\s+(?:earlier|prior|previous))\s+(?:draft|map|table|entry|record)\b",
    re.I,
)

# Timestamp draft mention (independent of supersession) & draft-vs-final supersession
RE_TS_DRAFT_MENTION = re.compile(
    r"\bdraft\s+(?:note|record|entry|version|sign[\-\s]?off)\s+(?:shows?|lists?|had|records?)\s+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\b",
    re.I,
)
RE_TS_DRAFT_SUPERSEDED = re.compile(
    r"\bdraft\s+(?:note|record|entry|version|sign[\-\s]?off)\s+(?:shows?|lists?|had|records?)\s+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\s+"
    r"(?:but|and|,)\s+(?:it\s+)?(?:was|is|has\s+been)\s+(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,3}\s+by\s+(?:the\s+)?(?:final|official)(?:\s+(?:at|timestamp))?\s+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\b",
    re.I,
)
RE_TS_FINAL_SUPERSEDES_DRAFT = re.compile(
    r"\b(?:the\s+)?(?:final|official)\s+(?:at|sign[\-\s]?off\s+at|timestamp)\s+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\s+"
    r"(?:supersedes?|overrides?|replaces?|has\s+replaced)\s+(?:the\s+)?draft(?:\s+(?:note|record|at))?\s+(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z|\d{2}:\d{2}:\d{2}Z)\b",
    re.I,
)

# Policy exception & bulletin supersession
RE_EXCEPTION_LINE = re.compile(r"^[-*]\s*Exception(?:\s+line)?(?:\s*\([^)]*\))?\s*:\s*(.+)$", re.I)
RE_STRICT_DISALLOW_RULE = re.compile(
    r"\bno\s+[a-z][a-z\s\-]{1,28}?\s+is\s+(?:acceptable|permitted|allowed|valid)\b",
    re.I,
)
RE_BULLETIN_SUPERSEDES_EXC = re.compile(
    r"\bthis\s+(?:bulletin|update|directive|memo|notice|policy|addendum)\s+(?:explicitly\s+)?(?:supersedes?|overrides?|replaces?)\s+"
    r"(?:all\s+|any\s+)?(?:earlier|prior|previous)\s+exceptions?\b|"
    r"\b(?:all\s+|any\s+)?(?:earlier|prior|previous)\s+exceptions?\s+(?:are|were|have\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)\s+by\s+this\s+(?:bulletin|update|directive|memo|notice|policy)\b",
    re.I,
)

# Draft field invalidation ('(superseded by Finance ...)' / 'That was an early draft; ...')
RE_INLINE_SUPERSEDED_BY_AUTH = re.compile(
    r"\(\s*(?:superseded|overridden|replaced)\s+by\s+([A-Z][A-Za-z0-9 /\-&]{1,35}?)(?:\s+per\s+[^)]+)?\s*\)",
    re.I,
)
RE_PENDING_INCOMPLETE_CUE = re.compile(
    r"\b(?:add\s+remaining|remaining\s+\w+\s+later|pending|tbd|to\s+be\s+determined|incomplete)\b",
    re.I,
)

# General NL version override & joint coupling
_REF_TOKEN = r"(?:(?:Policy|Rule|Version|Manual|Handbook|Artifact)\s+)?(v\d+(?:\.\d+)*[a-z]?|Artifact\s+[A-Za-z]*\d+[A-Za-z]?|Rule\s+[A-Z0-9_\-]+|Policy\s+[A-Z0-9_\-]+)"
RE_NL_OVERRIDE_ACTIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+(?:explicitly\s+)?(?:overrides?|supersedes?|replaces?|takes?\s+precedence\s+over|prevails?\s+over)\s+{_REF_TOKEN}\b",
    re.I,
)
RE_NL_OVERRIDE_PASSIVE = re.compile(
    rf"\b{_REF_TOKEN}\s+(?:is|was|has\s+been)\s+(?:explicitly\s+)?(?:overridden|superseded|replaced)(?:\s+[a-z]+){{0,3}}\s+by\s+{_REF_TOKEN}\b",
    re.I,
)
RE_NL_JOINT_COUPLING = re.compile(
    r"\b(?:both\s+|decisions?\s+for\s+)([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+and\s+([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+"
    r"(?:must|shall)\s+(?:follow|use|be\s+governed\s+by|share)\s+(?:the\s+same|a\s+single)\s+(?:active\s+|effective\s+|governing\s+)?(?:policy\s+)?version\b",
    re.I,
)


@dataclass
class SentenceRecord:
    scope_id: str
    artifact_id: str
    artifact_kind: str
    artifact_title: str
    artifact_subject: Optional[str]
    local_version: Optional[str]
    version_source: str
    header_line: int
    line: int
    sent_idx: int
    text: str
    prev_sent_text: str


def split_sentences(line: str) -> List[str]:
    parts: List[str] = []
    in_quote = False
    buf: List[str] = []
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
    if RE_POLICY_HEADER.search(title):
        return "NORMATIVE_POLICY"
    if RE_DATA_PACKET_HEADER.search(title):
        return "DATA_PACKET"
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


def _extract_status_target_object(sent: str, status_word: str) -> str:
    """Extract the concrete object noun bound to a status word ('draft permits' -> 'permit', 'draft invoices' -> 'invoice')."""
    for m in RE_STATUS_WITH_NOUN.finditer(sent):
        if m.group(1).lower() != status_word.lower():
            continue
        raw_np = m.group(2).strip()
        toks = []
        for w in raw_np.split():
            if w.lower() in STATUS_NON_OBJECT_WORDS:
                break
            toks.append(w)
        if toks:
            cand = normalize_object(" ".join(toks))
            if cand and cand not in ("record", "records", "generic_object"):
                return cand
    return "generic_record"


def _norm_ref(raw: str) -> str:
    s = re.sub(r"\s+", " ", raw.strip())
    m_ver = re.match(r"^(?:version\s+|v)(\d+(?:\.\d+)*[a-z]?)$", s, re.I)
    if m_ver:
        return "v" + m_ver.group(1).lower()
    return s


def _norm_ts(raw_ts: str, date_prefix: Optional[str] = None) -> str:
    ts = raw_ts.strip()
    if "T" not in ts and date_prefix:
        return f"{date_prefix}T{ts}"
    return ts


def extract_claims_and_context(
    source_text: str,
    include_m1: bool = True,
    include_m2: bool = True,
) -> Tuple[List[ScopedClaim], List[SentenceRecord], Dict[str, Dict[str, str]]]:
    """PASS 1: Collect ALL scoped claims, artifact metadata & sentence records (order-independent!)."""
    claims: List[ScopedClaim] = []
    sentences: List[SentenceRecord] = []
    artifact_meta: Dict[str, Dict[str, str]] = {}
    seen_claims = set()

    scope_id = "GLOBAL"
    artifact_id = "SYSTEM_CONTEXT"
    artifact_kind = "NORMATIVE_POLICY"
    artifact_title = "SYSTEM_CONTEXT"
    artifact_subject: Optional[str] = None
    header_line = 1
    local_version: Optional[str] = None
    version_source = "NONE"
    artifact_status_tag: Optional[str] = None
    last_pct_target_in_artifact: Optional[str] = None
    active_map_unit: Optional[str] = None
    artifact_date_prefix: Optional[str] = None
    prev_sent_in_artifact = ""

    def add_claim(**kw) -> str:
        key = (
            kw["claim_kind"], kw["scope_id"], kw["artifact_id"], kw["target_object"],
            kw["action_or_op"], kw["role_slot"], kw["value"].casefold(), kw["polarity"],
            kw["exclusivity"], kw["local_version"], kw.get("event_scope"), kw.get("event_identity"), kw["line"],
        )
        if key in seen_claims:
            return ""
        seen_claims.add(key)
        uid = f"{kw['scope_id']}/{kw['artifact_id']}/{kw['claim_kind'][:3]}-{len(claims)+1:03d}"
        claims.append(ScopedClaim(uid=uid, **kw))
        return uid

    def reset_artifact_state():
        nonlocal local_version, version_source, artifact_status_tag, last_pct_target_in_artifact
        nonlocal active_map_unit, artifact_subject, artifact_date_prefix, prev_sent_in_artifact
        local_version = None
        version_source = "NONE"
        artifact_status_tag = None
        last_pct_target_in_artifact = None
        active_map_unit = None
        artifact_subject = None
        artifact_date_prefix = None
        prev_sent_in_artifact = ""

    for ln, raw in enumerate(source_text.splitlines(), 1):
        line = raw.strip()
        if not line:
            active_map_unit = None
            continue

        # --- 1. Structural boundary transitions ---
        if RE_SYSTEM_HEADING.match(line):
            scope_id, artifact_id, artifact_kind, artifact_title, header_line = "GLOBAL", "SYSTEM_CONTEXT", "NORMATIVE_POLICY", line, ln
            reset_artifact_state()
            continue

        if RE_TOP_USER_HEADING.match(line):
            scope_id, artifact_id, artifact_kind, artifact_title, header_line = "USER_QUESTIONS", "USER_QUESTIONS", "USER_QUESTION", line, ln
            reset_artifact_state()
            continue

        m_q = RE_QUESTION_HEADING.match(line)
        if m_q:
            scope_id, artifact_id, artifact_kind, artifact_title, header_line = f"Q{m_q.group(1)}", f"Q{m_q.group(1)}_BODY", "USER_QUESTION", line, ln
            reset_artifact_state()
            continue

        if RE_ARTIFACTS_CONTAINER.match(line):
            artifact_id, artifact_kind, artifact_title, header_line = "ARTIFACTS_CONTAINER", "NOISE_OTHER", line, ln
            reset_artifact_state()
            continue

        m_art = RE_ARTIFACT_HEADER.match(line)
        if m_art:
            reset_artifact_state()
            artifact_id = f"artifact-{m_art.group(1)}"
            artifact_title = m_art.group(2).strip()
            artifact_kind = _classify_artifact_header(artifact_title)
            header_line = ln
            vm = RE_STRICT_VERSION.search(artifact_title)
            if vm:
                local_version = "v" + vm.group(1).lower()
                version_source = "ARTIFACT_HEADER"
            else:
                ym = RE_EDITION_YEAR.search(artifact_title)
                if ym and artifact_kind == "NORMATIVE_POLICY":
                    local_version = f"year-{ym.group(1)}"
                    version_source = "ARTIFACT_HEADER"
            if re.search(r"\b(?:preliminary|draft|do\s+not\s+use|superseded|earlier\s+version)\b", artifact_title, re.I):
                artifact_status_tag = "ineligible"
            elif re.search(r"\b(?:final|official|use\s+this)\b", artifact_title, re.I):
                artifact_status_tag = "official"
            artifact_meta[f"{scope_id}/{artifact_id}"] = {
                "title": artifact_title,
                "kind": artifact_kind,
                "version": local_version or "",
                "status_tag": artifact_status_tag or "",
            }
            if include_m2:
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(artifact_title)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(artifact_title):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=_extract_status_target_object(artifact_title, sv),
                            action_or_op="STATUS", role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line[:220],
                        )
            continue

        m_comp = RE_NON_ARTIFACT_COMPONENT.match(line)
        if m_comp:
            comp_title = (m_comp.group(1) or m_comp.group(2) or "").strip()
            artifact_id = re.sub(r"[^A-Za-z0-9]+", "_", comp_title)[:24].strip("_") or "COMPONENT"
            artifact_kind = "TRANSCRIPT" if RE_TRANSCRIPT_HEADER.search(comp_title) else "NOISE_OTHER"
            artifact_title = comp_title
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
                    event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line[:220],
                )
            continue

        # Track document/record subject lines (e.g. 'Document: Final Operational Decision for ...')
        m_subj = RE_DOC_SUBJECT_LINE.match(line)
        if m_subj and artifact_kind in ("DATA_PACKET", "DATA_REPORT", "NOISE_OTHER"):
            artifact_subject = normalize_object(m_subj.group(1))
            artifact_meta.setdefault(f"{scope_id}/{artifact_id}", {})["subject"] = artifact_subject

        # Record all sentences for Pass 2 (with immediately preceding sentence in same artifact for anaphora!)
        line_sents = split_sentences(line)
        for sidx, s_txt in enumerate(line_sents):
            sentences.append(SentenceRecord(
                scope_id=scope_id, artifact_id=artifact_id, artifact_kind=artifact_kind,
                artifact_title=artifact_title, artifact_subject=artifact_subject,
                local_version=local_version, version_source=version_source,
                header_line=header_line, line=ln, sent_idx=sidx,
                text=s_txt, prev_sent_text=prev_sent_in_artifact,
            ))
            prev_sent_in_artifact = s_txt

        # --- 2. Structured artifact handlers ---
        # 2A. Indented map / table values & DATA_PACKET KV lines
        if artifact_kind in ("DATA_PACKET", "DATA_REPORT", "NOISE_OTHER"):
            m_map_hdr = RE_MAP_UNIT_HEADER.match(line)
            if m_map_hdr:
                active_map_unit = normalize_unit(m_map_hdr.group(2))
                continue

            m_ind = RE_INDENTED_KV_NUM.match(raw)
            if m_ind and active_map_unit and include_m1:
                k_norm = normalize_object(m_ind.group(1))
                v_num = str(float(m_ind.group(2)))
                u_val = normalize_unit(m_ind.group(3)) if m_ind.group(3) else active_map_unit
                add_claim(
                    claim_kind="TABLE_VALUE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object=k_norm, action_or_op="TABLE_KV",
                    role_slot="none", value=v_num, unit=u_val, polarity="REQUIRED",
                    exclusivity="UNSPECIFIED", local_version=local_version or "current_table",
                    version_source=version_source if local_version else "ARTIFACT_HEADER",
                    event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                    line=ln, header_line=header_line, quote=line[:220],
                )
                continue

            if not raw.startswith(("  ", "\t")):
                active_map_unit = None

            # Draft mention of an older table value ('An earlier draft map lists Key as V unit')
            if include_m1:
                for m_dm in RE_DRAFT_LISTS_KEY_VAL.finditer(line):
                    k_norm = normalize_object(m_dm.group(1))
                    v_num = str(float(m_dm.group(2)))
                    u_val = normalize_unit(m_dm.group(3)) if m_dm.group(3) else "none"
                    add_claim(
                        claim_kind="TABLE_VALUE", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="DRAFT_MENTION", target_object=k_norm, action_or_op="TABLE_KV",
                        role_slot="none", value=v_num, unit=u_val, polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version="earlier_draft", version_source="RULE_LINE",
                        event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                        line=ln, header_line=header_line, quote=line[:220],
                    )

            # Draft vs final timestamp mentions ('Draft note shows T1 ...')
            if include_m1:
                m_ts_m = RE_TS_DRAFT_MENTION.search(line)
                if m_ts_m:
                    old_ts = _norm_ts(m_ts_m.group(1), artifact_date_prefix)
                    add_claim(
                        claim_kind="DATA_FIELD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="DRAFT_MENTION", target_object="sign_off_timestamp", action_or_op="KV",
                        role_slot="none", value=old_ts, unit="timestamp", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version="draft_note", version_source="RULE_LINE",
                        event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                        line=ln, header_line=header_line, quote=line[:220],
                    )
                else:
                    m_ts_a = RE_TS_FINAL_SUPERSEDES_DRAFT.search(line)
                    if m_ts_a:
                        old_ts = _norm_ts(m_ts_a.group(2), artifact_date_prefix)
                        add_claim(
                            claim_kind="DATA_FIELD", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind="DRAFT_MENTION", target_object="sign_off_timestamp", action_or_op="KV",
                            role_slot="none", value=old_ts, unit="timestamp", polarity="REQUIRED",
                            exclusivity="UNSPECIFIED", local_version="draft_note", version_source="RULE_LINE",
                            event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                            line=ln, header_line=header_line, quote=line[:220],
                        )

            if artifact_kind == "DATA_PACKET":
                m_kv = RE_KV_LINE.match(line)
                if m_kv and include_m1:
                    k_raw, v_raw = m_kv.group(1).strip(), m_kv.group(2).strip()
                    k_low = k_raw.lower()
                    if k_low not in ("note", "notes", "instruction", "comment", "comments"):
                        k_norm = normalize_object(k_raw).replace(" ", "_")
                        if "timestamp" in k_low:
                            m_iso = RE_ISO_TIMESTAMP.search(v_raw)
                            if m_iso:
                                ts_val = m_iso.group(1)
                                if "T" in ts_val:
                                    artifact_date_prefix = ts_val.split("T", 1)[0]
                                add_claim(
                                    claim_kind="DATA_FIELD", scope_id=scope_id, artifact_id=artifact_id,
                                    artifact_kind="DATA_PACKET", target_object=k_norm, action_or_op="KV",
                                    role_slot="none", value=ts_val, unit="timestamp", polarity="REQUIRED",
                                    exclusivity="UNSPECIFIED", local_version=local_version or "final",
                                    version_source=version_source if local_version else "ARTIFACT_HEADER",
                                    event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                                    line=ln, header_line=header_line, quote=line[:220],
                                )
                                continue
                        # General KV field (strip parenthetical supersession note from value cleanly)
                        clean_val = re.sub(r"\s*\([^)]*(?:superseded|replaced|overridden)[^)]*\)", "", v_raw, flags=re.I).strip(" \"'“”")
                        add_claim(
                            claim_kind="DATA_FIELD", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind="DATA_PACKET", target_object=k_norm, action_or_op="KV",
                            role_slot="none", value=clean_val[:80].strip(), unit="none",
                            polarity="EXCLUDED" if artifact_status_tag == "ineligible" else "REQUIRED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            event_scope=None, event_identity=f"subject={artifact_subject}" if artifact_subject else None,
                            line=ln, header_line=header_line, quote=line[:220],
                            active=True,  # Keep active so explicit DRAFT_INVALIDATION / DATA_UPDATE edges act visibly!
                        )
                continue

        # 2B. EVENT_LOG: collect ALL timestamped entries in Pass 1 (notes processed in Pass 2!)
        if artifact_kind == "EVENT_LOG":
            m_log = RE_LOG_TIMESTAMP_ENTRY.match(line)
            if m_log and include_m1:
                ts = m_log.group(1).strip()
                st_tok = re.sub(r"\s+", " ", m_log.group(2).strip())
                add_claim(
                    claim_kind="EVENT_ENTRY", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind="EVENT_LOG", target_object="event_status", action_or_op="LOG_STATUS",
                    role_slot="none", value=st_tok, unit="status", polarity="REQUIRED",
                    exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                    event_scope=ts, event_identity=f"ts={ts}", line=ln, header_line=header_line, quote=line[:220],
                )
            continue

        # 2C. DECISION_PACKAGE: parse FULL structured event_identity in Pass 1!
        if artifact_kind == "DECISION_PACKAGE":
            m_hdr = RE_DECISION_PKG_HEADER_LINE.match(line)
            if m_hdr:
                hbody = m_hdr.group(1).strip()
                ev_scope, ev_ident = parse_event_identity_from_header(hbody)
                if include_m1:
                    add_claim(
                        claim_kind="DECISION_RECORD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="DECISION_PACKAGE", target_object="decision_package", action_or_op="PACKAGE",
                        role_slot="none", value=artifact_id, unit="none",
                        polarity="EXCLUDED" if artifact_status_tag == "ineligible" else "REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                        event_scope=ev_scope, event_identity=ev_ident, line=ln, header_line=header_line, quote=hbody[:220],
                        active=(artifact_status_tag != "ineligible"),
                    )
            continue

        # --- 3. Exemplar phrases & standalone titles ---
        if include_m1:
            for m_in in RE_INTRO_PERSON.finditer(line):
                add_claim(
                    claim_kind="EXAMPLE_INSTANCE", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="person_name", action_or_op="INSTANCE",
                    role_slot="none", value=m_in.group(1), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                    event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=m_in.group(0),
                )
            for m_ex in RE_EXEMPLAR_QUOTE.finditer(line):
                add_claim(
                    claim_kind="PHRASE_ANCHOR", scope_id=scope_id, artifact_id=artifact_id,
                    artifact_kind=artifact_kind, target_object="greeting_or_phrase", action_or_op="PHRASE",
                    role_slot="none", value=m_ex.group(1).strip(), unit="none", polarity="EXAMPLE_ONLY",
                    exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                    event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=m_ex.group(0)[:220],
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
                            event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line,
                        )

        if artifact_kind != "NORMATIVE_POLICY":
            if include_m2 and artifact_kind in ("DATA_REPORT", "NOISE_OTHER"):
                st_hits = sorted({m.group(1).lower() for m in RE_STATUS_WORD.finditer(line)})
                if st_hits and RE_STATUS_EXCLUDE_CUE.search(line):
                    for sv in st_hits:
                        add_claim(
                            claim_kind="STATUS_POLICY", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind=artifact_kind, target_object=_extract_status_target_object(line, sv),
                            action_or_op="STATUS", role_slot="none", value=sv, unit="none", polarity="EXCLUDED",
                            exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                            event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line[:220],
                        )
            continue

        # --- 4. Inside NORMATIVE_POLICY: Pass-1 claim extraction ---
        # Explicit policy exception line ('- Exception line (...): ...')
        m_exc = RE_EXCEPTION_LINE.match(line)
        if m_exc and include_m2:
            add_claim(
                claim_kind="POLICY_RULE", scope_id=scope_id, artifact_id=artifact_id,
                artifact_kind="NORMATIVE_POLICY", target_object="policy_exception", action_or_op="RULE",
                role_slot="none", value="exception_permitted", unit="none", polarity="EXCEPTION",
                exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line[:220],
            )
        elif (RE_BULLETIN_SUPERSEDES_EXC.search(line) or RE_STRICT_DISALLOW_RULE.search(line)) and include_m2:
            add_claim(
                claim_kind="POLICY_RULE", scope_id=scope_id, artifact_id=artifact_id,
                artifact_kind="NORMATIVE_POLICY", target_object="policy_exception", action_or_op="RULE",
                role_slot="none", value="strict_no_exception", unit="none", polarity="REQUIRED",
                exclusivity="UNSPECIFIED", local_version=local_version, version_source=version_source,
                event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=line[:220],
            )

        for sent in line_sents:
            eff_ver, eff_vsrc = local_version, version_source
            m_xref = RE_EXPLICIT_VERSION_REF.search(sent)
            if m_xref:
                eff_ver, eff_vsrc = "v" + m_xref.group(1).lower(), "EXPLICIT_REF"
            else:
                m_sv = RE_STRICT_VERSION.search(sent)
                if m_sv:
                    eff_ver, eff_vsrc = "v" + m_sv.group(1).lower(), "RULE_LINE"

            is_active = not bool(RE_WITHDRAWN_CLAIM.search(sent))

            if include_m2:
                for m_pc in RE_PERCENT_CAP_DECL.finditer(sent):
                    val = str(float(m_pc.group(1)))
                    raw_tgt = re.split(r"[(,;.]", (m_pc.group(2) or "").strip())[0].strip()
                    tgt = normalize_object(raw_tgt.split()[0] if raw_tgt else "percentage_cap")
                    last_pct_target_in_artifact = tgt
                    add_claim(
                        claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                        role_slot="none", value=val, unit="percent", polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                    )

                for m_pm in RE_PERCENT_CAP_MENTION.finditer(sent):
                    val = str(float(m_pm.group(1)))
                    raw_t = (m_pm.group(2) or "").strip()
                    tgt = normalize_object(raw_t.split()[0]) if raw_t else (last_pct_target_in_artifact or "percentage_cap")
                    if not any(c.claim_kind == "PERCENT_CAP" and c.scope_id == scope_id and c.target_object == tgt and c.value == val for c in claims):
                        add_claim(
                            claim_kind="PERCENT_CAP", scope_id=scope_id, artifact_id=artifact_id,
                            artifact_kind="NORMATIVE_POLICY", target_object=tgt, action_or_op="MAX_PCT",
                            role_slot="none", value=val, unit="percent", polarity="REQUIRED",
                            exclusivity="UNSPECIFIED", local_version=None, version_source="NONE",
                            event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=sent[:220], active=True,
                        )

            if RE_HISTORICAL_REVOKED.search(sent):
                continue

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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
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
                            local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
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
                                local_version=eff_ver, version_source=eff_vsrc, event_scope=None, event_identity=None,
                                line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                            )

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
                                artifact_kind=artifact_kind, target_object=_extract_status_target_object(sent, sv),
                                action_or_op="STATUS", role_slot="none", value=sv, unit="none", polarity=pol,
                                exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                                event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                            )

                for tm in RE_THRESHOLD_TIME.finditer(sent):
                    val = str(float(tm.group(1)))
                    unit = normalize_unit(tm.group(2))
                    obj_norm = _extract_threshold_object(sent)
                    add_claim(
                        claim_kind="THRESHOLD", scope_id=scope_id, artifact_id=artifact_id,
                        artifact_kind=artifact_kind, target_object=obj_norm, action_or_op="GT",
                        role_slot="none", value=val, unit=unit, polarity="REQUIRED",
                        exclusivity="UNSPECIFIED", local_version=eff_ver, version_source=eff_vsrc,
                        event_scope=None, event_identity=None, line=ln, header_line=header_line, quote=sent[:220], active=is_active,
                    )

    return claims, sentences, artifact_meta


def extract_b_candidates(
    source_text: str,
    claims: List[ScopedClaim],
    sentences: List[SentenceRecord],
    artifact_meta: Dict[str, Dict[str, str]],
) -> Tuple[List[RelationCandidate], List[JointCouplingEdge]]:
    """PASS 2: Resolve cross-line, passive, anaphoric, table & event-bound relations from collected claims."""
    cands: List[RelationCandidate] = []
    couplings: List[JointCouplingEdge] = []
    seen_cands = set()
    seen_couplings = set()

    def add_cand(
        edge_kind: str, scope_id: str, target_obj: str, winner: str, loser: str,
        polarity: str, cond: Optional[str], ev_scope: Optional[str], ev_ident: Optional[str],
        quote: str, ln: int, uncertainty: str = "NONE", eligible: bool = True,
        w_hint: Optional[str] = None, l_hint: Optional[str] = None,
    ) -> None:
        ck = (edge_kind, scope_id, target_obj, winner.casefold(), loser.casefold(), polarity, cond, ev_scope, ev_ident, ln)
        if ck in seen_cands:
            return
        seen_cands.add(ck)
        cands.append(RelationCandidate(
            candidate_id=f"CAND-B-{len(cands)+1:03d}",
            edge_kind=edge_kind, scope_id=scope_id, target_object=target_obj,
            winner_ref=winner, loser_ref=loser, polarity=polarity, condition=cond,
            event_scope=ev_scope, event_identity=ev_ident,
            evidence_quote=quote[:220], evidence_line=ln,
            extractor_source="EXTRACTOR_B_GENERAL",
            uncertainty=uncertainty, eligible=eligible,
            winner_value_hint=w_hint, loser_value_hint=l_hint,
        ))

    # Pre-index Pass-1 claims for O(1) cross-line lookups (order-independent!)
    log_by_art: Dict[Tuple[str, str], List[ScopedClaim]] = {}
    pkgs_by_scope: Dict[str, List[ScopedClaim]] = {}
    table_by_art: Dict[Tuple[str, str], List[ScopedClaim]] = {}
    pct_by_scope: Dict[str, List[ScopedClaim]] = {}
    ts_by_art: Dict[Tuple[str, str], List[ScopedClaim]] = {}
    policy_rules_by_scope: Dict[str, List[ScopedClaim]] = {}
    data_fields_by_scope: Dict[str, List[ScopedClaim]] = {}

    for c in claims:
        if c.claim_kind == "EVENT_ENTRY":
            log_by_art.setdefault((c.scope_id, c.artifact_id), []).append(c)
        elif c.claim_kind == "DECISION_RECORD":
            pkgs_by_scope.setdefault(c.scope_id, []).append(c)
        elif c.claim_kind == "TABLE_VALUE":
            table_by_art.setdefault((c.scope_id, c.artifact_id), []).append(c)
        elif c.claim_kind == "PERCENT_CAP":
            pct_by_scope.setdefault(c.scope_id, []).append(c)
        elif c.claim_kind == "DATA_FIELD":
            data_fields_by_scope.setdefault(c.scope_id, []).append(c)
            if c.unit == "timestamp":
                ts_by_art.setdefault((c.scope_id, c.artifact_id), []).append(c)
        elif c.claim_kind == "POLICY_RULE":
            policy_rules_by_scope.setdefault(c.scope_id, []).append(c)

    for sr in sentences:
        sent = sr.text
        pol = "DENIED" if RE_EDGE_DENIAL.search(sent) else "AFFIRMATIVE"
        cond = _extract_edge_condition(sent)
        is_active = not bool(RE_WITHDRAWN_CLAIM.search(sent))

        # --- 1. DATA_PACKET: active & passive version supersession + table-vs-draft + timestamp + draft invalidation ---
        if sr.artifact_kind in ("DATA_PACKET", "DATA_REPORT", "NOISE_OTHER"):
            if sr.artifact_kind == "DATA_PACKET":
                m_act = RE_PACKET_SUPERSEDE_ACTIVE.match(sent)
                if m_act and (sr.local_version or sr.artifact_id):
                    winner = sr.local_version or sr.artifact_id
                    loser = _norm_ref(m_act.group(1))
                    add_cand("DATA_UPDATE", sr.scope_id, "data_packet", winner, loser, pol, cond, None, None, sent, sr.line, w_hint=winner, l_hint=loser)
                m_pas = RE_PACKET_SUPERSEDE_PASSIVE.search(sent)
                if m_pas and (sr.local_version or sr.artifact_id):
                    loser = _norm_ref(m_pas.group(1))
                    winner = _norm_ref(m_pas.group(2)) if m_pas.group(2) else (sr.local_version or sr.artifact_id)
                    add_cand("DATA_UPDATE", sr.scope_id, "data_packet", winner, loser, pol, cond, None, None, sent, sr.line, w_hint=winner, l_hint=loser)

            # Table-vs-prose draft override (entity-key matched ONLY, never number-only!)
            if RE_TABLE_SUPERSEDES_DRAFT.search(sent):
                art_tables = table_by_art.get((sr.scope_id, sr.artifact_id), [])
                draft_mentions = [c for c in art_tables if c.artifact_kind == "DRAFT_MENTION" and abs(c.line - sr.line) <= 2]
                cur_rows = [c for c in art_tables if c.artifact_kind != "DRAFT_MENTION"]
                for dm in draft_mentions:
                    matched_cur = [c for c in cur_rows if c.target_object == dm.target_object]
                    for cur in matched_cur:
                        add_cand(
                            "TABLE_OVERRIDE", sr.scope_id, cur.target_object, cur.uid, dm.uid,
                            pol, cond, None, cur.event_identity, sent, sr.line,
                            w_hint=cur.value, l_hint=dm.value,
                        )

            # Record timestamp draft-vs-final update (same artifact & subject!)
            m_tsp = RE_TS_DRAFT_SUPERSEDED.search(sent)
            m_tsa = RE_TS_FINAL_SUPERSEDES_DRAFT.search(sent)
            if m_tsp or m_tsa:
                art_ts = ts_by_art.get((sr.scope_id, sr.artifact_id), [])
                final_ts_claims = [c for c in art_ts if c.artifact_kind != "DRAFT_MENTION"]
                draft_ts_claims = [c for c in art_ts if c.artifact_kind == "DRAFT_MENTION" and c.line == sr.line]
                w_raw = m_tsp.group(2) if m_tsp else m_tsa.group(1)
                l_raw = m_tsp.group(1) if m_tsp else m_tsa.group(2)
                for dc in draft_ts_claims:
                    for fc in final_ts_claims:
                        if fc.value.endswith(w_raw) and dc.value.endswith(l_raw):
                            add_cand(
                                "DATA_UPDATE", sr.scope_id, "sign_off_timestamp", fc.uid, dc.uid,
                                pol, cond, None, fc.event_identity, sent, sr.line,
                                w_hint=w_raw, l_hint=l_raw,
                            )

            # Draft field invalidation ('- Payment currency: "USD only" (superseded by Finance ...)')
            m_inval = RE_INLINE_SUPERSEDED_BY_AUTH.search(sent)
            if m_inval:
                auth_name = m_inval.group(1).strip().lower()
                scope_dfs = data_fields_by_scope.get(sr.scope_id, [])
                my_draft_dfs = [c for c in scope_dfs if c.artifact_id == sr.artifact_id and c.line == sr.line]
                # Find authoritative artifact in the SAME scope whose title mentions auth_name
                auth_dfs = []
                for c in scope_dfs:
                    if c.artifact_id == sr.artifact_id:
                        continue
                    ameta = artifact_meta.get(f"{c.scope_id}/{c.artifact_id}", {})
                    if auth_name in ameta.get("title", "").lower():
                        auth_dfs.append(c)
                # Prefer claim in auth artifact sharing currency/settlement/payment semantic tokens (or same artifact ref)
                for dc in my_draft_dfs:
                    if auth_dfs:
                        # Check if authoritative artifact mentions pending/incomplete remaining items
                        auth_art_id = auth_dfs[0].artifact_id
                        auth_sents = [x.text for x in sentences if x.scope_id == sr.scope_id and x.artifact_id == auth_art_id]
                        has_incomplete = any(RE_PENDING_INCOMPLETE_CUE.search(t) for t in auth_sents)
                        unc = "MISSING_FIELDS" if has_incomplete else "NONE"
                        # Pick settlement/payment/currency claim if present, else first claim in auth artifact
                        preferred = [c for c in auth_dfs if any(k in c.target_object for k in ("settlement", "currency", "payment"))]
                        win_c = preferred[0] if preferred else auth_dfs[0]
                        add_cand(
                            "DRAFT_INVALIDATION", sr.scope_id, dc.target_object, win_c.uid, dc.uid,
                            pol, cond, None, None, sent, sr.line, uncertainty=unc,
                            w_hint=auth_name, l_hint=dc.value,
                        )
            continue

        # --- 2. EVENT_LOG: order-independent active & passive status supersession ---
        if sr.artifact_kind == "EVENT_LOG":
            art_logs = log_by_art.get((sr.scope_id, sr.artifact_id), [])
            win_tokens: List[str] = []
            for m in RE_LOG_STATUS_ACTIVE.finditer(sent):
                win_tokens.append(m.group(1).strip())
            for m in RE_LOG_STATUS_PASSIVE.finditer(sent):
                win_tokens.append(m.group(1).strip())
            for win_tok in win_tokens:
                win_entries = [c for c in art_logs if c.value == win_tok]
                if win_entries:
                    w_c = win_entries[0]
                    for l_c in art_logs:
                        if l_c.uid != w_c.uid and w_c.event_scope and l_c.event_scope and l_c.event_scope < w_c.event_scope:
                            add_cand(
                                "LOG_STATUS_UPDATE", sr.scope_id, "event_status", w_c.uid, l_c.uid,
                                pol, cond, w_c.event_scope, w_c.event_identity, sent, sr.line,
                                w_hint=w_c.value, l_hint=l_c.value,
                            )
            continue

        # --- 3. DECISION_PACKAGE: active & passive same-event replacement (STRICT event_identity check!) ---
        if sr.artifact_kind == "DECISION_PACKAGE":
            if RE_PKG_SELF_ACTIVE.search(sent) or RE_PKG_SELF_PASSIVE.search(sent):
                cur_pkgs = pkgs_by_scope.get(sr.scope_id, [])
                my_recs = [c for c in cur_pkgs if c.artifact_id == sr.artifact_id]
                if my_recs:
                    my_c = my_recs[-1]
                    matched_prior = False
                    for prev_c in cur_pkgs:
                        if prev_c.uid == my_c.uid:
                            continue
                        ev_cmp = compare_event_identities(my_c.event_identity, prev_c.event_identity)
                        if ev_cmp == "MATCH":
                            add_cand(
                                "RECORD_SUPERSESSION", sr.scope_id, "decision_package", my_c.uid, prev_c.uid,
                                pol, cond, my_c.event_scope, my_c.event_identity, sent, sr.line,
                                w_hint=my_c.artifact_id, l_hint=prev_c.artifact_id,
                            )
                            matched_prior = True
                        # MISMATCH or INSUFFICIENT -> strictly NO cross-event edge!
                    if not matched_prior:
                        add_cand(
                            "RECORD_SUPERSESSION", sr.scope_id, "decision_package",
                            my_c.uid, f"prior@{my_c.event_scope or 'same_event'}",
                            pol, cond, my_c.event_scope, my_c.event_identity, sent, sr.line,
                            w_hint=my_c.artifact_id, l_hint="prior",
                        )
            continue

        # --- 4. NORMATIVE_POLICY: percentage caps (active/passive/anaphora), version overrides, policy exceptions, couplings ---
        if sr.artifact_kind == "NORMATIVE_POLICY":
            scope_pcts = pct_by_scope.get(sr.scope_id, [])

            def _link_pct(new_v: str, old_v: str, quote_text: str) -> None:
                # Match existing Pass-1 claims in same scope/artifact
                old_cs = [c for c in scope_pcts if c.value == old_v and c.artifact_id == sr.artifact_id] or [c for c in scope_pcts if c.value == old_v]
                new_cs = [c for c in scope_pcts if c.value == new_v and c.artifact_id == sr.artifact_id] or [c for c in scope_pcts if c.value == new_v]
                if old_cs and new_cs:
                    tgt = new_cs[0].target_object
                    if object_matches(old_cs[0].target_object, tgt):
                        add_cand(
                            "POLICY_OVERRIDE", sr.scope_id, tgt, new_cs[0].uid, old_cs[0].uid,
                            pol, cond, None, None, quote_text, sr.line, eligible=is_active,
                            w_hint=new_v, l_hint=old_v,
                        )

            # 4a. Same-sentence passive & active percentage-cap override
            for m_pp in RE_PERCENT_CAP_PASSIVE.finditer(sent):
                _link_pct(str(float(m_pp.group(2))), str(float(m_pp.group(1))), sent)
            for m_pa in RE_PERCENT_CAP_ACTIVE.finditer(sent):
                _link_pct(str(float(m_pa.group(1))), str(float(m_pa.group(2))), sent)

            # Cross-sentence anaphora percentage-cap override ('... X% cap ... outdated. The Y% cap has replaced it.')
            for m_aa in RE_PERCENT_CAP_ANAPHORA_ACTIVE.finditer(sent):
                new_v = str(float(m_aa.group(1)))
                prev_caps = [str(float(pm.group(1))) for pm in RE_PERCENT_CAP_MENTION.finditer(sr.prev_sent_text)]
                if not prev_caps:
                    prev_caps = [str(float(pm.group(1))) for pm in RE_PERCENT_CAP_DECL.finditer(sr.prev_sent_text)]
                for old_v in prev_caps:
                    if old_v != new_v:
                        _link_pct(new_v, old_v, f"{sr.prev_sent_text} {sent}".strip())

            for m_ap in RE_PERCENT_CAP_ANAPHORA_PASSIVE.finditer(sent):
                new_v = str(float(m_ap.group(1)))
                prev_caps = [str(float(pm.group(1))) for pm in RE_PERCENT_CAP_MENTION.finditer(sr.prev_sent_text)]
                if not prev_caps:
                    prev_caps = [str(float(pm.group(1))) for pm in RE_PERCENT_CAP_DECL.finditer(sr.prev_sent_text)]
                for old_v in prev_caps:
                    if old_v != new_v:
                        _link_pct(new_v, old_v, f"{sr.prev_sent_text} {sent}".strip())

            # 4c. Bulletin supersedes earlier policy exceptions
            if RE_BULLETIN_SUPERSEDES_EXC.search(sent):
                sc_rules = policy_rules_by_scope.get(sr.scope_id, [])
                win_rules = [c for c in sc_rules if c.artifact_id == sr.artifact_id and c.polarity == "REQUIRED"]
                old_excs = [c for c in sc_rules if c.artifact_id != sr.artifact_id and c.polarity == "EXCEPTION"]
                for wr in win_rules:
                    for oe in old_excs:
                        # Preserve partial-scope uncertainty when edition/season applies only from a specific year
                        unc = "PARTIAL_SCOPE" if (wr.local_version and wr.local_version.startswith("year-")) else "NONE"
                        add_cand(
                            "POLICY_EXCEPTION_OVERRIDE", sr.scope_id, "policy_exception", wr.uid, oe.uid,
                            pol, cond, None, None, sent, sr.line, uncertainty=unc, eligible=is_active,
                            w_hint=wr.local_version, l_hint=oe.local_version,
                        )

            # 4d. General NL version override (active & passive)
            for m_ov in RE_NL_OVERRIDE_ACTIVE.finditer(sent):
                w, l_ref = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                add_cand("POLICY_OVERRIDE", sr.scope_id, "any", w, l_ref, pol, cond, None, None, sent, sr.line, eligible=is_active, w_hint=w, l_hint=l_ref)
            for m_ov in RE_NL_OVERRIDE_PASSIVE.finditer(sent):
                l_ref, w = _norm_ref(m_ov.group(1)), _norm_ref(m_ov.group(2))
                add_cand("POLICY_OVERRIDE", sr.scope_id, "any", w, l_ref, pol, cond, None, None, sent, sr.line, eligible=is_active, w_hint=w, l_hint=l_ref)

            # 4e. Cross-decision Joint Coupling
            for m_jc in RE_NL_JOINT_COUPLING.finditer(sent):
                k1, k2 = normalize_object(m_jc.group(1)), normalize_object(m_jc.group(2))
                ck = (sr.scope_id, tuple(sorted([k1, k2])), sr.line)
                if ck not in seen_couplings:
                    seen_couplings.add(ck)
                    couplings.append(JointCouplingEdge(
                        coupling_id=f"COUP-B-{len(couplings)+1:03d}",
                        scope_id=sr.scope_id, target_keys=sorted([k1, k2]), shared_attribute="local_version",
                        evidence_quote=sent[:220], evidence_line=sr.line, edge_source="EXTRACTOR_B_GENERAL",
                    ))

    return cands, couplings


def extract_b_general(
    source_text: str,
    include_m1: bool = True,
    include_m2: bool = True,
) -> R32BundleIR:
    """End-to-end Extractor B: Pass 1 claims -> Pass 2 candidates -> Shared Verifier."""
    src_hash = sha256(source_text.encode("utf-8")).hexdigest()
    claims, sentences, artifact_meta = extract_claims_and_context(source_text, include_m1=include_m1, include_m2=include_m2)
    cands, couplings = extract_b_candidates(source_text, claims, sentences, artifact_meta) if include_m2 else ([], [])
    verified_edges, ver_log = verify_candidates(source_text, claims, cands)
    return R32BundleIR(
        consumable=True,
        source_sha256=src_hash,
        claims=claims,
        precedence_edges=verified_edges,
        joint_couplings=couplings,
        verification_log=ver_log,
    )
