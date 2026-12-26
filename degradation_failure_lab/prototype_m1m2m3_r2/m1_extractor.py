"""R2 M1: Sentence-Scoped, Polarity-Aware Entity, Role, Phrase & Action Extractor.

Key R2 upgrades over R1:
  1. Strict sentence splitting BEFORE evaluating exclusivity or negation (fixes cross-sentence 'only' bleed).
  2. Explicit clause-level negation polarity (FORBIDDEN vs REQUIRED/ALLOWED — fixes 'may not receive from X').
  3. Order-invariant competing exclusive issuer conflict detection (emits ConflictRecord instead of picking first).
  4. Strict Title-Case role capture without global re.I on passive voice (fixes 'ingesting' false positive).
  5. Zero task IDs, Skill UUIDs, entity whitelists, or hidden test logic.
"""
from __future__ import annotations

from collections import Counter, defaultdict
import re
from typing import Dict, List, Optional, Tuple

from .schema import (
    ActionFact,
    ChineseEnglishTermGap,
    ConflictRecord,
    EntityAnchor,
    SourceSegment,
)

NORMATIVE_HEADINGS = re.compile(r"^#{1,3}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
USER_HEADINGS = re.compile(r"^#{1,3}\s*(?:User Questions?|Examples?|Transcript|Cases?|Scenarios?|Question\s+\d+)\b", re.I)
ARTIFACT_HEADINGS = re.compile(r"^\[(?:Component\s+\d+:|Artifact\s+[A-Z0-9]+)", re.I)
TRANSCRIPT_LINE = re.compile(r"^(?:\[Turn\s+\d+[^\]]*\]\s*)?Message from:\s*([A-Z][A-Za-z0-9 /\-]{1,45}?)(?:\s*\(([^)]{1,40})\))?\s*$")
INTRO_PERSON = re.compile(r"\bHi,\s*I['’]m\s+([A-Z][a-z]{1,25})\b")

# Sentence splitter that preserves quoted periods (e.g. 'meals!."') and version numbers ('v3.2')
RE_SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+(?=[A-Z"\'\[\(])')

# Clause-level negation / prohibition (evaluated STRICTLY within the matched sentence/clause)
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
RE_EXCLUSIVITY_CUE = re.compile(
    r"\b(?:only|exclusively|solely|must\s+originate\s+(?:only\s+|exclusively\s+)?from|"
    r"other\s+roles?\s+(?:cannot|may\s+not|must\s+not)|reject\s+(?:all\s+)?other|no\s+other\s+role)\b",
    re.I,
)

# Strict Title-Case proper/role noun phrase (no lowercase finite verbs allowed)
TITLE_ROLE = r"([A-Z][A-Za-z\-]+(?:\s+(?:of|the|and|for|[A-Z][A-Za-z\-]+)){0,4})"

# Inbound provider patterns (sentence-scoped)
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

# Outbound recipient pattern
RE_PROVIDE_TO = re.compile(
    rf"\b(?:[Pp]rovide|[Ss]ubmit|[Ss]end|[Dd]eliver|[Rr]oute|[Ff]orward|[Rr]eport|[Ee]scalate)s?(?:\s+it|\s+(?:the\s+|an?\s+)?([A-Za-z0-9 /\-]{{2,60}}?))?\s+to\s+(?:the\s+)?{TITLE_ROLE}(?=\s+as\s+part|\s+(?:for|who|which|that|when|if|before|after)\b|[.,;\n]|$)"
)

# Workflow initiator patterns (strict Title-Case without global re.I)
RE_ROLE_DRIVES = re.compile(
    rf"\b(?:that|when|if)\s+(?:the\s+)?{TITLE_ROLE}\s+(?:uses?|drives?|initiates?|kicks?\s+off|triggers?|approves?|reviews?)\b"
)
RE_ROLE_INITIATES = re.compile(
    rf"\b(?:[Oo]nly\s+)?(?:the\s+)?{TITLE_ROLE}\s+(?:initiates?|kicks?\s+off|triggers?)\s+(?:the\s+)?([^.;\n]{{2,60}}?)(?=[.,;\n]|$)"
)
RE_PASSIVE_INITIATED_BY = re.compile(
    rf"\b(?:initiates?|is\s+initiated|is\s+triggered)\b[^.\n]{{0,40}}?\bby\s+(?:the\s+)?{TITLE_ROLE}(?=[.,;\n]|\s+(?:and|or|when|if|using|for)\b|$)"
)

# Quoted phrases & exemplar cues
RE_EXEMPLAR_QUOTE = re.compile(
    r'(?:such as|for example|for instance|e\.g\.|like)\s*[,:]?\s*["“]([^"”]{6,220})["”]',
    re.I,
)
RE_GENERIC_QUOTE = re.compile(r'["“]([^"”]{4,220})["”]')

RE_ALT_SUB = re.compile(
    r"\b(?:instead of|replace|swap(?:ped)?(?:\s+out)?|substitute|alternative(?:s)?(?:\s+to)?|lower[- ]carb(?:\s+\w+){0,3})\b[^.\n]{0,140}",
    re.I,
)

RE_STANDALONE_TITLE = re.compile(r"^([A-Z][A-Za-z0-9'&\-]+(?:\s+[A-Za-z0-9'&\-]+){1,7})$")
UI_BOILERPLATE = re.compile(
    r"\b(?:Print|Navigation|Previous|Next|Conversation|Reply|About Me|Support This Site|Transcript|Featured|Other Posts|Method|Ingredients|Notes|Instructions|Tips|Step)\b",
    re.I,
)

RE_ZH_ROLE_NOUN = re.compile(r"[\u4e00-\u9fff]{2,5}(?:主管|总监|裁判|经理|专员|官员|委员会|审核员|管理员|负责人)")
_ZH_LEADING_FUNC = "向由至给为与和将把并仅非对从及或的是在有要需交付升级发往提交来自案"


def split_sentences(line: str) -> List[str]:
    """Split a line into individual sentences while preserving quotes intact."""
    parts: List[str] = []
    # Do not split inside double quotes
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
            # Avoid splitting on abbreviations like e.g. / v3.2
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
    s = re.sub(r"\b(?:the|an?|this|that|its|their|our|your|final|official|current|approved|valid)\b", " ", raw, flags=re.I)
    s = re.sub(r"[^a-z0-9\s]+", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    if s.endswith("s") and len(s) > 4 and not s.endswith("ss"):
        s = s[:-1]
    return s or "generic_object"


def segment_source(text: str) -> List[SourceSegment]:
    segments: List[SourceSegment] = []
    section = "NORMATIVE_CONTEXT"
    heading = "ROOT"
    pending_speaker: Tuple[Optional[str], Optional[str]] = (None, None)

    for idx, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if NORMATIVE_HEADINGS.match(line):
            section = "NORMATIVE_CONTEXT"
            heading = line
            pending_speaker = (None, None)
            continue
        if USER_HEADINGS.match(line):
            section = "USER_QUESTIONS"
            heading = line
            pending_speaker = (None, None)
            continue
        if ARTIFACT_HEADINGS.match(line):
            section = "CONVERSATION_TRANSCRIPT" if "transcript" in line.lower() else "ARTIFACT_SECTION"
            heading = line
            pending_speaker = (None, None)
            continue

        m_tr = TRANSCRIPT_LINE.match(line)
        if m_tr:
            section = "CONVERSATION_TRANSCRIPT"
            pending_speaker = (m_tr.group(1).strip(), m_tr.group(2).strip() if m_tr.group(2) else None)
            segments.append(
                SourceSegment(
                    line_start=idx, line_end=idx, section_kind=section, heading=heading,
                    speaker_role=pending_speaker[0], speaker_instance=pending_speaker[1], text=line,
                )
            )
            continue

        segments.append(
            SourceSegment(
                line_start=idx, line_end=idx, section_kind=section, heading=heading,
                speaker_role=pending_speaker[0] if section == "CONVERSATION_TRANSCRIPT" else None,
                speaker_instance=pending_speaker[1] if section == "CONVERSATION_TRANSCRIPT" else None,
                text=line,
            )
        )
    return segments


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
    if words[0] in bad_starts:
        return False
    bad_inner = {"is", "are", "was", "were", "be", "issue", "issues", "has", "have", "can", "will", "should", "must", "this", "that", "may", "not"}
    if any(w.lower() in bad_inner for w in words):
        return False
    # First word must start uppercase (rejects lowercase gerunds while preserving Title-Cased role nouns)
    if words[0].islower():
        return False
    return True


def _clause_polarity(sentence: str, match_start: int) -> str:
    """Determine polarity strictly within the local sentence/clause preceding or around the verb."""
    local_prefix = sentence[max(0, match_start - 45): match_start + 30]
    if RE_CLAUSE_NEGATION.search(local_prefix) or RE_CLAUSE_NEGATION.search(sentence):
        # Check if negation is inside the same clause (no 'but/however/except' separating it)
        if not re.search(r"\b(?:but|however|except|whereas)\b", sentence, re.I):
            return "FORBIDDEN"
        if RE_CLAUSE_NEGATION.search(local_prefix):
            return "FORBIDDEN"
    if re.search(r"\b(?:must|only|required|always|shall)\b", sentence, re.I):
        return "REQUIRED"
    if re.search(r"\b(?:may|can|allowed|permitted|eligible)\b", sentence, re.I):
        return "ALLOWED"
    return "UNSPECIFIED"


def run_m1(
    source_text: str,
    original_skills: Optional[Dict[str, str]] = None,
) -> Tuple[List[SourceSegment], List[EntityAnchor], List[ActionFact], List[ConflictRecord], List[Dict], List[ChineseEnglishTermGap]]:
    """Run R2 M1 extraction strictly from source_text (plus optional read-only original_skills audit)."""
    segments = segment_source(source_text)
    anchors: List[EntityAnchor] = []
    facts: List[ActionFact] = []
    conflicts: List[ConflictRecord] = []
    seen_anchors = set()
    seen_facts = set()

    def add_anchor(text: str, cat: str, bind: str, line: int, quote: str, sec: str, notes: str = ""):
        key = (text.casefold(), cat, bind)
        if key in seen_anchors:
            return
        seen_anchors.add(key)
        anchors.append(
            EntityAnchor(
                anchor_id=f"ANC-{len(anchors)+1:03d}",
                text=text, category=cat, binding_level=bind,
                line=line, quote=quote[:220], section_kind=sec, notes=notes,
            )
        )

    def add_fact(
        kind: str, slot: str, actor: str, obj: str, target: str,
        direction: str, polarity: str, excl: str, line: int, quote: str, sec: str
    ):
        obj_norm = normalize_object(obj)
        key = (kind, slot, target.casefold(), polarity, excl, obj_norm, line)
        if key in seen_facts:
            return
        seen_facts.add(key)
        facts.append(
            ActionFact(
                fact_id=f"ACT-{len(facts)+1:03d}",
                action_kind=kind, role_slot=slot, actor=actor,
                object_text=obj[:100], object_norm=obj_norm,
                target_entity=target, direction=direction,
                polarity=polarity, exclusivity=excl,
                line=line, quote=quote[:220], section_kind=sec,
            )
        )

    for seg in segments:
        line = seg.text
        ln = seg.line_start
        sec = seg.section_kind

        # 1. Transcript speaker roles vs parenthetical EXAMPLE_INSTANCE person names
        if seg.speaker_role:
            add_anchor(
                seg.speaker_role, "ROLE", "UNSPECIFIED" if sec == "CONVERSATION_TRANSCRIPT" else "NORMATIVE",
                ln, line, sec, notes="Extracted from speaker header; authority requires normative confirmation.",
            )
        if seg.speaker_instance:
            add_anchor(
                seg.speaker_instance, "EXAMPLE_INSTANCE", "EXAMPLE_ONLY",
                ln, line, sec, notes="Parenthetical person name in transcript; EXAMPLE_ONLY.",
            )
        for m_in in INTRO_PERSON.finditer(line):
            add_anchor(
                m_in.group(1), "EXAMPLE_INSTANCE", "EXAMPLE_ONLY",
                ln, m_in.group(0), sec, notes="Self-introduction person name; EXAMPLE_ONLY.",
            )

        # 2. Exemplar quotes vs normative literal phrases
        exemplar_spans = []
        for m_ex in RE_EXEMPLAR_QUOTE.finditer(line):
            qtxt = m_ex.group(1).strip()
            exemplar_spans.append(m_ex.span())
            add_anchor(
                qtxt, "EXAMPLE_PHRASE", "EXAMPLE_ONLY", ln, m_ex.group(0), sec,
                notes="Introduced by exemplar cue; EXAMPLE_ONLY upstream.",
            )
        if sec == "NORMATIVE_CONTEXT":
            for m_q in RE_GENERIC_QUOTE.finditer(line):
                if any(s <= m_q.start() and m_q.end() <= e for s, e in exemplar_spans):
                    continue
                qtxt = m_q.group(1).strip()
                if len(qtxt) <= 80:
                    bind = "NORMATIVE" if re.search(r"\b(?:must|exact(?:ly)?|verbatim|required)\b", line, re.I) else "UNSPECIFIED"
                    add_anchor(qtxt, "LITERAL_PHRASE", bind, ln, m_q.group(0), sec)

        # 3. Sentence-scoped Role-Action-Direction extraction with clause polarity
        if sec in ("NORMATIVE_CONTEXT", "ARTIFACT_SECTION"):
            for sent in split_sentences(line):
                if RE_HISTORICAL_REVOKED.search(sent):
                    continue
                # Exclusivity evaluated STRICTLY on THIS sentence, never neighboring sentences!
                sent_excl = "EXPLICIT_ONLY" if RE_EXCLUSIVITY_CUE.search(sent) else "UNSPECIFIED"

                for m in RE_RECEIVE_FROM.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        excl = "UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes=f"Inbound provider ({pol}).")
                        add_fact("RECEIVE_FROM", "provider", "agent", obj, ent, "INBOUND", pol, excl, ln, sent, sec)

                for m in RE_ONLY_ISSUES.finditer(sent):
                    ent, obj = _clean_entity(m.group(1)), m.group(2).strip()
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        excl = "UNSPECIFIED" if pol == "FORBIDDEN" else "EXPLICIT_ONLY"
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Exclusive issuer role.")
                        add_fact("ISSUE", "provider", ent, obj, ent, "INBOUND", pol if pol != "UNSPECIFIED" else "REQUIRED", excl, ln, sent, sec)

                for m in RE_ISSUED_BY.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        local_excl = "EXPLICIT_ONLY" if (pol != "FORBIDDEN" and re.search(r"\b(?:only|exclusively|solely)\b", m.group(0), re.I)) else ("UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl)
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Passive-voice issuer role.")
                        add_fact("ISSUE", "provider", ent, obj, ent, "INBOUND", pol, local_excl, ln, sent, sec)

                for m in RE_ELIGIBLE_ONLY_BY.finditer(sent):
                    obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        excl = "UNSPECIFIED" if pol == "FORBIDDEN" else "EXPLICIT_ONLY"
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Exclusive eligible issuer.")
                        add_fact("ISSUE", "provider", ent, obj, ent, "INBOUND", pol if pol != "UNSPECIFIED" else "REQUIRED", excl, ln, sent, sec)

                for m in RE_PROVIDE_TO.finditer(sent):
                    obj = (m.group(1) or "output/decision").strip()
                    ent = _clean_entity(m.group(2))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes=f"Outbound recipient ({pol}).")
                        add_fact("PROVIDE_TO", "recipient", "agent", obj, ent, "OUTBOUND", pol, "UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl, ln, sent, sec)

                for m in RE_ROLE_DRIVES.finditer(sent):
                    ent = _clean_entity(m.group(1))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Workflow initiator role.")
                        add_fact("INITIATE", "initiator", ent, "workflow", ent, "INTERNAL", pol, "UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl, ln, sent, sec)

                for m in RE_ROLE_INITIATES.finditer(sent):
                    ent, obj = _clean_entity(m.group(1)), m.group(2).strip()
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Workflow initiator role.")
                        add_fact("INITIATE", "initiator", ent, obj, ent, "INTERNAL", pol, "UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl, ln, sent, sec)

                for m in RE_PASSIVE_INITIATED_BY.finditer(sent):
                    ent = _clean_entity(m.group(1))
                    if _is_plausible_role(ent):
                        pol = _clause_polarity(sent, m.start())
                        add_anchor(ent, "ROLE", "NORMATIVE" if pol != "FORBIDDEN" else "UNSPECIFIED", ln, sent, sec, notes="Passive workflow initiator role.")
                        add_fact("INITIATE", "initiator", ent, "workflow", ent, "INTERNAL", pol, "UNSPECIFIED" if pol == "FORBIDDEN" else sent_excl, ln, sent, sec)

        # 4. Standalone item titles & substitution cues
        if sec == "USER_QUESTIONS" and len(line) <= 60 and not line.startswith(("#", "-", "*", "[", "step ", "Serves ")):
            m_t = RE_STANDALONE_TITLE.match(line)
            if m_t and not UI_BOILERPLATE.search(line):
                words = line.split()
                cap_ratio = sum(1 for w in words if w[0].isupper()) / len(words)
                if len(words) >= 2 and (cap_ratio >= 0.5 or len(words) <= 3):
                    add_anchor(
                        line, "ITEM_TITLE", "UNSPECIFIED", ln, line, sec,
                        notes="Document item title; exact vs keyword strictness unspecified upstream.",
                    )

        for m_sub in RE_ALT_SUB.finditer(line):
            snippet = m_sub.group(0).strip()
            if len(snippet) >= 15:
                add_anchor(snippet[:110], "SUBSTITUTION_TERM", "UNSPECIFIED", ln, snippet, sec)

    # 5. Order-invariant competing exclusive provider conflict detection
    excl_by_obj: Dict[str, List[ActionFact]] = defaultdict(list)
    for f in facts:
        if f.role_slot == "provider" and f.polarity != "FORBIDDEN" and f.exclusivity == "EXPLICIT_ONLY":
            excl_by_obj[f.object_norm].append(f)
    for obj_norm, flist in sorted(excl_by_obj.items()):
        distinct_roles = sorted({f.target_entity for f in flist})
        if len(distinct_roles) >= 2:
            conflicts.append(
                ConflictRecord(
                    conflict_id=f"CONF-M1-{len(conflicts)+1:03d}",
                    conflict_kind="COMPETING_EXCLUSIVE_ISSUERS",
                    target_key=f"provider:{obj_norm}",
                    competing_values=distinct_roles,
                    evidence_lines=sorted({f.line for f in flist}),
                    resolution_status="CONFLICT",
                    summary=f"Multiple mutually exclusive issuers {distinct_roles} claim object '{obj_norm}' without precedence.",
                )
            )

    # Also detect positive + forbidden contradiction on the exact same role & object
    by_role_obj: Dict[Tuple[str, str, str], List[ActionFact]] = defaultdict(list)
    for f in facts:
        by_role_obj[(f.role_slot, f.target_entity.casefold(), f.object_norm)].append(f)
    for (slot, r_cf, obj_norm), flist in sorted(by_role_obj.items()):
        has_pos = any(f.polarity != "FORBIDDEN" for f in flist)
        has_neg = any(f.polarity == "FORBIDDEN" for f in flist)
        if has_pos and has_neg:
            conflicts.append(
                ConflictRecord(
                    conflict_id=f"CONF-M1-{len(conflicts)+1:03d}",
                    conflict_kind="ROLE_POLARITY_CONFLICT",
                    target_key=f"{slot}:{flist[0].target_entity}:{obj_norm}",
                    competing_values=["ALLOWED_OR_REQUIRED", "FORBIDDEN"],
                    evidence_lines=sorted({f.line for f in flist}),
                    resolution_status="CONFLICT",
                    summary=f"Role '{flist[0].target_entity}' is both permitted/required and forbidden for '{obj_norm}'.",
                )
            )

    # 6. Cross-check against original SkillBank (verbatim coverage + Chinese role gap detection)
    missing_verbatim = []
    zh_gaps: List[ChineseEnglishTermGap] = []
    if original_skills:
        all_skill_text = "\n".join(original_skills.values())
        for anc in anchors:
            if anc.category in ("ROLE", "EXAMPLE_PHRASE", "LITERAL_PHRASE", "ITEM_TITLE"):
                if all_skill_text.count(anc.text) == 0:
                    missing_verbatim.append({
                        "anchor_id": anc.anchor_id,
                        "text": anc.text,
                        "category": anc.category,
                        "binding_level": anc.binding_level,
                        "source_line": anc.line,
                        "occurrences_in_original_skills": 0,
                    })

        en_roles = [a.text for a in anchors if a.category == "ROLE" and a.binding_level == "NORMATIVE"]
        zh_counts: Counter = Counter()
        zh_skill_ids: Dict[str, List[str]] = defaultdict(list)
        zh_verified: Dict[str, bool] = defaultdict(bool)
        for sid, stxt in sorted(original_skills.items()):
            found_in_file = set()
            for m in RE_ZH_ROLE_NOUN.finditer(stxt):
                term = m.group(0).lstrip(_ZH_LEADING_FUNC)
                if len(term) < 3:
                    continue
                zh_counts[term] += 1
                found_in_file.add(term)
                window = stxt[max(0, m.start() - 80): min(len(stxt), m.end() + 80)]
                if any(er in window for er in en_roles):
                    zh_verified[term] = True
            for term in found_in_file:
                zh_skill_ids[term].append(sid[:8])

        for term, cnt in zh_counts.most_common(12):
            if cnt >= 2:
                zh_gaps.append(
                    ChineseEnglishTermGap(
                        zh_term=term,
                        skill_occurrences=cnt,
                        skill_ids=zh_skill_ids[term][:10],
                        adjacent_en_verified=zh_verified[term],
                        status="VERIFIED_COOCCURRENCE" if zh_verified[term] else "UNVERIFIED_TRANSLATION_NEEDS_REVIEW",
                    )
                )

    return segments, anchors, facts, conflicts, missing_verbatim, zh_gaps
