"""R3.2 Normalization & Structured Event-Identity Utilities (ZERO task-specific hardcoding)."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

# Pure grammatical function words (no domain nouns!)
CONDITION_STOPWORDS: Set[str] = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "that", "this", "these", "those",
    "there", "it", "its", "of", "with", "for", "on", "in", "at", "to", "by", "as",
    "only", "if", "when", "provided", "assuming", "then",
}

NEGATION_TOKENS: Set[str] = {"not", "no", "never", "without", "non", "absent", "lacks", "lacking", "missing"}

RE_ATTEMPT_TOKEN = re.compile(r"\b((?:attempt|trial|round|session|batch|phase|stage)\s+[A-Za-z0-9\-]+)\b", re.I)
RE_MEASUREMENT_SEG = re.compile(r"^\d+(?:\.\d+)?\s*(?:kg|lb|lbs|m|cm|mm|ft|nm|km|%|s|ms|min|hr|hrs|days?|hours?)\b", re.I)
RE_KV_SEGMENT = re.compile(r"^([A-Za-z][A-Za-z0-9 _\-]{1,28}?)\s*:\s*(.+)$")


def normalize_object(raw: str) -> str:
    s = re.sub(
        r"\b(?:the|an?|this|that|its|their|our|your|final|official|current|approved|valid|any|each|every|works?)\b",
        " ",
        raw,
        flags=re.I,
    )
    s = re.sub(r"[^a-z0-9_\s]+", " ", s.lower())
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > 4 and re.search(r"(?:ss|ch|sh|x|z)es$", s):
        s = s[:-2]
    elif s.endswith("s") and len(s) > 4 and not s.endswith(("ss", "us", "is")):
        s = s[:-1]
    return s or "generic_object"


def normalize_condition(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    c = re.sub(r"\s+", " ", raw.strip(" .,;:\"'")).lower()
    return c or None


def normalize_unit(raw: str) -> str:
    u = str(raw).strip().lower()
    if u in ("days", "hours", "minutes", "seconds", "percents", "meters"):
        return u[:-1]
    if u == "m":
        return "meter"
    if u == "%":
        return "percent"
    return u


def tokenize_predicate(text: str, strip_tokens: Optional[Set[str]] = None) -> Set[str]:
    """Extract normalized predicate content tokens, stripping pure grammatical words."""
    norm = re.sub(r"[^a-z0-9_\s]+", " ", text.lower())
    toks = [t for t in norm.split() if t and t not in CONDITION_STOPWORDS]
    if strip_tokens:
        toks = [t for t in toks if t not in strip_tokens]
    return set(toks)


def has_negation_token(text: str) -> bool:
    norm = re.sub(r"[^a-z0-9_\s]+", " ", text.lower())
    return any(t in NEGATION_TOKENS for t in norm.split())


def parse_event_identity_from_header(header_body: str) -> Tuple[Optional[str], Optional[str]]:
    """Parse structured multi-facet event identity from a record header line.

    Returns (local_event_scope, canonical_event_identity).
    Example:
      'Event: Division A — Task X — Attempt 2 — Participant: Person P — 100.0 kg'
      -> local_event_scope = 'attempt 2'
      -> canonical_event_identity = 'attempt=attempt 2;ctx=division a|task x;participant=person p'
    """
    body = re.sub(r"^\s*Event\s*:\s*", "", header_body.strip(), flags=re.I)
    segments = [seg.strip() for seg in re.split(r"\s*[—–|;]\s*|\s+--\s+", body) if seg.strip()]

    attempt_tok: Optional[str] = None
    kv_facets: Dict[str, str] = {}
    ctx_facets: List[str] = []

    for seg in segments:
        if RE_MEASUREMENT_SEG.match(seg):
            continue
        m_att = RE_ATTEMPT_TOKEN.search(seg)
        if m_att and len(seg) <= 30 and ":" not in seg:
            attempt_tok = re.sub(r"\s+", " ", m_att.group(1).lower()).strip()
            continue
        m_kv = RE_KV_SEGMENT.match(seg)
        if m_kv:
            k_raw = re.sub(r"[^a-z0-9]+", "_", m_kv.group(1).strip().lower()).strip("_")
            v_raw = re.sub(r"[^a-z0-9\s]+", " ", m_kv.group(2).strip().lower())
            v_raw = re.sub(r"\s+", " ", v_raw).strip()
            if k_raw and v_raw:
                kv_facets[k_raw] = v_raw
            continue
        # Strip embedded attempt if segment also carries other info
        if m_att and attempt_tok is None:
            attempt_tok = re.sub(r"\s+", " ", m_att.group(1).lower()).strip()
        cleaned = re.sub(r"[^a-z0-9\s]+", " ", seg.lower())
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        if cleaned and cleaned != attempt_tok:
            ctx_facets.append(cleaned)

    parts: List[str] = []
    if attempt_tok:
        parts.append(f"attempt={attempt_tok}")
    if ctx_facets:
        parts.append("ctx=" + "|".join(ctx_facets))
    for k in sorted(kv_facets):
        parts.append(f"{k}={kv_facets[k]}")

    identity = ";".join(parts) if parts else None
    local_scope = attempt_tok or (ctx_facets[0][:40] if ctx_facets else None)
    return local_scope, identity


def parse_identity_map(identity: Optional[str]) -> Dict[str, str]:
    if not identity:
        return {}
    out: Dict[str, str] = {}
    for part in identity.split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            k = k.strip().lower()
            v = v.strip().lower()
            if k and v:
                out[k] = v
    return out


def compare_event_identities(id_a: Optional[str], id_b: Optional[str]) -> str:
    """Compare two structured event identities.

    Returns:
      'MATCH'        : both have sufficient structured facets and all facets match
      'MISMATCH'     : at least one comparable facet conflicts (different subject/event/activity/attempt)
      'INSUFFICIENT' : missing required distinguishing info (e.g. only bare attempt without subject/context)
    """
    ma = parse_identity_map(id_a)
    mb = parse_identity_map(id_b)
    if not ma or not mb:
        return "INSUFFICIENT"

    # Check attempt match if present on either
    if ma.get("attempt") and mb.get("attempt") and ma["attempt"] != mb["attempt"]:
        return "MISMATCH"

    # Non-attempt distinguishing keys (e.g. subject/athlete/lifter/participant/session/ctx)
    dist_a = {k: v for k, v in ma.items() if k != "attempt"}
    dist_b = {k: v for k, v in mb.items() if k != "attempt"}

    # Bare attempt alone without any distinguishing entity/context is INSUFFICIENT for cross-record binding!
    if not dist_a or not dist_b:
        return "INSUFFICIENT"

    # If one has a distinguishing facet key the other lacks, we cannot assume they are the same event
    if set(dist_a.keys()) != set(dist_b.keys()):
        # Check if overlapping keys already mismatch
        for k in set(dist_a) & set(dist_b):
            if dist_a[k] != dist_b[k]:
                return "MISMATCH"
        return "INSUFFICIENT"

    for k in dist_a:
        if dist_a[k] != dist_b[k]:
            return "MISMATCH"

    return "MATCH"


def object_matches(claim_obj: str, query_obj: str) -> bool:
    """Object-scoped matching for status/rule policies (prevents cross-object pollution!).

    Matches exact normalized object, OR head-noun suffix match (e.g., 'permit' matches 'travel permit',
    'package' matches 'decision package'), NEVER matching disjoint nouns ('invoice' vs 'travel permit').
    """
    c = normalize_object(claim_obj)
    q = normalize_object(query_obj)
    if c == q:
        return True
    c_toks = c.split()
    q_toks = q.split()
    # Single-word or suffix head noun match (e.g. 'permit' is the head noun of 'travel permit')
    if len(c_toks) < len(q_toks) and q_toks[-len(c_toks):] == c_toks:
        return True
    if len(q_toks) < len(c_toks) and c_toks[-len(q_toks):] == q_toks:
        return True
    return False
