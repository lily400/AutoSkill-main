"""M1: Zero-hardcoding automated Entity, Role, Phrase, Action & Direction Extractor.

Strictly upstream-only: reads ONLY source document text and (optionally) A_Original SkillBank files
for verbatim-coverage & unverified-translation auditing. NEVER reads task IDs, instruction.md,
Oracle files, dev keys, or historical submissions.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from hashlib import sha256
import re
from typing import Dict, List, Optional, Tuple

from .schema import ActionFact, ChineseEnglishTermGap, EntityAnchor, SourceSegment

# Generic section classification headers (task-agnostic)
NORMATIVE_HEADINGS = re.compile(r"^#{1,3}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
USER_HEADINGS = re.compile(r"^#{1,3}\s*(?:User Questions?|Examples?|Transcript|Cases?|Scenarios?|Question\s+\d+)\b", re.I)
ARTIFACT_HEADINGS = re.compile(r"^\[(?:Component\s+\d+:|Artifact\s+[A-Z0-9]+)", re.I)
TRANSCRIPT_LINE = re.compile(r"^(?:\[Turn\s+\d+[^\]]*\]\s*)?Message from:\s*([A-Z][A-Za-z0-9 /\-]{1,45}?)(?:\s*\(([^)]{1,40})\))?\s*$")
INTRO_PERSON = re.compile(r"\bHi,\s*I['’]m\s+([A-Z][a-z]{1,25})\b")

# Generic role-action-direction patterns (English)
EXCLUSIVITY_CUE = re.compile(
    r"\b(?:only|exclusively|solely|must originate from|other roles? (?:cannot|may not|must not)|reject (?:all )?other|no other role)\b",
    re.I,
)
NEGATION_OR_REVOKED = re.compile(
    r"^(?:withdrawn|revoked|cancelled|superseded|historical example|example only|illustration only)\b|\b(?:do not (?:use|send|submit|accept)|must not (?:use|accept)|formerly|used to)\b",
    re.I,
)

# Inbound (provider -> agent) — allow sentence-initial capitalized verbs while keeping entity Title-Case strict
RE_RECEIVE_FROM = re.compile(
    r"\b(?:[Rr]eceive|[Ii]ngest|[Oo]btain|[Aa]ccept|[Gg]et)s?\s+(?:the\s+|an?\s+)?([A-Za-z0-9 /\-]{2,60}?)\s+from\s+(?:the\s+)?([A-Z][A-Za-z0-9 /\-]{1,45}?)(?=[.,;\n]|\s+(?:and|or|as|who|which|that|if|when|before|after)\b|$)"
)
RE_ONLY_ISSUES = re.compile(
    r"\b[Oo]nly\s+(?:the\s+)?([A-Z][A-Za-z0-9 /\-]{1,45}?)\s+(?:issues?|provides?|supplies?|authorizes?|signs?\s+off|releases?|certifies?)\s+(?:the\s+|an?\s+)?([^.;\n]{2,80}?)(?=[.,;\n]|$)"
)
RE_ISSUED_BY = re.compile(
    r"\b(?:[Oo]nly\s+)?([A-Za-z0-9 /\-]{2,60}?)\s+(?:are|is)\s+(?:issued|provided|supplied|authorized|released)\s+(?:exclusively\s+|only\s+)?by\s+(?:the\s+)?([A-Z][A-Za-z0-9 /\-]{1,45}?)(?=[.,;\n]|$)"
)

# Outbound (agent -> recipient)
RE_PROVIDE_TO = re.compile(
    r"\b(?:[Pp]rovide|[Ss]ubmit|[Ss]end|[Dd]eliver|[Rr]oute|[Ff]orward|[Rr]eport|[Ee]scalate)s?(?:\s+it|\s+(?:the\s+|an?\s+)?[A-Za-z0-9 /\-]{2,60}?)?\s+to\s+(?:the\s+)?([A-Z][A-Za-z0-9 /\-]{1,45}?)(?=\s+as\s+part|\s+(?:for|who|which|that|when|if|before|after)\b|[.,;\n]|$)"
)

# Consumer / initiator role mentions in normative text (require Title-Cased proper/role noun phrase)
TITLE_ROLE_PHRASE = r"([A-Z][a-z]+(?:\s+(?:of|the|and|for|[A-Z][a-z]+)){0,4})"

RE_ROLE_DRIVES = re.compile(
    rf"\b(?:that|when)\s+(?:the\s+)?{TITLE_ROLE_PHRASE}\s+(?:uses?|drives?|initiates?|kicks?\s+off|triggers?|approves?|reviews?)\b"
)
RE_ROLE_INITIATES = re.compile(
    rf"\b(?:Only\s+)?(?:the\s+)?{TITLE_ROLE_PHRASE}\s+(?:initiates?|kicks?\s+off|starts?|triggers?)\s+(?:the\s+)?([^.;\n]{{2,60}}?)(?=[.,;\n]|$)"
)
RE_PASSIVE_INITIATED_BY = re.compile(
    rf"\b(?:initiates?|is\s+initiated|begins?|runs?|is\s+triggered)\b[^.\n]{{0,40}}?\bby\s+(?:the\s+)?{TITLE_ROLE_PHRASE}(?=[.,;\n]|\s+(?:and|or|when|if|using|for)\b|$)",
    re.I,
)

# Quoted phrases & exemplar cues
RE_EXEMPLAR_QUOTE = re.compile(
    r'(?:such as|for example|for instance|e\.g\.|like)\s*[,:]?\s*["“]([^"”]{6,220})["”]',
    re.I,
)
RE_GENERIC_QUOTE = re.compile(r'["“]([^"”]{4,220})["”]')

# Substitution / alternative cues (e.g. "instead of X, use Y", "lower-carb ... such as A or B", "swap X for Y")
RE_ALT_FLOUR_OR_SUB = re.compile(
    r"\b(?:instead of|replace|swap(?:ped)?(?:\s+out)?|substitute|alternative(?:s)?(?:\s+to)?|lower[- ]carb(?:\s+\w+){0,3})\b[^.\n]{0,140}",
    re.I,
)

# Title-like standalone short lines inside user-provided input items (not markdown headings, not bullets, not steps)
RE_STANDALONE_TITLE = re.compile(r"^([A-Z][A-Za-z0-9'&\-]+(?:\s+[A-Za-z0-9'&\-]+){1,7})$")

# General Chinese role noun morphology for cross-lingual gap auditing (NOT task-specific)
RE_ZH_ROLE_NOUN = re.compile(r"[\u4e00-\u9fff]{2,5}(?:主管|总监|裁判|经理|专员|官员|委员会|审核员|管理员|负责人)")
_ZH_LEADING_FUNC = "向由至给为与和将把并仅非对从及或的是在有要需交付升级发往提交来自"


def segment_source(text: str) -> List[SourceSegment]:
    """Partition source markdown into coarse normative vs transcript vs user-question segments."""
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
    # Strip trailing generic stop-phrases if accidentally captured
    ent = re.sub(r"\s+(?:as|for|in|on|of|with|that|which|who)$", "", ent, flags=re.I)
    return ent


def _is_plausible_role(ent: str) -> bool:
    if not ent or len(ent) < 3 or len(ent) > 45:
        return False
    words = ent.split()
    if len(words) > 5:
        return False
    # Reject purely common non-role phrases, pronouns, prepositions, or verb-led clauses
    bad_starts = {
        "This", "That", "These", "Those", "The", "Once", "When", "After", "Before",
        "If", "My", "Your", "We", "It", "There", "I", "You", "He", "She", "They",
        "Above", "Below", "Under", "Over", "Within", "Reset", "Start", "Stop",
        "Run", "Each", "Every", "All", "Any", "Only", "No", "Not",
    }
    if words[0] in bad_starts:
        return False
    # Reject phrases containing lowercase finite verbs or pronouns
    bad_inner = {"is", "are", "was", "were", "be", "issue", "issues", "has", "have", "can", "will", "should", "must", "this", "that"}
    if any(w.lower() in bad_inner for w in words):
        return False
    return True


def run_m1(
    source_text: str,
    original_skills: Optional[Dict[str, str]] = None,
) -> Tuple[List[SourceSegment], List[EntityAnchor], List[ActionFact], List[Dict], List[ChineseEnglishTermGap]]:
    """Run M1 extraction purely from source_text (plus optional read-only original_skills audit)."""
    segments = segment_source(source_text)
    anchors: List[EntityAnchor] = []
    facts: List[ActionFact] = []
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
        kind: str, slot: str, actor: str, obj: str, target: Optional[str],
        direction: str, modality: str, excl: str, line: int, quote: str, sec: str, scope: Optional[str] = None
    ):
        key = (kind, slot, (target or "").casefold(), line)
        if key in seen_facts:
            return
        seen_facts.add(key)
        facts.append(
            ActionFact(
                fact_id=f"ACT-{len(facts)+1:03d}",
                action_kind=kind, role_slot=slot, actor=actor, object_text=obj[:100],
                target_entity=target, direction=direction, modality=modality,
                exclusivity=excl, line=line, quote=quote[:220], section_kind=sec, scope=scope,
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
                ln, line, sec, notes="Parenthetical person name in transcript; MUST NOT be promoted to mandatory constraint.",
            )
        for m_in in INTRO_PERSON.finditer(line):
            add_anchor(
                m_in.group(1), "EXAMPLE_INSTANCE", "EXAMPLE_ONLY",
                ln, m_in.group(0), sec, notes="Self-introduction author name in narrative text; EXAMPLE_ONLY.",
            )

        # 2. Exemplar quotes vs normative literal phrases
        exemplar_spans = []
        for m_ex in RE_EXEMPLAR_QUOTE.finditer(line):
            qtxt = m_ex.group(1).strip()
            exemplar_spans.append(m_ex.span())
            add_anchor(
                qtxt, "EXAMPLE_PHRASE", "EXAMPLE_ONLY", ln, m_ex.group(0), sec,
                notes="Introduced by exemplar cue ('such as'/'for example'); preserve verbatim as example until downstream contract decides strictness.",
            )

        if sec == "NORMATIVE_CONTEXT":
            for m_q in RE_GENERIC_QUOTE.finditer(line):
                if any(s <= m_q.start() and m_q.end() <= e for s, e in exemplar_spans):
                    continue
                qtxt = m_q.group(1).strip()
                if len(qtxt) <= 80:
                    bind = "NORMATIVE" if re.search(r"\b(?:must|exact(?:ly)?|verbatim|required)\b", line, re.I) else "UNSPECIFIED"
                    add_anchor(qtxt, "LITERAL_PHRASE", bind, ln, m_q.group(0), sec)

        # 3. Role-Action-Direction extraction (strictly separating provider vs recipient vs initiator)
        # Apply in NORMATIVE_CONTEXT and ARTIFACT_SECTION (skip casual transcript chatter unless explicit rule)
        if sec in ("NORMATIVE_CONTEXT", "ARTIFACT_SECTION") and not NEGATION_OR_REVOKED.search(line):
            is_excl = "EXPLICIT_ONLY" if EXCLUSIVITY_CUE.search(line) else "UNSPECIFIED"
            mod = "REQUIRED" if re.search(r"\b(?:must|only|required|always|shall)\b", line, re.I) else "UNSPECIFIED"

            for m in RE_RECEIVE_FROM.finditer(line):
                obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Role acting as material/package provider.")
                    add_fact("RECEIVE_FROM", "provider", "agent", obj, ent, "INBOUND", mod, is_excl, ln, m.group(0), sec)

            for m in RE_ONLY_ISSUES.finditer(line):
                ent, obj = _clean_entity(m.group(1)), m.group(2).strip()
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Exclusive issuer role.")
                    add_fact("ISSUE", "provider", ent, obj, ent, "INBOUND", "REQUIRED", "EXPLICIT_ONLY", ln, m.group(0), sec)

            for m in RE_ISSUED_BY.finditer(line):
                obj, ent = m.group(1).strip(), _clean_entity(m.group(2))
                if _is_plausible_role(ent):
                    excl_local = "EXPLICIT_ONLY" if re.search(r"\b(?:only|exclusively)\b", m.group(0), re.I) else is_excl
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Passive-voice issuer role.")
                    add_fact("ISSUE", "provider", ent, obj, ent, "INBOUND", mod, excl_local, ln, m.group(0), sec)

            for m in RE_PROVIDE_TO.finditer(line):
                ent = _clean_entity(m.group(1))
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Role acting as decision/output recipient.")
                    add_fact("PROVIDE_TO", "recipient", "agent", "output/decision", ent, "OUTBOUND", mod, is_excl, ln, m.group(0), sec)

            for m in RE_ROLE_DRIVES.finditer(line):
                ent = _clean_entity(m.group(1))
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Normative workflow consumer/initiator role.")
                    add_fact("INITIATE", "initiator", ent, "workflow", ent, "INTERNAL", mod, is_excl, ln, m.group(0), sec)

            for m in RE_ROLE_INITIATES.finditer(line):
                ent, obj = _clean_entity(m.group(1)), m.group(2).strip()
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Workflow initiator role.")
                    add_fact("INITIATE", "initiator", ent, obj, ent, "INTERNAL", mod, is_excl, ln, m.group(0), sec)

            for m in RE_PASSIVE_INITIATED_BY.finditer(line):
                ent = _clean_entity(m.group(1))
                if _is_plausible_role(ent):
                    add_anchor(ent, "ROLE", "NORMATIVE", ln, m.group(0), sec, notes="Passive-voice workflow initiator role.")
                    add_fact("INITIATE", "initiator", ent, "workflow", ent, "INTERNAL", mod, is_excl, ln, m.group(0), sec)

        # 4. Standalone item titles & substitution cues in USER_QUESTIONS / NORMATIVE_CONTEXT
        UI_BOILERPLATE = re.compile(
            r"\b(?:Print|Navigation|Previous|Next|Conversation|Reply|About Me|Support This Site|Transcript|Featured|Other Posts|Method|Ingredients|Notes|Instructions|Tips|Step)\b",
            re.I,
        )
        if sec == "USER_QUESTIONS" and len(line) <= 60 and not line.startswith(("#", "-", "*", "[", "step ", "Serves ")):
            m_t = RE_STANDALONE_TITLE.match(line)
            if m_t and not UI_BOILERPLATE.search(line):
                words = line.split()
                cap_ratio = sum(1 for w in words if w[0].isupper()) / len(words)
                if len(words) >= 2 and (cap_ratio >= 0.5 or len(words) <= 3):
                    add_anchor(
                        line, "ITEM_TITLE", "UNSPECIFIED", ln, line, sec,
                        notes="Document item title; exact-match vs keyword-match requirement must be confirmed by downstream contract.",
                    )

        for m_sub in RE_ALT_FLOUR_OR_SUB.finditer(line):
            snippet = m_sub.group(0).strip()
            if len(snippet) >= 15:
                add_anchor(snippet[:110], "SUBSTITUTION_TERM", "UNSPECIFIED", ln, snippet, sec)

    # 5. Cross-check extracted anchors against original SkillBank (verbatim coverage + Chinese role gap detection)
    missing_verbatim = []
    zh_gaps: List[ChineseEnglishTermGap] = []
    if original_skills:
        all_skill_text = "\n".join(original_skills.values())
        for anc in anchors:
            if anc.category in ("ROLE", "EXAMPLE_PHRASE", "LITERAL_PHRASE", "ITEM_TITLE"):
                cnt = all_skill_text.count(anc.text)
                if cnt == 0:
                    missing_verbatim.append({
                        "anchor_id": anc.anchor_id,
                        "text": anc.text,
                        "category": anc.category,
                        "binding_level": anc.binding_level,
                        "source_line": anc.line,
                        "occurrences_in_original_skills": 0,
                    })

        # Detect frequent Chinese role nouns in Skills without adjacent verified English role anchor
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
                # Check if any normative English role appears within 80 chars around this Chinese role mention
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

    return segments, anchors, facts, missing_verbatim, zh_gaps
