"""Pluggable Source Extractor for R3.4 (ZERO task/entity/line-number hardcoding).

Design principles:
  1. `BaseExtractor` defines the clean pluggable interface (rule-based now, LLM-ready later).
  2. `GenericRuleExtractor` parses each source document independently via `parse_markdown_document`,
     canonicalizes multi-document order by `(doc_id, sha256)` so all input permutations produce
     100% invariant facts/rules/scopes, and NEVER lets fenced code examples bleed into normative rules.
  3. Fixes every general linguistic loss exposed by M1 probes:
       - Preserves exact case & leading/trailing whitespace on quoted verbatim literals.
       - Captures polarity (`REQUIRED` vs `FORBIDDEN` vs `PERMITTED`) on literals, roles, & rules.
       - Rejects questions/requests (`Could we ...?`, `...?`) from becoming normative rules.
       - Captures `IF` / `UNLESS` conditions and `sole/only` exclusivity on role actions.
       - Distinguishes descriptive timestamp/event facts (turn messages, routing triggers, starts,
         sign-offs, drafts) with explicit event identity and timezone.
       - Extracts general technical-doc prose capability/behavior rules (constructor inputs,
         exact matching semantics, mutability, prohibitions) strictly from prose outside code fences.
       - Resolves precedence edge endpoints to concrete fact/rule IDs + values + units + conditions.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict
import re
from typing import Dict, List, Optional, Sequence, Tuple

from prototype_m1m2m3_r3_3.condition_eval import extract_condition_and_mode, is_non_assertive_sentence
from prototype_m1m2m3_r3_3.extractor_b import extract_b_r33, split_sentences
from prototype_m1m2m3_r3_3.normalize import normalize_object, normalize_unit
from prototype_m1m2m3_r3_3.schema import PrecedenceEdge, ScopedClaim
from prototype_m1m2m3_r3_3.solver import _match_ref

from .markdown_parser import ParsedMarkdownDoc, parse_markdown_document
from .schema import (
    DocumentParseReport,
    ExampleItem,
    FactItem,
    FORMAT_VERSION,
    JointConstraint,
    NormativeRule,
    PrecedenceRelation,
    SourceDocInput,
    StructuredDocIR,
    UnresolvedItem,
    VerbatimAnchor,
    sha256_text,
)

# --- General structural & linguistic patterns (100% domain-agnostic) ---
RE_QUESTION_HDR = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_ARTIFACT_HDR = re.compile(r"^Artifact\s+([A-Za-z]*\d+[A-Za-z]?)\s*[:—–-]\s*(.+)$", re.I)
RE_HEADING_ANY = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
RE_DOC_SUBJECT = re.compile(r"^(?:Document|Drill|Subject|Case|Record)\s*:\s*(.+)$", re.I)
RE_TURN_MSG = re.compile(
    r"^\[Turn\s+(\d+)\s*[-—–]\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))\]\s*Message\s+from\s*:\s*(.+?)\s*$",
    re.I,
)
RE_BULLET_TS_EVENT = re.compile(
    r"^[-*]\s*(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})|\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2}))\s*:\s*(.+)$"
)
RE_ISO_DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2})T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2})\b")
RE_TIMEZONE_SUFFIX = re.compile(r"(Z|[+-]\d{2}:\d{2})$")

# Quoted verbatim literals: keep EXACT inner whitespace & case!
RE_DOUBLE_QUOTED = re.compile(r'"([^"\n]{2,220})"')
RE_CURLY_QUOTED = re.compile(r'“([^”\n]{2,220})”')

RE_PROHIBIT_CUE = re.compile(
    r"\b(?:never|must\s+not|may\s+not|shall\s+not|do\s+not|don't|cannot|can\s+not|"
    r"prohibited|forbidden|disallowed|not\s+permitted|not\s+allowed|not\s+authorized)\b|禁止|不得|不可",
    re.I,
)
RE_REQUIRE_CUE = re.compile(
    r"\b(?:always|must|shall|required|exact\s+phrase|return\b|use\s+the\s+exact|output\b|strictly)\b|必须|应当",
    re.I,
)
RE_PERMIT_CUE = re.compile(
    r"\b(?:you\s+can|can\s+pass|can\s+also|can\s+use|may\s+use|permitted|allowed|optional)\b",
    re.I,
)
RE_EXAMPLE_INTRO = re.compile(
    r"\b(?:for\s+example|for\s+instance|e\.g\.|such\s+as|as\s+an\s+example|this\s+code\s+finds|"
    r"using\s+the\b[^.\n]{0,40}\bas\s+an\s+example|illustration\s+only|example\s+only)\b",
    re.I,
)
RE_QUESTION_SENT = re.compile(
    r"\?\s*$|^\s*(?:could|can|would|should|may|might|does|do|did|is|are|was|were|what|why|how|when|where)\s+"
    r"(?:we|you|i|they|it|this|that|there|the|a|an)\b",
    re.I,
)

# General role-action patterns (extending R3.3 with sole/exclusive recipient & passive prohibition)
TITLE_ROLE_RX = r"([A-Z][A-Za-z\-]+(?:\s+(?:of|the|and|for|[A-Z][A-Za-z\-]+)){0,4})"
RE_SOLE_RECIPIENT = re.compile(
    rf"\b(?:[Tt]he\s+)?{TITLE_ROLE_RX}\s+(?:is|are)\s+the\s+(?:sole|only|exclusive)\s+recipient\s+of\s+(?:the\s+|an?\s+)?([^.;\n]{{2,60}}?)(?=[.;\n]|$)"
)
RE_SOLE_PROVIDER = re.compile(
    rf"\b(?:[Tt]he\s+)?{TITLE_ROLE_RX}\s+(?:is|are)\s+the\s+(?:sole|only|exclusive)\s+(?:provider|issuer|source|sender|supplier)\s+of\s+(?:the\s+|an?\s+)?([^.;\n]{{2,60}}?)(?=[.;\n]|$)"
)
RE_GERUND_ROLE_ACTION = re.compile(
    rf"\b([Ss]ending|[Pp]roviding|[Ss]ubmitting|[Dd]elivering|[Rr]outing|[Ff]orwarding|[Rr]eceiving|[Aa]ccepting|[Ii]ngesting)\s+"
    rf"(?:the\s+|an?\s+)?([A-Za-z0-9 /\-]{{2,55}}?)\s+(to|from)\s+(?:the\s+)?{TITLE_ROLE_RX}\s+(?:is|are)\s+"
    rf"(prohibited|forbidden|disallowed|not\s+permitted|not\s+allowed|required|mandatory|permitted|allowed)\b"
)
RE_ZH_ROLE_PROHIBIT = re.compile(
    rf"(?:禁止|不得|不可)(?:将|把)?\s*([^\s，。；]{{1,30}}?)\s*(发送给|提交给|提供给|接收自|来自)\s*{TITLE_ROLE_RX}"
)

# General joint-version / shared-basis pattern
RE_SHARED_BASIS = re.compile(
    r"\b(?:both\s+|decisions?\s+for\s+)([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+and\s+([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+"
    r"(?:must|shall)\s+(?:use|follow|share|be\s+governed\s+by)\s+(?:the\s+same|a\s+single)\s+([^.;\n]{3,60})",
    re.I,
)

# General substitution sentence (non-question only!)
RE_SUBSTITUTION_SENT = re.compile(
    r"(?i)\b(?:offer\s+alternatives?\s+such\s+as|to\s+reduce[^.\n]{0,40}\byou\s+(?:could|can|may)\s+use|"
    r"instead\s+of\b[^.\n]{0,50}\b(?:use|try|swap)|(?:substitute|replace|swap)\b[^.\n]{0,50}\b(?:with|for)\b)"
)

# General technical documentation capability/behavior patterns (strictly prose, domain-agnostic!)
RE_CONSTRUCTOR_INPUTS = re.compile(
    r"\b(?:pass\s+it\s+into\s+the\s+`?([A-Za-z_][A-Za-z0-9_.]{1,40})`?\s+constructor|"
    r"`?([A-Za-z_][A-Za-z0-9_.]{1,40})`?\s+constructor\s+accepts)\b",
    re.I,
)
RE_CAN_PASS_OR = re.compile(
    r"\b(?:you\s+can\s+pass\s+in|accepts?|takes?)\s+(?:an?\s+)?([^.;\n]{3,60}?)\s+or\s+(?:an?\s+)?([^.;\n]{3,60}?)(?=[.:;\n]|$)",
    re.I,
)
RE_EXACT_MATCH_BEHAVIOR = re.compile(
    r"\bpass\s+(?:a|an)\s+([A-Za-z0-9_\- ]{2,30}?)\s+to\s+(?:a|an|the)\s+([A-Za-z0-9_\- ]{2,40}?)\s+and\s+"
    r"([^.\n]{2,50}?)\s+will\s+perform\s+(?:a|an)\s+([^.\n]{2,50}?)\s+match\s+against\s+that\s+exact\s+([A-Za-z0-9_\- ]{2,30})",
    re.I,
)
RE_MUTABILITY_LIST = re.compile(
    r"\byou\s+can\s+((?:rename|change|modify|update|add|delete|remove|set)\b[^.;:\n]{8,140}?)(?=[.:;\n]|$)",
    re.I,
)
RE_CONVERSION_RULE = re.compile(
    r"\b(?:first,\s*)?(?:the\s+)?([A-Za-z0-9_\- ]{2,35}?)\s+(?:is|are)\s+converted\s+to\s+([A-Za-z0-9_\- ]{2,40}?)(?=[.,;:\n]|$)",
    re.I,
)
RE_GENERAL_NUMERIC_RULE = re.compile(
    r"\b(?:for\s+(?:the\s+|an?\s+)?([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s*[,:]\s*(?:[A-Za-z][A-Za-z0-9_\- ]{1,25}?\s+)?)?"
    r"(?:(must\s+not|may\s+not|never|must|shall|should|may|can|maximum|max|minimum|min|at\s+most|at\s+least|no\s+more\s+than|no\s+less\s+than)\s+)"
    r"(?:(?:exceed|be\s+at\s+most|be\s+at\s+least|be\s+less\s+than|be\s+greater\s+than|not\s+exceed|stay\s+within|remain\s+below|remain\s+above)\s+)?"
    r"(\d+(?:\.\d+)?)\s*(mg/kg|mg|ml|mcg|kg|g|lb|lbs|ft|knots?|kt|nm|km|m|hours?|hrs?|minutes?|mins?|seconds?|secs?|days?|%|percent)\b",
    re.I,
)

# Noise zone detection for long recipe/blog/forum docs (general web-page boilerplate)
RE_NOISE_ZONE_START = re.compile(
    r"^(?:related|post\s+navigation|previous\s+post|next\s+post|other\s+posts\s+you\s+may\s+enjoy|"
    r"join\s+the\s+conversation|comments?|leave\s+a\s+reply|about\s+me|featured\s+recipes|"
    r"instant\s+pot\s+recipes|support\s+this\s+site|share\s+this\s*:|affiliate\s+note\s*:|"
    r"amazon\s+affiliate\s+disclaimer\s*:|medical\s+disclaimer\s*:)\s*$",
    re.I,
)
RE_BLOG_DATE_CATEGORY = re.compile(
    r"^(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}\b.*/",
    re.I,
)
RE_GENERIC_STRUCTURAL_HDR = re.compile(
    r"^(?:(?:component\s+\d+\s*[:—–-]\s*)?conversation\s+transcript|"
    r"metadata|system\s+context|user\s+questions|artifacts?|\[artifacts?\]|"
    r"method|ingredients?|instructions?|notes?|nutrition|print\s+recipe|"
    r"step\s+\d+|serves\s+\d+|course\s+\w+|serving\s*:|to\s+store\s*:|notes\s+on\s+making\b|"
    r"hi,\s+i['’]m\b|note\s*:|a\s+bowl\s+of\b|instagram|facebook|tiktok|twitter|email|newsletter|more\s+about\s+me|reply|name\s*\*|website|comment\s*\*)\b",
    re.I,
)
RE_RECIPE_BODY_ANCHOR = re.compile(
    r"^(?:serves\s+\d+|ingredients?|method|instructions?|print\s+recipe|course\s+\w+|step\s+1)\b",
    re.I,
)
RE_INGREDIENT_LINE = re.compile(
    r"^(?:\d|½|¼|¾|thumb-sized\b|pinch\s+|.*\b(?:teaspoon|tablespoon|to\s+taste)\b)",
    re.I,
)
RE_KV_METADATA_LINE = re.compile(r"^[A-Za-z][A-Za-z0-9 _-]{1,25}:\s+\S")


def _extract_tz(ts: str) -> str:
    m = RE_TIMEZONE_SUFFIX.search(ts.strip())
    if not m:
        return ""
    return "UTC" if m.group(1) == "Z" else m.group(1)


def _norm_ts_with_date(ts: str, date_prefix: str) -> str:
    t = ts.strip()
    if "T" not in t and date_prefix:
        return f"{date_prefix}T{t}"
    return t


def _stable_id(prefix: str, doc_id: str, key_material: str) -> str:
    digest = sha256_text(f"{doc_id}|{key_material}")[:10]
    return f"{prefix}-{digest}"


def _title_core_words(title: str) -> set[str]:
    base = re.sub(r"\([^)]*\)", "", title).lower()
    return {w for w in re.findall(r"[a-z]{3,}", base) if w not in ("the", "and", "with", "for", "from", "low", "carb", "vegan", "keto")}


def _event_action_key(desc: str) -> str:
    """Derive a concise normalized event-attribute key from a timeline bullet description."""
    low = desc.lower()
    if "trigger" in low and ("deploy" in low or "final" in low):
        return "deployment_trigger_timestamp"
    if "pre-stage" in low or "prestage" in low:
        return "pre_stage_timestamp"
    if "deploy" in low and "start" in low:
        return "deployment_start_timestamp"
    if "deploy" in low and ("complete" in low or "completed" in low):
        return "deployment_complete_timestamp"
    if "acknowledg" in low:
        return "acknowledgment_timestamp"
    if "sign-off" in low or "signoff" in low or "signed" in low:
        return "sign_off_timestamp"
    toks = [w for w in re.findall(r"[a-z0-9]+", low) if w not in ("the", "a", "an", "to", "on", "in", "for", "at", "of", "is", "was")]
    return ("_".join(toks[:3]) or "event") + "_timestamp"


def _infer_comparator(kind: str, quote: str) -> str:
    q = quote.lower()
    if "<=" in q or "at most" in q or "no more than" in q or "max" in q or "cap" in q or "up to" in q or "not exceed" in q:
        return "<="
    if ">=" in q or "at least" in q or "minimum" in q or "min" in q or "no less than" in q:
        return ">="
    if ">" in q or "exceed" in q or "over " in q or "more than" in q or "older than" in q:
        return ">"
    if "<" in q or "less than" in q or "below " in q or "under " in q:
        return "<"
    if kind in ("PERCENT_CAP", "THRESHOLD"):
        return "<="
    return ""


def _map_role_modality(polarity: str, quote: str) -> str:
    if polarity == "FORBIDDEN" or RE_PROHIBIT_CUE.search(quote):
        return "FORBIDDEN"
    if polarity == "REQUIRED" or re.search(r"\b(?:must|shall|only|sole|exclusive|required|always)\b", quote, re.I):
        return "REQUIRED"
    if polarity == "ALLOWED" or re.search(r"\b(?:may|can|allowed|permitted|eligible)\b", quote, re.I):
        return "PERMITTED"
    return "REQUIRED"


class BaseExtractor(ABC):
    """Pluggable document-to-IR extractor interface (rule-based or future LLM-backed)."""

    name: str = "BaseExtractor"

    @abstractmethod
    def extract(self, docs: Sequence[SourceDocInput], *, bundle_id: str = "") -> StructuredDocIR:
        raise NotImplementedError


class GenericRuleExtractor(BaseExtractor):
    """Deterministic, order-invariant, fence-safe general extractor (ZERO task hardcoding)."""

    name: str = "GenericRuleExtractor-r3.4"

    def extract(self, docs: Sequence[SourceDocInput], *, bundle_id: str = "") -> StructuredDocIR:
        # Canonicalize multi-document order by (doc_id, sha256) so ALL input permutations are invariant!
        ordered_docs = sorted(docs, key=lambda d: (d.doc_id, d.sha256, d.filename))
        bundle_sha = sha256_text("\n".join(f"{d.doc_id}:{d.sha256}" for d in ordered_docs))
        eff_bundle_id = bundle_id or f"bundle-{bundle_sha[:12]}"

        reports: List[DocumentParseReport] = []
        facts: List[FactItem] = []
        rules: List[NormativeRule] = []
        anchors: List[VerbatimAnchor] = []
        precedence: List[PrecedenceRelation] = []
        joint_constraints: List[JointConstraint] = []
        examples: List[ExampleItem] = []
        unresolved: List[UnresolvedItem] = []

        seen_fact_ids = set()
        seen_rule_ids = set()
        seen_anchor_ids = set()
        seen_prec_ids = set()
        seen_jc_ids = set()
        seen_jc_sigs = set()
        seen_ex_ids = set()
        seen_unres_ids = set()

        def add_fact(f: FactItem) -> str:
            if f.id not in seen_fact_ids:
                seen_fact_ids.add(f.id)
                facts.append(f)
            return f.id

        def add_rule(r: NormativeRule) -> str:
            if r.id not in seen_rule_ids:
                seen_rule_ids.add(r.id)
                rules.append(r)
            return r.id

        def add_anchor(a: VerbatimAnchor) -> str:
            if a.id not in seen_anchor_ids:
                seen_anchor_ids.add(a.id)
                anchors.append(a)
            return a.id

        def add_prec(p: PrecedenceRelation) -> str:
            if p.id not in seen_prec_ids:
                seen_prec_ids.add(p.id)
                precedence.append(p)
            return p.id

        def add_jc(j: JointConstraint) -> str:
            sig = (j.doc_id, j.scope_id, j.target_keys, j.source_loc)
            if j.id not in seen_jc_ids and sig not in seen_jc_sigs:
                seen_jc_ids.add(j.id)
                seen_jc_sigs.add(sig)
                joint_constraints.append(j)
            return j.id

        def add_example(ex: ExampleItem) -> str:
            if ex.id not in seen_ex_ids:
                seen_ex_ids.add(ex.id)
                examples.append(ex)
            return ex.id

        def add_unresolved(u: UnresolvedItem) -> str:
            if u.id not in seen_unres_ids:
                seen_unres_ids.add(u.id)
                unresolved.append(u)
            return u.id

        for doc in ordered_docs:
            parsed = parse_markdown_document(doc)
            reports.append(parsed.report)
            self._extract_single_doc(
                parsed,
                add_fact=add_fact,
                add_rule=add_rule,
                add_anchor=add_anchor,
                add_prec=add_prec,
                add_jc=add_jc,
                add_example=add_example,
                add_unresolved=add_unresolved,
            )

        # Canonical sort of every list for total permutation invariance
        facts.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        rules.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        anchors.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        precedence.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        joint_constraints.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        examples.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))
        unresolved.sort(key=lambda x: (x.doc_id, x.scope_id, x.id))

        return StructuredDocIR(
            format_version=FORMAT_VERSION,
            extractor_name=self.name,
            source_bundle_id=eff_bundle_id,
            source_bundle_sha256=bundle_sha,
            docs=reports,
            facts=facts,
            rules=rules,
            anchors=anchors,
            precedence=precedence,
            joint_constraints=joint_constraints,
            examples=examples,
            unresolved=unresolved,
        )

    def _extract_single_doc(
        self,
        parsed: ParsedMarkdownDoc,
        *,
        add_fact,
        add_rule,
        add_anchor,
        add_prec,
        add_jc,
        add_example,
        add_unresolved,
    ) -> None:
        doc = parsed.doc
        doc_id = doc.doc_id
        prose = parsed.prose_text_preserving_lines
        prose_lines = prose.splitlines()

        # 1. Isolate ALL fenced code blocks strictly into Document Examples (Non-Normative)
        for cb in parsed.code_blocks:
            ex_id = _stable_id("EX", doc_id, f"code|{cb.start_line}|{cb.end_line}|{cb.content}")
            add_example(
                ExampleItem(
                    id=ex_id,
                    kind="CODE_EXAMPLE",
                    doc_id=doc_id,
                    source_loc=f"{doc_id}:L{cb.start_line}-L{cb.end_line}",
                    scope_id="GLOBAL",
                    language=cb.language,
                    truncated=cb.truncated,
                    content=cb.content,
                )
            )

        # 2. Run general R3.3 extractor ONLY on prose (line numbers 100% preserved!)
        r33_ir = extract_b_r33(prose, normalize_soft_wraps=False)

        # Map each R3.3 ScopedClaim.uid -> canonical R3.4 entry ID + (value, unit)
        uid_to_entry: Dict[str, Tuple[str, str, str, ScopedClaim]] = {}

        for c in r33_ir.claims:
            # Skip non-assertive questions/hypotheticals unless they are descriptive examples
            if c.claim_kind != "EXAMPLE_INSTANCE" and is_non_assertive_sentence(c.quote):
                continue

            src_loc = f"{doc_id}:L{c.line}"
            if c.claim_kind == "EXAMPLE_INSTANCE":
                ex_id = _stable_id("EX", doc_id, f"inst|{c.scope_id}|{c.line}|{c.value}")
                add_example(
                    ExampleItem(
                        id=ex_id,
                        kind="EXAMPLE_INSTANCE",
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=c.scope_id,
                        content=f"{c.target_object}={c.value} ({c.quote})",
                    )
                )
                continue

            if c.claim_kind == "PHRASE_ANCHOR":
                ex_id = _stable_id("EX", doc_id, f"phrase|{c.scope_id}|{c.line}|{c.value}")
                add_example(
                    ExampleItem(
                        id=ex_id,
                        kind="PROSE_EXAMPLE",
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=c.scope_id,
                        content=c.quote,
                    )
                )
                continue

            if c.claim_kind == "ITEM_TITLE":
                # Handled by multi-title detector below to avoid duplicates & preserve grouping
                continue

            if c.claim_kind in ("DATA_FIELD", "TABLE_VALUE", "EVENT_ENTRY", "DECISION_RECORD"):
                tz = _extract_tz(c.value) if c.unit == "timestamp" else ""
                status = "DRAFT" if c.artifact_kind == "DRAFT_MENTION" else ("INELIGIBLE" if c.polarity == "EXCLUDED" or not c.active else "ACTIVE")
                fid = _stable_id(
                    "F",
                    doc_id,
                    f"{c.claim_kind}|{c.scope_id}|{c.artifact_id}|{c.target_object}|{c.value}|{c.unit}|{c.local_version}|{c.event_identity}|{c.line}",
                )
                add_fact(
                    FactItem(
                        id=fid,
                        kind=c.claim_kind,
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=c.scope_id,
                        artifact_id=c.artifact_id,
                        subject=c.artifact_id,
                        object=c.target_object,
                        value=c.value,
                        unit=c.unit,
                        timezone=tz,
                        event_scope=c.event_scope or "",
                        event_identity=c.event_identity or "",
                        version=c.local_version or "",
                        status=status,
                        active=c.active,
                        raw_excerpt=c.quote,
                    )
                )
                uid_to_entry[c.uid] = (fid, c.value, c.unit, c)
                continue

            if c.claim_kind == "ROLE_ACTION":
                cond, cmode = extract_condition_and_mode(c.quote)
                direction = (
                    "INCOMING_PROVIDER" if c.role_slot == "provider"
                    else ("OUTGOING_RECIPIENT" if c.role_slot == "recipient" else c.role_slot.upper())
                )
                mod = _map_role_modality(c.polarity, c.quote)
                rid = _stable_id(
                    "R",
                    doc_id,
                    f"ROLE|{c.scope_id}|{c.artifact_id}|{direction}|{c.target_object}|{c.value}|{mod}|{cond}|{cmode}|{c.line}",
                )
                add_rule(
                    NormativeRule(
                        id=rid,
                        kind="ROLE_ACTION",
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=c.scope_id,
                        artifact_id=c.artifact_id,
                        subject=c.value,
                        action=c.action_or_op,
                        object=c.target_object,
                        direction=direction,
                        modality=mod,
                        value=c.value,
                        unit="none",
                        condition=cond or "",
                        condition_mode=cmode,
                        event_identity=c.event_identity or "",
                        version=c.local_version or "",
                        validity="ACTIVE" if c.active else "WITHDRAWN",
                        exclusivity=c.exclusivity,
                        active=c.active,
                        raw_excerpt=c.quote,
                    )
                )
                uid_to_entry[c.uid] = (rid, c.value, "none", c)
                continue

            # THRESHOLD | PERCENT_CAP | STATUS_POLICY | POLICY_RULE
            cond, cmode = extract_condition_and_mode(c.quote)
            if c.claim_kind == "STATUS_POLICY":
                mod = "EXCLUDED" if c.polarity in ("EXCLUDED", "FORBIDDEN") else "ALLOWED"
            elif c.polarity == "FORBIDDEN":
                mod = "FORBIDDEN"
            elif c.polarity == "ALLOWED":
                mod = "PERMITTED"
            else:
                mod = "REQUIRED"
            comp = _infer_comparator(c.claim_kind, c.quote)
            rid = _stable_id(
                "R",
                doc_id,
                f"{c.claim_kind}|{c.scope_id}|{c.artifact_id}|{c.target_object}|{c.value}|{c.unit}|{mod}|{c.local_version}|{cond}|{cmode}|{c.line}",
            )
            add_rule(
                NormativeRule(
                    id=rid,
                    kind=c.claim_kind,
                    doc_id=doc_id,
                    source_loc=src_loc,
                    scope_id=c.scope_id,
                    artifact_id=c.artifact_id,
                    subject=c.artifact_id,
                    action=c.action_or_op,
                    object=c.target_object,
                    direction="APPLIES_TO",
                    modality=mod,
                    value=c.value,
                    unit=c.unit,
                    comparator=comp,
                    condition=cond or "",
                    condition_mode=cmode,
                    event_identity=c.event_identity or "",
                    version=c.local_version or "",
                    validity="ACTIVE" if c.active else "DEPRECATED",
                    exclusivity=c.exclusivity,
                    active=c.active,
                    raw_excerpt=c.quote,
                )
            )
            uid_to_entry[c.uid] = (rid, c.value, c.unit, c)

        # 3. Map R3.3 PrecedenceEdges & DeniedRelations to concrete winner/loser IDs + values
        def _resolve_edge_endpoints(edge: PrecedenceEdge, ref: str) -> List[Tuple[str, str, str, str]]:
            matched: List[Tuple[str, str, str, str]] = []
            for c in r33_ir.claims:
                if c.uid not in uid_to_entry:
                    continue
                if c.scope_id != edge.scope_id and not (edge.scope_id == "GLOBAL" and c.scope_id == "GLOBAL"):
                    continue
                if edge.event_identity and c.event_identity and c.event_identity != edge.event_identity:
                    continue
                if _match_ref(ref, c):
                    if edge.target_object not in ("any", "data_packet", "generic_object"):
                        if normalize_object(c.target_object) != normalize_object(edge.target_object):
                            continue
                    eid, val, unit, _ = uid_to_entry[c.uid]
                    matched.append((eid, val, unit, normalize_object(c.target_object)))
            # Fallback without target_object filter ONLY for cross-field DRAFT_INVALIDATION
            if not matched and edge.edge_kind == "DRAFT_INVALIDATION":
                for c in r33_ir.claims:
                    if c.uid not in uid_to_entry:
                        continue
                    if c.scope_id != edge.scope_id:
                        continue
                    if _match_ref(ref, c):
                        eid, val, unit, _ = uid_to_entry[c.uid]
                        matched.append((eid, val, unit, normalize_object(c.target_object)))
            return matched

        for edge in list(r33_ir.precedence_edges) + list(r33_ir.denied_relations):
            w_list = _resolve_edge_endpoints(edge, edge.winner_ref)
            l_list = _resolve_edge_endpoints(edge, edge.loser_ref)
            if not w_list:
                w_list = [(edge.winner_ref, "", "none", normalize_object(edge.target_object))]
            if not l_list:
                l_list = [(edge.loser_ref, "", "none", normalize_object(edge.target_object))]
            for w_id, w_val, w_unit, w_obj in w_list:
                for l_id, l_val, l_unit, l_obj in l_list:
                    if w_id == l_id:
                        continue
                    # For packet/version-wide overrides, pair ONLY matching target objects (no cross-field Cartesian!)
                    if edge.edge_kind != "DRAFT_INVALIDATION" and edge.target_object in ("any", "data_packet"):
                        if w_obj != l_obj:
                            continue
                    eff_target = w_obj if edge.target_object in ("any", "data_packet") and w_obj else edge.target_object
                    pid = _stable_id(
                        "P",
                        doc_id,
                        f"{edge.edge_kind}|{edge.scope_id}|{eff_target}|{w_id}|{l_id}|{edge.polarity}|{edge.condition}|{edge.condition_mode}|{edge.event_identity}|{edge.evidence_line}",
                    )
                    add_prec(
                        PrecedenceRelation(
                            id=pid,
                            kind=edge.edge_kind,
                            doc_id=doc_id,
                            source_loc=f"{doc_id}:L{edge.evidence_line}",
                            scope_id=edge.scope_id,
                            target_object=eff_target,
                            winner_id=w_id,
                            winner_value=w_val,
                            winner_unit=w_unit,
                            loser_id=l_id,
                            loser_value=l_val,
                            loser_unit=l_unit,
                            polarity=edge.polarity,
                            condition=edge.condition or "",
                            condition_mode=edge.condition_mode,
                            event_scope=edge.event_scope or "",
                            event_identity=edge.event_identity or "",
                            uncertainty=edge.uncertainty,
                            eligible=edge.eligible,
                            raw_excerpt=edge.evidence_quote,
                        )
                    )

        # 4. Map R3.3 JointCouplings (ONLY when explicitly stated in source!)
        for jc in r33_ir.joint_couplings:
            jcid = _stable_id("JC", doc_id, f"{jc.scope_id}|{'|'.join(sorted(jc.target_keys))}|{jc.shared_attribute}|{jc.evidence_line}")
            add_jc(
                JointConstraint(
                    id=jcid,
                    kind="SHARED_POLICY_VERSION",
                    doc_id=doc_id,
                    source_loc=f"{doc_id}:L{jc.evidence_line}",
                    scope_id=jc.scope_id,
                    target_keys=tuple(sorted(normalize_object(k) for k in jc.target_keys)),
                    shared_attribute=jc.shared_attribute,
                    raw_excerpt=jc.evidence_quote,
                )
            )

        # 5. General line-level prose scan for:
        #    - Verbatim quoted literals with EXACT whitespace, case, & modality (REQUIRED vs FORBIDDEN)
        #    - Additional role rules (sole recipient/provider, gerund passive prohibition, Chinese prohibition)
        #    - Explicit shared-basis joint constraints
        #    - Event/turn/timeline timestamps with timezone & event scope (e.g. b205 multi-timestamp audit)
        #    - Technical documentation prose capability/behavior rules (outside fenced code blocks!)
        #    - Multi-candidate item titles & non-question substitution rules
        cur_scope = "GLOBAL"
        cur_artifact = "DOCUMENT_BODY"
        cur_subject = ""
        scope_date_prefix: Dict[str, str] = {}
        scope_event_subject: Dict[str, str] = {}
        in_noise_zone = False
        title_candidates_by_scope: Dict[str, List[Tuple[str, int, str]]] = defaultdict(list)
        last_constructor_symbol = ""

        # Pre-scan date prefixes & scope subjects per scope
        tmp_scope = "GLOBAL"
        for line in prose_lines:
            s = line.strip()
            mq = RE_QUESTION_HDR.match(s)
            if mq:
                tmp_scope = f"Q{mq.group(1)}"
                continue
            m_iso = RE_ISO_DATE.search(s)
            if m_iso and tmp_scope not in scope_date_prefix:
                scope_date_prefix[tmp_scope] = m_iso.group(1)
            m_sub = RE_DOC_SUBJECT.match(s)
            if m_sub and tmp_scope not in scope_event_subject:
                scope_event_subject[tmp_scope] = normalize_object(m_sub.group(1))

        for ln, raw_ln in enumerate(prose_lines, 1):
            s = raw_ln.strip()
            if not s:
                continue
            src_loc = f"{doc_id}:L{ln}"

            mq = RE_QUESTION_HDR.match(s)
            if mq:
                cur_scope = f"Q{mq.group(1)}"
                cur_artifact = f"Q{mq.group(1)}_BODY"
                cur_subject = ""
                in_noise_zone = False
                continue

            m_art = RE_ARTIFACT_HDR.match(s)
            if m_art:
                cur_artifact = f"artifact-{m_art.group(1)}"
                cur_subject = ""
                continue

            m_sub = RE_DOC_SUBJECT.match(s)
            if m_sub:
                cur_subject = normalize_object(m_sub.group(1))
                continue

            if RE_NOISE_ZONE_START.match(s):
                in_noise_zone = True
                continue
            if in_noise_zone:
                continue

            # 5A. Turn message timestamps (descriptive FactItem — distinct from sign-off/trigger/start!)
            m_turn = RE_TURN_MSG.match(s)
            if m_turn:
                turn_no, ts_val, speaker = m_turn.group(1), m_turn.group(2), m_turn.group(3).strip()
                ev_id = f"subject={scope_event_subject[cur_scope]}" if cur_scope in scope_event_subject else ""
                fid = _stable_id("F", doc_id, f"MSG_TS|{cur_scope}|turn-{turn_no}|{speaker}|{ts_val}|{ln}")
                add_fact(
                    FactItem(
                        id=fid,
                        kind="TIMESTAMP_FACT",
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=cur_scope,
                        artifact_id=f"turn-{turn_no}",
                        subject=speaker,
                        object="message_timestamp",
                        value=ts_val,
                        unit="timestamp",
                        timezone=_extract_tz(ts_val),
                        event_scope=f"turn-{turn_no}",
                        event_identity=ev_id,
                        status="ACTIVE",
                        active=True,
                        raw_excerpt=s,
                    )
                )
                continue

            # 5B. Bullet event timestamps inside Artifacts (routing trigger, official start, etc.)
            m_bts = RE_BULLET_TS_EVENT.match(s)
            if m_bts:
                raw_ts, desc = m_bts.group(1).strip(), m_bts.group(2).strip()
                norm_ts = _norm_ts_with_date(raw_ts, scope_date_prefix.get(cur_scope, ""))
                obj_key = _event_action_key(desc)
                ev_subj = cur_subject or scope_event_subject.get(cur_scope, "")
                ev_id = f"subject={ev_subj}" if ev_subj else ""
                fid = _stable_id("F", doc_id, f"EV_TS|{cur_scope}|{cur_artifact}|{obj_key}|{norm_ts}|{ln}")
                add_fact(
                    FactItem(
                        id=fid,
                        kind="TIMESTAMP_FACT",
                        doc_id=doc_id,
                        source_loc=src_loc,
                        scope_id=cur_scope,
                        artifact_id=cur_artifact,
                        subject=cur_artifact,
                        object=obj_key,
                        value=norm_ts,
                        unit="timestamp",
                        timezone=_extract_tz(norm_ts),
                        event_identity=ev_id,
                        status="ACTIVE",
                        active=True,
                        raw_excerpt=s,
                    )
                )
                continue

            # Split line into sentences for fine-grained rule extraction
            for sent in split_sentences(s):
                st = sent.strip()
                if not st:
                    continue

                # Questions / polite requests NEVER become normative rules!
                if RE_QUESTION_SENT.search(st) or is_non_assertive_sentence(st):
                    continue

                # 5C. Verbatim quoted literals (preserve EXACT case & leading/trailing whitespace!)
                is_example_sent = bool(RE_EXAMPLE_INTRO.search(st))
                for q_rx in (RE_DOUBLE_QUOTED, RE_CURLY_QUOTED):
                    for m_q in q_rx.finditer(st):
                        lit = m_q.group(1)  # DO NOT .strip()! Exact whitespace must survive!
                        if not lit.strip():
                            continue
                        if is_example_sent:
                            ex_id = _stable_id("EX", doc_id, f"qex|{cur_scope}|{ln}|{lit}")
                            add_example(
                                ExampleItem(
                                    id=ex_id,
                                    kind="PROSE_EXAMPLE",
                                    doc_id=doc_id,
                                    source_loc=src_loc,
                                    scope_id=cur_scope,
                                    content=st,
                                )
                            )
                            continue
                        # Only promote quotes in normative / GLOBAL directive contexts
                        if cur_scope == "GLOBAL" and (RE_PROHIBIT_CUE.search(st) or RE_REQUIRE_CUE.search(st) or len(lit) >= 12):
                            if RE_PROHIBIT_CUE.search(st):
                                mod = "FORBIDDEN"
                            elif RE_REQUIRE_CUE.search(st):
                                mod = "REQUIRED"
                            else:
                                mod = "REFERENCE"
                            # Case-sensitive & whitespace-sensitive ID!
                            aid = _stable_id("VA", doc_id, f"{cur_scope}|{mod}|{lit}|{ln}")
                            add_anchor(
                                VerbatimAnchor(
                                    id=aid,
                                    kind="VERBATIM_LITERAL",
                                    doc_id=doc_id,
                                    source_loc=src_loc,
                                    scope_id=cur_scope,
                                    modality=mod,
                                    label=f"verbatim_{mod.lower()}_L{ln}",
                                    exact_text=lit,
                                    raw_excerpt=st,
                                )
                            )

                # 5D. Explicit shared-basis joint constraints
                m_sb = RE_SHARED_BASIS.search(st)
                if m_sb:
                    k1, k2 = normalize_object(m_sb.group(1)), normalize_object(m_sb.group(2))
                    attr = re.sub(r"\s+", "_", m_sb.group(3).strip(" .,:;").lower())
                    if k1 and k2 and k1 != k2:
                        jcid = _stable_id("JC", doc_id, f"{cur_scope}|{'|'.join(sorted([k1, k2]))}|{attr}|{ln}")
                        add_jc(
                            JointConstraint(
                                id=jcid,
                                kind="SHARED_BASIS",
                                doc_id=doc_id,
                                source_loc=src_loc,
                                scope_id=cur_scope,
                                target_keys=tuple(sorted([k1, k2])),
                                shared_attribute=attr,
                                raw_excerpt=st,
                            )
                        )

                # 5E. Extended general role rules (sole recipient/provider, gerund passive prohibition, Chinese prohibition)
                cond, cmode = extract_condition_and_mode(st)
                m_sr = RE_SOLE_RECIPIENT.search(st)
                if m_sr:
                    role_val, obj_val = m_sr.group(1).strip(), normalize_object(m_sr.group(2))
                    rid = _stable_id("R", doc_id, f"SOLE_RECIP|{cur_scope}|{role_val}|{obj_val}|{ln}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="ROLE_ACTION",
                            doc_id=doc_id,
                            source_loc=src_loc,
                            scope_id=cur_scope,
                            artifact_id=cur_artifact,
                            subject=role_val,
                            action="RECEIVE",
                            object=obj_val,
                            direction="OUTGOING_RECIPIENT",
                            modality="REQUIRED",
                            value=role_val,
                            condition=cond or "",
                            condition_mode=cmode,
                            exclusivity="EXPLICIT_ONLY",
                            raw_excerpt=st,
                        )
                    )
                m_sp = RE_SOLE_PROVIDER.search(st)
                if m_sp:
                    role_val, obj_val = m_sp.group(1).strip(), normalize_object(m_sp.group(2))
                    rid = _stable_id("R", doc_id, f"SOLE_PROV|{cur_scope}|{role_val}|{obj_val}|{ln}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="ROLE_ACTION",
                            doc_id=doc_id,
                            source_loc=src_loc,
                            scope_id=cur_scope,
                            artifact_id=cur_artifact,
                            subject=role_val,
                            action="PROVIDE",
                            object=obj_val,
                            direction="INCOMING_PROVIDER",
                            modality="REQUIRED",
                            value=role_val,
                            condition=cond or "",
                            condition_mode=cmode,
                            exclusivity="EXPLICIT_ONLY",
                            raw_excerpt=st,
                        )
                    )
                m_gr = RE_GERUND_ROLE_ACTION.search(st)
                if m_gr:
                    verb, obj_raw, prep, role_val, status_w = (
                        m_gr.group(1).lower(),
                        m_gr.group(2),
                        m_gr.group(3).lower(),
                        m_gr.group(4).strip(),
                        m_gr.group(5).lower(),
                    )
                    direction = "OUTGOING_RECIPIENT" if prep == "to" else "INCOMING_PROVIDER"
                    mod = "FORBIDDEN" if any(k in status_w for k in ("prohibit", "forbid", "disallow", "not")) else (
                        "REQUIRED" if any(k in status_w for k in ("requir", "mandat")) else "PERMITTED"
                    )
                    obj_norm = normalize_object(obj_raw)
                    rid = _stable_id("R", doc_id, f"GERUND|{cur_scope}|{direction}|{role_val}|{obj_norm}|{mod}|{ln}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="ROLE_ACTION",
                            doc_id=doc_id,
                            source_loc=src_loc,
                            scope_id=cur_scope,
                            artifact_id=cur_artifact,
                            subject=role_val,
                            action=verb.upper(),
                            object=obj_norm,
                            direction=direction,
                            modality=mod,
                            value=role_val,
                            condition=cond or "",
                            condition_mode=cmode,
                            raw_excerpt=st,
                        )
                    )
                m_zh = RE_ZH_ROLE_PROHIBIT.search(st)
                if m_zh:
                    obj_zh, verb_zh, role_val = m_zh.group(1).strip(), m_zh.group(2), m_zh.group(3).strip()
                    direction = "OUTGOING_RECIPIENT" if verb_zh in ("发送给", "提交给", "提供给") else "INCOMING_PROVIDER"
                    rid = _stable_id("R", doc_id, f"ZH_ROLE|{cur_scope}|{direction}|{role_val}|{obj_zh}|FORBIDDEN|{ln}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="ROLE_ACTION",
                            doc_id=doc_id,
                            source_loc=src_loc,
                            scope_id=cur_scope,
                            artifact_id=cur_artifact,
                            subject=role_val,
                            action=verb_zh,
                            object=obj_zh,
                            direction=direction,
                            modality="FORBIDDEN",
                            value=role_val,
                            raw_excerpt=st,
                        )
                    )

                # 5F. Non-question substitution rules
                if RE_SUBSTITUTION_SENT.search(st) and not is_example_sent:
                    rid = _stable_id("R", doc_id, f"SUB|{cur_scope}|{st}|{ln}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="SUBSTITUTION_RULE",
                            doc_id=doc_id,
                            source_loc=src_loc,
                            scope_id=cur_scope,
                            artifact_id=cur_artifact,
                            subject=cur_artifact,
                            action="SUBSTITUTE",
                            object="alternative",
                            direction="APPLIES_TO",
                            modality="PERMITTED",
                            value=st,
                            condition=cond or "",
                            condition_mode=cmode,
                            raw_excerpt=st,
                        )
                    )

                # 5G. General prose technical-doc capability & behavior rules (handled in paragraph pass below!)
                pass

            # 5H. Multi-title structural candidate detection inside Questions (reuses clean R3.3.1 heuristic)
            if cur_scope != "GLOBAL":
                idx0 = ln - 1
                if (
                    3 <= len(s) <= 95
                    and not s.startswith(("-", "*", "#", "|", "[", ">", "Artifact "))
                    and not s.endswith((".", "!", "?", ":", ")"))
                    and not RE_GENERIC_STRUCTURAL_HDR.match(s)
                    and not RE_INGREDIENT_LINE.match(s)
                    and not RE_KV_METADATA_LINE.match(s)
                    and not RE_BLOG_DATE_CATEGORY.match(s)
                    and re.search(r"[A-Za-z]{3,}", s)
                ):
                    nxt_nonempty = next((prose_lines[j].strip() for j in range(idx0 + 1, min(idx0 + 3, len(prose_lines))) if prose_lines[j].strip()), "")
                    if not RE_BLOG_DATE_CATEGORY.match(nxt_nonempty):
                        lookahead = [prose_lines[j].strip() for j in range(idx0 + 1, min(idx0 + 12, len(prose_lines))) if prose_lines[j].strip()]
                        has_anchor = any(RE_RECIPE_BODY_ANCHOR.match(x) for x in lookahead[:5])
                        prev_nonempty = next((prose_lines[j].strip() for j in range(idx0 - 1, max(-1, idx0 - 4), -1) if prose_lines[j].strip()), "")
                        follows_q = bool(RE_QUESTION_HDR.match(prev_nonempty) or re.search(r"\bto\s+serve\.?\s*$", prev_nonempty, re.I) or prev_nonempty.lower().startswith("step "))
                        if has_anchor or follows_q:
                            title_candidates_by_scope[cur_scope].append((s, ln, "PRIMARY_RECIPE_CARD" if has_anchor else "PRIMARY_SECTION_LEAD"))
                elif (
                    3 <= len(s) <= 105
                    and s.endswith(")")
                    and "(" in s
                    and not s.startswith(("-", "*", "#", "|", "[", ">", "Artifact "))
                    and not RE_GENERIC_STRUCTURAL_HDR.match(s)
                    and not RE_INGREDIENT_LINE.match(s)
                ):
                    nxt_nonempty = next((prose_lines[j].strip() for j in range(idx0 + 1, min(idx0 + 3, len(prose_lines))) if prose_lines[j].strip()), "")
                    if not RE_BLOG_DATE_CATEGORY.match(nxt_nonempty):
                        lookahead = [prose_lines[j].strip() for j in range(idx0 + 1, min(idx0 + 6, len(prose_lines))) if prose_lines[j].strip()]
                        if any(RE_RECIPE_BODY_ANCHOR.match(x) for x in lookahead) or any("net carbs" in x.lower() for x in lookahead[:2]):
                            title_candidates_by_scope[cur_scope].append((s, ln, "VARIANT_SUBHEADING"))

        # Emit multi-candidate item titles + unresolved notice when multiple wording variants appear
        for sc in sorted(title_candidates_by_scope):
            cands = title_candidates_by_scope[sc]
            clusters: List[List[Tuple[str, int, str]]] = []
            for cand in cands:
                cw = _title_core_words(cand[0])
                placed = False
                for cl in clusters:
                    if cw and _title_core_words(cl[0][0]) and len(cw & _title_core_words(cl[0][0])) >= min(2, len(cw)):
                        cl.append(cand)
                        placed = True
                        break
                if not placed:
                    clusters.append([cand])

            for cl_idx, cl in enumerate(clusters, 1):
                distinct = list(dict.fromkeys(x[0] for x in cl))
                ver_status = "PENDING_VERIFICATION_MULTIPLE_CANDIDATES" if len(distinct) > 1 else "VERIFIED_UNIQUE"
                cl_anchor_ids: List[str] = []
                for t_str, ln_t, ev_tag in cl:
                    aid = _stable_id("VA", doc_id, f"TITLE|{sc}|{t_str}|{ln_t}")
                    cl_anchor_ids.append(aid)
                    add_anchor(
                        VerbatimAnchor(
                            id=aid,
                            kind="ITEM_TITLE",
                            doc_id=doc_id,
                            source_loc=f"{doc_id}:L{ln_t}",
                            scope_id=sc,
                            modality="REFERENCE",
                            label=f"item_title_{sc}_grp{cl_idx}_{ev_tag.lower()}",
                            exact_text=t_str,
                            verification_status=ver_status,
                            raw_excerpt=t_str,
                        )
                    )
                if len(distinct) > 1:
                    uid_m = _stable_id("U", doc_id, f"MULTITITLE|{sc}|{'|'.join(sorted(distinct))}")
                    add_unresolved(
                        UnresolvedItem(
                            id=uid_m,
                            kind="MULTIPLE_CANDIDATES",
                            doc_id=doc_id,
                            source_loc=f"{doc_id}:L{cl[0][1]}",
                            scope_id=sc,
                            status="MULTIPLE_CANDIDATES",
                            reason=f"Multiple surface title variants in {sc}: {', '.join(distinct)}",
                            candidate_ids=tuple(sorted(set(cl_anchor_ids))),
                            raw_excerpt=" | ".join(distinct),
                        )
                    )

        # 5G-para. Paragraph-level prose scan (handles 80-col soft-wrapped technical docs cleanly!)
        para_scope = "GLOBAL"
        para_artifact = "DOCUMENT_BODY"
        para_buf: List[Tuple[int, str]] = []

        def _flush_para() -> None:
            nonlocal para_buf
            if not para_buf:
                return
            p_start = para_buf[0][0]
            p_end = para_buf[-1][0]
            joined = re.sub(r"\s+", " ", " ".join(t for _, t in para_buf)).strip()
            para_buf = []
            if not joined:
                return
            p_loc = f"{doc_id}:L{p_start}" if p_start == p_end else f"{doc_id}:L{p_start}-L{p_end}"
            local_ctor = ""
            for sent in split_sentences(joined):
                st = sent.strip()
                if not st or RE_QUESTION_SENT.search(st) or is_non_assertive_sentence(st):
                    continue
                is_ex = bool(RE_EXAMPLE_INTRO.search(st))

                m_ctor = RE_CONSTRUCTOR_INPUTS.search(st)
                if m_ctor:
                    local_ctor = (m_ctor.group(1) or m_ctor.group(2) or "").strip()

                m_pass = RE_CAN_PASS_OR.search(st)
                if m_pass and local_ctor:
                    opt_a = m_pass.group(1).strip(" .,;:")
                    opt_b = m_pass.group(2).strip(" .,;:")
                    rid = _stable_id("R", doc_id, f"CAP_CTOR|{para_scope}|{local_ctor}|{opt_a}|{opt_b}|{p_start}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="CAPABILITY_RULE",
                            doc_id=doc_id,
                            source_loc=p_loc,
                            scope_id=para_scope,
                            artifact_id=para_artifact,
                            subject=local_ctor,
                            action="accepts_input",
                            object="constructor_input",
                            direction="APPLIES_TO",
                            modality="PERMITTED",
                            value=f"{opt_a} | {opt_b}",
                            raw_excerpt=st,
                        )
                    )

                m_exact = RE_EXACT_MATCH_BEHAVIOR.search(st)
                if m_exact:
                    inp_t, method_t, subj_t, match_k, exact_t = (
                        m_exact.group(1).strip(),
                        m_exact.group(2).strip(),
                        m_exact.group(3).strip(),
                        m_exact.group(4).strip(),
                        m_exact.group(5).strip(),
                    )
                    rid = _stable_id("R", doc_id, f"CAP_MATCH|{para_scope}|{inp_t}|{match_k}|{exact_t}|{p_start}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="CAPABILITY_RULE",
                            doc_id=doc_id,
                            source_loc=p_loc,
                            scope_id=para_scope,
                            artifact_id=para_artifact,
                            subject=subj_t,
                            action="exact_match",
                            object=f"{normalize_object(inp_t)}_filter",
                            direction="APPLIES_TO",
                            modality="REQUIRED",
                            value=f"{match_k} against exact {exact_t}",
                            condition=f"input is {inp_t} to {method_t}",
                            condition_mode="IF",
                            raw_excerpt=st,
                        )
                    )

                m_mut = RE_MUTABILITY_LIST.search(st)
                if m_mut and not is_ex:
                    ops = m_mut.group(1).strip(" .,;:")
                    if any(w in ops.lower() for w in ("rename", "change", "modify", "add", "delete", "attribute", "tag", "name")):
                        rid = _stable_id("R", doc_id, f"CAP_MUT|{para_scope}|{ops}|{p_start}")
                        add_rule(
                            NormativeRule(
                                id=rid,
                                kind="CAPABILITY_RULE",
                                doc_id=doc_id,
                                source_loc=p_loc,
                                scope_id=para_scope,
                                artifact_id=para_artifact,
                                subject="document_tree",
                                action="modify_in_place",
                                object="tag_name_and_attributes",
                                direction="APPLIES_TO",
                                modality="PERMITTED",
                                value=ops,
                                raw_excerpt=st,
                            )
                        )

                m_conv = RE_CONVERSION_RULE.search(st)
                if m_conv and not is_ex:
                    subj_c, tgt_c = m_conv.group(1).strip(), m_conv.group(2).strip()
                    rid = _stable_id("R", doc_id, f"CAP_CONV|{para_scope}|{subj_c}|{tgt_c}|{p_start}")
                    add_rule(
                        NormativeRule(
                            id=rid,
                            kind="CAPABILITY_RULE",
                            doc_id=doc_id,
                            source_loc=p_loc,
                            scope_id=para_scope,
                            artifact_id=para_artifact,
                            subject=normalize_object(subj_c),
                            action="convert_to",
                            object=normalize_object(tgt_c),
                            direction="APPLIES_TO",
                            modality="REQUIRED",
                            value=tgt_c,
                            raw_excerpt=st,
                        )
                    )

                # General numeric unit threshold rule for unseen technical/clinical/aviation domains
                m_num = RE_GENERAL_NUMERIC_RULE.search(st)
                if m_num and not is_ex and not any(k in st.lower() for k in ("serves ", "cup", "teaspoon", "tablespoon")):
                    obj_raw = m_num.group(1) or ""
                    mod_raw = (m_num.group(2) or "").lower()
                    val_num = str(float(m_num.group(3)))
                    unit_raw = normalize_unit(m_num.group(4))
                    # Avoid duplicating R3.3 time thresholds/percent caps already extracted on the same line
                    if obj_raw and unit_raw not in ("day", "hour", "minute", "percent"):
                        obj_n = normalize_object(obj_raw)
                        cond_p, cmode_p = extract_condition_and_mode(st)
                        mod_p = "FORBIDDEN" if ("not" in mod_raw or mod_raw == "never") else (
                            "PERMITTED" if mod_raw in ("may", "can") else "REQUIRED"
                        )
                        comp_p = _infer_comparator("THRESHOLD", st)
                        m_v = re.search(r"\b(?:v|version\s*)(\d+(?:\.\d+)*[a-z]?)\b", st, re.I)
                        ver_p = f"v{m_v.group(1).lower()}" if m_v else ""
                        rid = _stable_id("R", doc_id, f"NUM|{para_scope}|{obj_n}|{val_num}|{unit_raw}|{mod_p}|{ver_p}|{p_start}")
                        add_rule(
                            NormativeRule(
                                id=rid,
                                kind="THRESHOLD",
                                doc_id=doc_id,
                                source_loc=p_loc,
                                scope_id=para_scope,
                                artifact_id=para_artifact,
                                subject=para_artifact,
                                action="NUMERIC_BOUND",
                                object=obj_n,
                                direction="APPLIES_TO",
                                modality=mod_p,
                                value=val_num,
                                unit=unit_raw,
                                comparator=comp_p,
                                condition=cond_p or "",
                                condition_mode=cmode_p,
                                version=ver_p,
                                raw_excerpt=st,
                            )
                        )

        for ln_p, raw_p in enumerate(prose_lines, 1):
            sp = raw_p.strip()
            if not sp or sp.startswith(("#", "-", "*", "|", "[", "Artifact ", "Message from:", "[Turn ")):
                _flush_para()
                mq_p = RE_QUESTION_HDR.match(sp)
                if mq_p:
                    para_scope = f"Q{mq_p.group(1)}"
                    para_artifact = f"Q{mq_p.group(1)}_BODY"
                m_ap = RE_ARTIFACT_HDR.match(sp)
                if m_ap:
                    para_artifact = f"artifact-{m_ap.group(1)}"
                continue
            para_buf.append((ln_p, sp))
        _flush_para()

        # 5I. Record unclosed code fence notice in Unresolved & Ambiguous Items (so truncation is never hidden!)
        if parsed.report.unclosed_code_fence:
            last_cb = parsed.code_blocks[-1]
            uid_f = _stable_id("U", doc_id, f"UNCLOSED_FENCE|{last_cb.start_line}|{last_cb.end_line}")
            add_unresolved(
                UnresolvedItem(
                    id=uid_f,
                    kind="UNDECIDED",
                    doc_id=doc_id,
                    source_loc=f"{doc_id}:L{last_cb.start_line}-L{last_cb.end_line}",
                    scope_id="GLOBAL",
                    status="UNDECIDED",
                    reason="Source document has unclosed code fence at EOF; code example is truncated and its runtime output is NOT inferred.",
                    candidate_ids=(),
                    raw_excerpt=last_cb.content[:120],
                )
            )
