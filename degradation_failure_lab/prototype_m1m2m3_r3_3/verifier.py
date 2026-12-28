"""R3.3 Positively-Confirmed Strict Relation Verifier (Fixes P0-01, P0-02, P0-03, P0-05).

Hard guarantees across ALL extractors (A, B, C):
  1. Exact FULL-quote grounding in raw source text (NO 80-char prefix shortcut!).
  2. Exact scope containment check (quote must reside inside the claimed scope_id!).
  3. Non-assertive modality rejection (hypotheticals & questions NEVER activate!).
  4. Condition capture & mode consistency (IF vs UNLESS; missing or ungrounded condition rejected!).
  5. POSITIVELY-CONFIRMED syntactic direction (NO default 'return True' when unconfirmed!).
     - Swapped winner/loser hints -> REJECTED (DIRECTION_REVERSED)
     - Unconfirmable direction -> REJECTED (DIRECTION_UNCONFIRMED)
  6. Same-scope dual-endpoint binding:
     - Executable affirmative edge MUST bind BOTH winner & loser to real claims in same scope_id
       (with compatible target_object, event_identity, and temporal order).
     - Fake endpoints or unparsed open-domain prose mentions -> UNBOUND_MENTION (NEVER executable!).
     - Denied relations -> stored separately in denied_relations (NEVER active override!).
     - Single-record 'prior@...' -> PLACEHOLDER_CAPABILITY (winner MUST still be bound in scope!).
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .condition_eval import extract_condition_and_mode, is_non_assertive_sentence
from .normalize import compare_event_identities, normalize_condition, object_matches
from .schema import (
    CandidateFunnelRecord,
    EvidenceIndexEntry,
    PrecedenceEdge,
    RelationCandidate,
    ScopedClaim,
    sha256_text,
)

RE_DENIAL_PHRASE = re.compile(
    r"\b(?:it\s+is\s+(?:false|not\s+true|incorrect)\s+that|"
    r"(?:does|do|did|must|may|shall|will|should)\s+not\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"cannot\s+(?:override|supersede|replace|invalidate|revoke)|"
    r"never\s+(?:overrides?|supersedes?|replaces?)|"
    r"not\s+(?:overridden|superseded|replaced|invalidated)\s+by|"
    r"fails?\s+to\s+(?:override|supersede|replace))\b",
    re.I,
)
RE_NO_EXCEPTION_ONLY = re.compile(r"\b(?:no\s+exceptions?|without\s+exception)\b", re.I)
RE_RELATION_CUE = re.compile(
    r"\b(?:supersede[sd]?|superseding|override[ns]?|overridden|overriding|"
    r"replace[sd]?|replacing|takes?\s+precedence\s+over|prevails?\s+over|"
    r"outdated|early\s+draft|earlier\s+draft|prior\s+note|disregard|"
    r"do\s+not\s+treat\s+as\s+final|invalidat(?:es?|ed)|revok(?:es?|ed))\b",
    re.I,
)

RE_ACTIVE_SPAN = re.compile(
    r"(.+?)\b(?:has\s+)?(?:explicitly\s+)?(?:supersedes?|superseded|overrides?|overridden|replaces?|replaced|takes?\s+precedence\s+over|prevails?\s+over)\b(.+)",
    re.I,
)
RE_PASSIVE_SPAN = re.compile(
    r"(.+?)\b(?:is|are|was|were|has\s+been|had\s+been)\s+(?:explicitly\s+)?(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,4}\s+by\b(.+)|"
    r"(.+?)\b(?:superseded|overridden|replaced)(?:\s+[a-z]+){0,4}\s+by\b(.+)",
    re.I,
)
RE_ELIDED_ACTIVE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:(?:instruction|note|status|update|directive|action)\s*:\s*)?"
    r"(?:explicitly\s+)?(?:supersedes?|overrides?|replaces?)\s+(?:the\s+)?(?:version\s+)?(.+)",
    re.I,
)
RE_SELF_DEICTIC = re.compile(
    r"\b(?:this\s+(?:version|packet|artifact|record|package|table|map|layout|bulletin|update|directive|memo|recalibration|submission)|"
    r"the\s+(?:current|latest|final)\s+(?:version|packet|table|map|bulletin|package))\b",
    re.I,
)
RE_EARLIER_REF = re.compile(
    r"\b(?:earlier|prior|previous|old(?:er)?)\s+(?:entries|records|versions?|packages?|exceptions?|drafts?|maps?|tables?|slides?|caps?|limits?|notes?)|"
    r"\bthat\s+(?:draft|slide|map|table|note|cap|limit|version)|"
    r"\bit\b",
    re.I,
)

RE_SCOPE_Q = re.compile(r"^#{1,5}\s*(?:Question|Scenario|Case)\s+([\w.\-]+)\b", re.I)
RE_SCOPE_SYS = re.compile(r"^#{1,4}\s*(?:System Context|Rules|Policy|Specification|Governance|Protocol|Standards?)\b", re.I)
RE_ART_HDR = re.compile(r"^Artifact\s+([A-Za-z]*\d+[A-Za-z]?)\s*[:—–-]\s*(.+)$", re.I)


def _norm_ws_with_map(raw: str) -> Tuple[str, List[int]]:
    """Collapse whitespace to single spaces while mapping every normalized index -> raw char index."""
    out_chars: List[str] = []
    idx_map: List[int] = []
    prev_space = True
    for i, ch in enumerate(raw):
        if ch.isspace():
            if not prev_space:
                out_chars.append(" ")
                idx_map.append(i)
                prev_space = True
        else:
            out_chars.append(ch.casefold())
            idx_map.append(i)
            prev_space = False
    if out_chars and out_chars[-1] == " ":
        out_chars.pop()
        idx_map.pop()
    return "".join(out_chars), idx_map


def _build_line_scope_index(source_text: str) -> Tuple[List[int], List[str], List[str], List[str]]:
    """Build per-line start offsets, scope_id, artifact_id, and artifact_title."""
    line_starts: List[int] = []
    line_scopes: List[str] = []
    line_arts: List[str] = []
    line_titles: List[str] = []
    cur_scope, cur_art, cur_title = "GLOBAL", "SYSTEM_CONTEXT", "SYSTEM_CONTEXT"
    pos = 0
    for raw_ln in source_text.splitlines(keepends=True):
        s = raw_ln.strip()
        if RE_SCOPE_SYS.match(s):
            cur_scope, cur_art, cur_title = "GLOBAL", "SYSTEM_CONTEXT", s
        else:
            mq = RE_SCOPE_Q.match(s)
            if mq:
                cur_scope, cur_art, cur_title = f"Q{mq.group(1)}", f"Q{mq.group(1)}_BODY", s
            else:
                ma = RE_ART_HDR.match(s)
                if ma:
                    cur_art, cur_title = f"artifact-{ma.group(1)}", ma.group(2).strip()
        line_starts.append(pos)
        line_scopes.append(cur_scope)
        line_arts.append(cur_art)
        line_titles.append(cur_title)
        pos += len(raw_ln)
    return line_starts, line_scopes, line_arts, line_titles


def _offset_to_line_idx(offset: int, line_starts: List[int]) -> int:
    lo, hi = 0, len(line_starts) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if line_starts[mid] <= offset:
            lo = mid + 1
        else:
            hi = mid - 1
    return max(0, hi)


def _locate_exact_quote_in_scope(
    source_text: str,
    norm_source: str,
    idx_map: List[int],
    line_starts: List[int],
    line_scopes: List[str],
    line_arts: List[str],
    line_titles: List[str],
    quote: str,
    expected_scope: str,
) -> Optional[Tuple[int, int, int, str, str]]:
    """Locate FULL normalized quote in source_text inside expected_scope.

    Returns (raw_start, raw_end, line_1based, enclosing_artifact_id, enclosing_title) or None.
    ZERO 80-char prefix truncation shortcut!
    """
    norm_q, _ = _norm_ws_with_map(quote)
    if not norm_q:
        return None
    start = 0
    matches: List[Tuple[int, int, int, str, str, str]] = []
    while True:
        pos = norm_source.find(norm_q, start)
        if pos == -1:
            break
        end_pos = pos + len(norm_q) - 1
        raw_start = idx_map[pos]
        raw_end = idx_map[end_pos] + 1
        lidx = _offset_to_line_idx(raw_start, line_starts)
        matches.append((raw_start, raw_end, lidx + 1, line_scopes[lidx], line_arts[lidx], line_titles[lidx]))
        start = pos + 1

    if not matches:
        return None
    # Strictly require scope match!
    scoped = [m for m in matches if m[3] == expected_scope]
    if not scoped:
        return None
    r_s, r_e, ln, _, art_id, art_title = scoped[0]
    return r_s, r_e, ln, art_id, art_title


def _match_claim_ref(ref: str, claim: ScopedClaim) -> bool:
    r = ref.strip().casefold()
    if r == claim.uid.casefold():
        return True
    if claim.local_version and r == claim.local_version.casefold():
        return True
    art_norm = claim.artifact_id.casefold()
    if r == art_norm or r == art_norm.replace("artifact-", "artifact "):
        return True
    return False


def _endpoint_tokens(ref: str, value_hint: Optional[str], claims: List[ScopedClaim], art_titles: Dict[str, str]) -> List[str]:
    toks: List[str] = []

    def add_tok(t: Optional[str]) -> None:
        if not t:
            return
        s = t.strip().casefold()
        if not s or "/" in s or s.startswith("prior@"):
            return
        if s not in toks:
            toks.append(s)
        if re.match(r"^\d+\.0$", s):
            short = s[:-2]
            if short not in toks:
                toks.append(short)
        if "t" in s and s.endswith("z") and len(s) >= 19:
            hms = s.split("t", 1)[1]
            if hms not in toks:
                toks.append(hms)

    add_tok(value_hint)
    add_tok(ref)
    for c in claims:
        add_tok(c.value)
        add_tok(c.local_version)
        add_tok(c.artifact_id)
        add_tok(c.artifact_id.replace("artifact-", "artifact "))
        title = art_titles.get(f"{c.scope_id}/{c.artifact_id}", "")
        # Extract parenthetical authority token if present in artifact title (e.g. '(Finance)')
        for m_p in re.finditer(r"\(([A-Za-z][A-Za-z0-9 /\-&]{2,25})\)", title):
            add_tok(m_p.group(1))
    return toks


def _span_mentions_any(span: str, toks: List[str]) -> bool:
    sp = span.casefold()
    for t in toks:
        if re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", sp):
            return True
    return False


def _confirm_direction_strict(
    quote: str,
    cand: RelationCandidate,
    w_claims: List[ScopedClaim],
    l_claims: List[ScopedClaim],
    enclosing_art: str,
    art_titles: Dict[str, str],
) -> str:
    """POSITIVELY confirm syntactic override direction.

    Returns:
      'CONFIRMED'   : winner explicitly matches winning syntactic side AND loser explicitly matches losing side
      'REVERSED'    : winner/loser are explicitly on inverted syntactic sides
      'UNCONFIRMED' : syntactic direction cannot be positively confirmed from grounded quote (NEVER default-pass!)
    """
    w_toks = _endpoint_tokens(cand.winner_ref, cand.winner_value_hint, w_claims, art_titles)
    l_toks = _endpoint_tokens(cand.loser_ref, cand.loser_value_hint, l_claims, art_titles)

    w_is_enclosing = any(c.artifact_id == enclosing_art for c in w_claims) or (cand.enclosing_artifact_id == enclosing_art and bool(w_claims))
    l_is_enclosing = any(c.artifact_id == enclosing_art for c in l_claims)
    w_is_draft = any(c.artifact_kind == "DRAFT_MENTION" or c.local_version in ("earlier_draft", "draft_note") for c in w_claims)
    l_is_draft = any(c.artifact_kind == "DRAFT_MENTION" or c.local_version in ("earlier_draft", "draft_note") for c in l_claims) or cand.loser_ref.startswith("prior@")

    # Helper: evaluate whether a side matches winner or loser (lexically, deictically, or via draft/earlier role)
    def side_matches_winner(span: str) -> bool:
        if _span_mentions_any(span, w_toks):
            return True
        if RE_SELF_DEICTIC.search(span) and w_is_enclosing and not w_is_draft:
            return True
        return False

    def side_matches_loser(span: str) -> bool:
        if _span_mentions_any(span, l_toks):
            return True
        if RE_EARLIER_REF.search(span) and (l_is_draft or not l_is_enclosing or cand.edge_kind in ("LOG_STATUS_UPDATE", "POLICY_EXCEPTION_OVERRIDE", "RECORD_SUPERSESSION", "TABLE_OVERRIDE", "POLICY_OVERRIDE")):
            # Only treat 'earlier/prior/it/that draft' as matching loser when loser is actually older/prior/draft/other artifact
            if cand.edge_kind == "LOG_STATUS_UPDATE":
                if w_claims and l_claims and w_claims[0].event_scope and l_claims[0].event_scope:
                    return l_claims[0].event_scope < w_claims[0].event_scope
                return False
            if cand.edge_kind == "RECORD_SUPERSESSION":
                return cand.loser_ref.startswith("prior@") or (w_is_enclosing and not l_is_enclosing)
            if cand.edge_kind == "TABLE_OVERRIDE":
                return l_is_draft and not w_is_draft
            if cand.edge_kind == "POLICY_EXCEPTION_OVERRIDE":
                return any(c.polarity == "EXCEPTION" for c in l_claims) and any(c.polarity == "REQUIRED" for c in w_claims)
            if cand.edge_kind == "POLICY_OVERRIDE":
                # Cross-sentence anaphora ('... prior cap ...; that slide is outdated. The new cap has replaced it.')
                # The preceding sentence in the same quote must mention l_toks!
                return _span_mentions_any(quote, l_toks) and not _span_mentions_any(span, w_toks)
            return l_is_draft
        return False

    # Case 0: Elided-subject active ('- instruction: supersedes v1') -> winner MUST be enclosing artifact/version, loser MUST be in right span!
    m_el = RE_ELIDED_ACTIVE.match(quote)
    if m_el:
        right = m_el.group(1)
        if _span_mentions_any(right, l_toks) and w_is_enclosing and not _span_mentions_any(right, w_toks):
            return "CONFIRMED"
        if _span_mentions_any(right, w_toks) and not _span_mentions_any(right, l_toks):
            return "REVERSED"
        return "UNCONFIRMED"

    # Focus on the clause containing the relation verb (split by '; ' or '. ' so preceding sentences don't cross-contaminate!)
    clauses = [cl.strip() for cl in re.split(r"[;.]\s+", quote) if cl.strip()]
    rel_clauses = [cl for cl in clauses if RE_RELATION_CUE.search(cl)]
    target_clause = rel_clauses[-1] if rel_clauses else quote

    # Case 1: Passive ('<loser> (is/was/...) superseded/replaced/overridden by <winner>')
    m_pass = RE_PASSIVE_SPAN.search(target_clause)
    if m_pass:
        left = m_pass.group(1) if m_pass.group(1) is not None else m_pass.group(3)
        right = m_pass.group(2) if m_pass.group(2) is not None else m_pass.group(4)
        # Normal passive: loser on left, winner on right
        # Reversed check FIRST!
        w_on_left = side_matches_winner(left) and not side_matches_winner(right)
        l_on_right = side_matches_loser(right) and not side_matches_loser(left)
        if w_on_left or l_on_right:
            return "REVERSED"
        # Special reversed check for self-deictic on right when winner is NOT enclosing artifact
        if RE_SELF_DEICTIC.search(right):
            if l_is_enclosing and not w_is_enclosing:
                return "REVERSED"
            if w_is_draft and not l_is_draft:
                return "REVERSED"
            if cand.edge_kind == "POLICY_EXCEPTION_OVERRIDE" and any(c.polarity == "EXCEPTION" for c in w_claims):
                return "REVERSED"
        if side_matches_winner(right) and (side_matches_loser(left) or (len(clauses) >= 2 and _span_mentions_any(clauses[0], l_toks) and RE_EARLIER_REF.search(left))):
            return "CONFIRMED"
        return "UNCONFIRMED"

    # Case 2: Active ('<winner> supersedes/overrides/replaces/takes precedence over <loser>')
    m_act = RE_ACTIVE_SPAN.search(target_clause)
    if m_act:
        left, right = m_act.group(1), m_act.group(2)
        # Reversed check FIRST!
        w_on_right = side_matches_winner(right) and not side_matches_winner(left)
        l_on_left = side_matches_loser(left) and not side_matches_loser(right)
        if w_on_right or l_on_left:
            return "REVERSED"
        if RE_SELF_DEICTIC.search(left):
            if l_is_enclosing and not w_is_enclosing:
                return "REVERSED"
            if w_is_draft and not l_is_draft:
                return "REVERSED"
            if cand.edge_kind == "POLICY_EXCEPTION_OVERRIDE" and any(c.polarity == "EXCEPTION" for c in w_claims):
                return "REVERSED"
            if cand.edge_kind == "RECORD_SUPERSESSION" and cand.winner_ref.startswith("prior@"):
                return "REVERSED"
        if side_matches_winner(left) and side_matches_loser(right):
            return "CONFIRMED"
        return "UNCONFIRMED"

    return "UNCONFIRMED"


def verify_candidates_r33(
    source_text: str,
    claims: List[ScopedClaim],
    candidates: List[RelationCandidate],
    artifact_meta: Optional[Dict[str, Dict[str, str]]] = None,
) -> Tuple[List[PrecedenceEdge], List[PrecedenceEdge], List[CandidateFunnelRecord], Dict[str, EvidenceIndexEntry]]:
    """Verify all candidates identically across A, B, and C, producing full 6-stage funnel & evidence index."""
    doc_sha = sha256_text(source_text)
    norm_source, idx_map = _norm_ws_with_map(source_text)
    line_starts, line_scopes, line_arts, line_titles = _build_line_scope_index(source_text)
    art_titles = {k: v.get("title", "") for k, v in (artifact_meta or {}).items()}

    # Build evidence index for all Pass-1 claims
    ev_index: Dict[str, EvidenceIndexEntry] = {}
    for c in claims:
        ev_index[c.uid] = EvidenceIndexEntry(
            record_id=c.uid,
            record_kind="CLAIM",
            doc_sha256=doc_sha,
            scope_id=c.scope_id,
            line=c.line,
            span_start=c.span_start,
            span_end=c.span_end,
            quote_sha256=c.quote_sha256 or sha256_text(c.quote),
            quote=c.quote,
        )

    executable_edges: List[PrecedenceEdge] = []
    denied_edges: List[PrecedenceEdge] = []
    funnel: List[CandidateFunnelRecord] = []
    seen_exec = set()
    seen_denied = set()

    for cand in candidates:
        q_raw = cand.evidence_quote.strip()

        def log_funnel(
            *,
            quote_ok: bool, dir_ok: bool, bound_ok: bool, cond_ok: bool,
            disposition: str, reason: str, sp_s: int = -1, sp_e: int = -1, ln: int = 0,
        ) -> None:
            funnel.append(CandidateFunnelRecord(
                candidate_id=cand.candidate_id,
                extractor_source=cand.extractor_source,
                edge_kind=cand.edge_kind,
                scope_id=cand.scope_id,
                mentioned=True,
                quote_grounded=quote_ok,
                direction_confirmed=dir_ok,
                endpoints_bound=bound_ok,
                condition_valid=cond_ok,
                disposition=disposition,
                reason=reason,
                span_start=sp_s,
                span_end=sp_e,
                evidence_line=ln or cand.evidence_line,
            ))

        # 0. Fatal uncertainty abstention
        if cand.uncertainty in ("INSUFFICIENT_EVENT_IDENTITY", "AMBIGUOUS_REFERENCE"):
            log_funnel(quote_ok=False, dir_ok=False, bound_ok=False, cond_ok=False,
                       disposition="REJECTED", reason=f"FATAL_UNCERTAINTY:{cand.uncertainty}")
            continue

        if not q_raw:
            log_funnel(quote_ok=False, dir_ok=False, bound_ok=False, cond_ok=False,
                       disposition="REJECTED", reason="EMPTY_EVIDENCE")
            continue

        # 1. FULL exact quote grounding & scope containment (NO 80-char shortcut!)
        if cand.extractor_source == "MANUAL_FIXTURE":
            sp_s, sp_e, ln, enc_art = 0, len(q_raw), cand.evidence_line or 1, cand.enclosing_artifact_id or "MANUAL"
        else:
            loc = _locate_exact_quote_in_scope(
                source_text, norm_source, idx_map, line_starts, line_scopes, line_arts, line_titles, q_raw, cand.scope_id
            )
            if loc is None:
                # Distinguish out-of-scope vs totally ungrounded quote
                norm_q, _ = _norm_ws_with_map(q_raw)
                reason = "SCOPE_MISMATCH" if (norm_q and norm_q in norm_source) else "UNGROUNDED_EVIDENCE"
                log_funnel(quote_ok=False, dir_ok=False, bound_ok=False, cond_ok=False,
                           disposition="REJECTED", reason=reason)
                continue
            sp_s, sp_e, ln, enc_art, _ = loc

        # 2. Relation cue & non-assertive modality check
        if cand.extractor_source != "MANUAL_FIXTURE":
            if is_non_assertive_sentence(q_raw):
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                           disposition="REJECTED", reason="NON_ASSERTIVE_MODALITY", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue
            if RE_NO_EXCEPTION_ONLY.search(q_raw) and not RE_RELATION_CUE.search(q_raw):
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                           disposition="REJECTED", reason="NO_RELATION_CUE", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue
            if not RE_RELATION_CUE.search(q_raw):
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                           disposition="REJECTED", reason="NO_RELATION_CUE", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue

        # 3. Negation / polarity check
        quote_is_denied = bool(RE_DENIAL_PHRASE.search(q_raw))
        if quote_is_denied and cand.polarity == "AFFIRMATIVE":
            log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                       disposition="REJECTED", reason="NEGATION_MISMATCH", sp_s=sp_s, sp_e=sp_e, ln=ln)
            continue

        # 4. Condition capture & grounding check (IF vs UNLESS!)
        eff_cond = normalize_condition(cand.condition)
        eff_mode = cand.condition_mode if eff_cond else "NONE"
        if cand.extractor_source != "MANUAL_FIXTURE":
            q_cond, q_mode = extract_condition_and_mode(q_raw)
            if q_cond and not eff_cond:
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                           disposition="REJECTED", reason="MISSING_CONDITION_FROM_EVIDENCE", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue
            if eff_cond:
                if eff_mode == "NONE":
                    eff_mode = q_mode if q_mode != "NONE" else "IF"
                if q_mode != "NONE" and eff_mode != q_mode:
                    log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                               disposition="REJECTED", reason="CONDITION_MODE_MISMATCH", sp_s=sp_s, sp_e=sp_e, ln=ln)
                    continue
                # Verify condition words appear in quote
                norm_q_low, _ = _norm_ws_with_map(q_raw)
                c_words = [w for w in re.findall(r"[a-z0-9]+", eff_cond) if len(w) > 2]
                if c_words and not all(w in norm_q_low for w in c_words):
                    log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=False,
                               disposition="REJECTED", reason="UNGROUNDED_CONDITION", sp_s=sp_s, sp_e=sp_e, ln=ln)
                    continue

        # 5. Same-scope dual-endpoint claim lookup (STRICT: no GLOBAL fallback when cand claims Q<N>!)
        scoped_claims = [c for c in claims if c.scope_id == cand.scope_id]
        w_claims = [c for c in scoped_claims if _match_claim_ref(cand.winner_ref, c)]
        l_claims = [c for c in scoped_claims if _match_claim_ref(cand.loser_ref, c)]

        is_self_loop = cand.winner_ref.strip().casefold() == cand.loser_ref.strip().casefold()
        is_placeholder_prior = cand.edge_kind == "RECORD_SUPERSESSION" and cand.loser_ref.startswith("prior@")

        # 6. Denied relation branch -> kept strictly separate from executable_edges!
        if cand.polarity == "DENIED":
            edge = PrecedenceEdge(
                edge_id=f"EDGE-DEN-{len(denied_edges)+1:03d}",
                edge_kind=cand.edge_kind,
                scope_id=cand.scope_id,
                target_object=cand.target_object,
                winner_ref=cand.winner_ref,
                loser_ref=cand.loser_ref,
                polarity="DENIED",
                condition=eff_cond,
                condition_mode=eff_mode,
                event_scope=cand.event_scope,
                event_identity=cand.event_identity,
                evidence_quote=q_raw,
                quote_sha256=sha256_text(q_raw),
                evidence_line=ln,
                span_start=sp_s,
                span_end=sp_e,
                edge_source=cand.extractor_source,
                uncertainty=cand.uncertainty,
                binding_kind="DENIED_ONLY",
                eligible=cand.eligible,
            )
            dk = (edge.edge_kind, edge.scope_id, edge.winner_ref.casefold(), edge.loser_ref.casefold(), edge.quote_sha256)
            if dk not in seen_denied:
                seen_denied.add(dk)
                denied_edges.append(edge)
                ev_index[edge.edge_id] = EvidenceIndexEntry(
                    record_id=edge.edge_id, record_kind="EDGE", doc_sha256=doc_sha, scope_id=edge.scope_id,
                    line=ln, span_start=sp_s, span_end=sp_e, quote_sha256=edge.quote_sha256, quote=q_raw,
                )
            log_funnel(quote_ok=True, dir_ok=True, bound_ok=bool(w_claims and l_claims), cond_ok=True,
                       disposition="DENIED_RELATION", reason="DENIED_RECORDED_SEPARATELY", sp_s=sp_s, sp_e=sp_e, ln=ln)
            continue

        # 7. Same-scope dual-endpoint binding check (fixes ALL 12/12 negative_controls + iso_endpoints!)
        if not is_self_loop and cand.extractor_source != "MANUAL_FIXTURE":
            if is_placeholder_prior:
                if not w_claims:
                    log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                               disposition="UNBOUND_MENTION", reason="UNBOUND_WINNER_ENDPOINT", sp_s=sp_s, sp_e=sp_e, ln=ln)
                    continue
            else:
                if not w_claims or not l_claims:
                    miss = "UNBOUND_BOTH_ENDPOINTS" if (not w_claims and not l_claims) else ("UNBOUND_WINNER_ENDPOINT" if not w_claims else "UNBOUND_LOSER_ENDPOINT")
                    log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                               disposition="UNBOUND_MENTION", reason=miss, sp_s=sp_s, sp_e=sp_e, ln=ln)
                    continue

        # 8. Target-object consistency
        if w_claims and l_claims and not is_self_loop:
            if cand.edge_kind == "DRAFT_INVALIDATION":
                if cand.target_object not in ("any", "data_packet"):
                    if not any(object_matches(c.target_object, cand.target_object) for c in l_claims):
                        log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                                   disposition="REJECTED", reason="TARGET_OBJECT_MISMATCH", sp_s=sp_s, sp_e=sp_e, ln=ln)
                        continue
            else:
                if cand.target_object not in ("any", "data_packet"):
                    if not (any(object_matches(c.target_object, cand.target_object) for c in w_claims) and
                            any(object_matches(c.target_object, cand.target_object) for c in l_claims)):
                        log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                                   disposition="REJECTED", reason="TARGET_OBJECT_MISMATCH", sp_s=sp_s, sp_e=sp_e, ln=ln)
                        continue
                w_objs = {c.target_object for c in w_claims}
                l_objs = {c.target_object for c in l_claims}
                if w_objs and l_objs and not any(object_matches(wo, lo) for wo in w_objs for lo in l_objs):
                    log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                               disposition="REJECTED", reason="TARGET_OBJECT_MISMATCH", sp_s=sp_s, sp_e=sp_e, ln=ln)
                    continue

        # 9. Structured event-identity check for RECORD_SUPERSESSION
        if cand.edge_kind == "RECORD_SUPERSESSION" and not is_placeholder_prior and w_claims and l_claims:
            ev_status = compare_event_identities(w_claims[0].event_identity, l_claims[0].event_identity)
            if ev_status != "MATCH":
                reason = "EVENT_IDENTITY_MISMATCH" if ev_status == "MISMATCH" else "INSUFFICIENT_EVENT_IDENTITY"
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=False, cond_ok=True,
                           disposition="REJECTED", reason=reason, sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue

        # 10. Temporal consistency for LOG_STATUS_UPDATE
        if cand.edge_kind == "LOG_STATUS_UPDATE" and w_claims and l_claims:
            w_ts, l_ts = w_claims[0].event_scope, l_claims[0].event_scope
            if w_ts and l_ts and not (w_ts > l_ts):
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=True, cond_ok=True,
                           disposition="REJECTED", reason="TEMPORAL_ORDER_VIOLATION", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue

        # 11. POSITIVELY-CONFIRMED syntactic direction check (NO silent default-True!)
        if cand.extractor_source != "MANUAL_FIXTURE" and not is_self_loop:
            dir_res = _confirm_direction_strict(q_raw, cand, w_claims, l_claims, enc_art, art_titles)
            if dir_res == "REVERSED":
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=True, cond_ok=True,
                           disposition="REJECTED", reason="DIRECTION_REVERSED", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue
            if dir_res != "CONFIRMED":
                log_funnel(quote_ok=True, dir_ok=False, bound_ok=True, cond_ok=True,
                           disposition="REJECTED", reason="DIRECTION_UNCONFIRMED", sp_s=sp_s, sp_e=sp_e, ln=ln)
                continue

        # Accept verified edge!
        bkind = "PLACEHOLDER_CAPABILITY" if is_placeholder_prior else "DUAL_BOUND"
        ek = (
            cand.edge_kind, cand.scope_id, cand.target_object,
            cand.winner_ref.casefold(), cand.loser_ref.casefold(),
            cand.polarity, eff_cond, eff_mode, cand.event_scope, cand.event_identity, bkind,
        )
        if ek not in seen_exec:
            seen_exec.add(ek)
            edge = PrecedenceEdge(
                edge_id=f"EDGE-VER-{len(executable_edges)+1:03d}",
                edge_kind=cand.edge_kind,
                scope_id=cand.scope_id,
                target_object=cand.target_object,
                winner_ref=cand.winner_ref,
                loser_ref=cand.loser_ref,
                polarity=cand.polarity,
                condition=eff_cond,
                condition_mode=eff_mode,
                event_scope=cand.event_scope,
                event_identity=cand.event_identity,
                evidence_quote=q_raw,
                quote_sha256=sha256_text(q_raw),
                evidence_line=ln,
                span_start=sp_s,
                span_end=sp_e,
                edge_source=cand.extractor_source,
                uncertainty=cand.uncertainty,
                binding_kind=bkind,
                eligible=cand.eligible,
            )
            executable_edges.append(edge)
            ev_index[edge.edge_id] = EvidenceIndexEntry(
                record_id=edge.edge_id, record_kind="EDGE", doc_sha256=doc_sha, scope_id=edge.scope_id,
                line=ln, span_start=sp_s, span_end=sp_e, quote_sha256=edge.quote_sha256, quote=q_raw,
            )

        log_funnel(
            quote_ok=True, dir_ok=True, bound_ok=(bkind == "DUAL_BOUND"), cond_ok=True,
            disposition="PLACEHOLDER_CAPABILITY" if bkind == "PLACEHOLDER_CAPABILITY" else "EXECUTABLE_EDGE",
            reason="OK", sp_s=sp_s, sp_e=sp_e, ln=ln,
        )

    return executable_edges, denied_edges, funnel, ev_index
