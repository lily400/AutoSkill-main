"""R3.3 General Normalization, Event-Identity & Non-Trigger-Specific Layout Normalization."""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

RE_ATTEMPT_TOKEN = re.compile(r"\b((?:attempt|trial|round|session|batch|phase|stage)\s+[A-Za-z0-9\-]+)\b", re.I)
RE_MEASUREMENT_SEG = re.compile(r"^\d+(?:\.\d+)?\s*(?:kg|lb|lbs|m|cm|mm|ft|nm|km|%|s|ms|min|hr|hrs|days?|hours?)\b", re.I)
RE_KV_SEGMENT = re.compile(r"^([A-Za-z][A-Za-z0-9 _\-]{1,28}?)\s*:\s*(.+)$")

# Structural line starts that MUST NEVER be joined onto a preceding line during soft-wrap normalization
RE_STRUCTURAL_LINE_START = re.compile(
    r"^\s*(?:#{1,6}\s|[-*•]\s|\d+[.)]\s|\||=+|\---|\[|Artifact\s+[A-Za-z]*\d+|"
    r"Header\s*:|Notes?\s*:|Appendix\s*:|Document\s*:|Drill\s*:|Message\s+from\s*:|"
    r"Component\s+\d+|Votes?\s*:|Comments?\s*:|Signed\s*:|Status\s*:|Verdict\s*:|"
    r"Conditions?\s*:|Flags?\s*:|Context\s*:|Final\s+Task|PRIOR\s+OUTPUTS|ARTIFACTS|"
    r"TD\s+Note\s*:|```|\{|\}|\]|\"[A-Za-z0-9_]+\"\s*:)",
    re.I,
)
RE_ENDS_TERMINAL_PUNCT = re.compile(r"[.!?:;)\]}|\"'”’]\s*$")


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


def preprocess_soft_wraps_general(text: str) -> Tuple[str, List[Dict[str, int]]]:
    """General layout-level soft-wrap rejoin preprocessor (ZERO trigger-word hardcoding!).

    Rejoins a line onto the preceding line ONLY when:
      1. Both lines are non-empty,
      2. The preceding line is NOT a heading/table/JSON/delimiter line and does NOT end with
         sentence/clause-ending punctuation (. ! ? : ; | ) ] } ),
      3. The following line is NOT a structural start (heading, bullet, numbered item, table row,
         Artifact/Header/Note label, code fence, or JSON line), AND
      4. The preceding line ends with a word/number/symbol token and the next line begins with
         a lowercase word, version/numeric token, or continuation word.

    Returns (normalized_text, join_audit_records).
    """
    raw_lines = text.splitlines()
    out_lines: List[str] = []
    joins: List[Dict[str, int]] = []

    for idx, line in enumerate(raw_lines, 1):
        if (
            out_lines
            and out_lines[-1].strip()
            and line.strip()
            and not RE_ENDS_TERMINAL_PUNCT.search(out_lines[-1])
            and not RE_STRUCTURAL_LINE_START.match(line)
            and not re.match(r"^\s*(?:#{1,6}\s|\||=+|\---|```|\{|\}|Artifact\s+[A-Za-z]*\d+)", out_lines[-1], re.I)
            and not re.match(r"^[A-Z][A-Za-z0-9 '&\-]{1,45}$", out_lines[-1].strip())
            and re.search(r"[A-Za-z0-9%]\s*$", out_lines[-1])
            and re.match(r"^\s*[A-Za-z0-9(\"'“]", line)
        ):
            out_lines[-1] = out_lines[-1].rstrip() + " " + line.lstrip()
            joins.append({"joined_line": idx, "onto_out_line": len(out_lines)})
        else:
            out_lines.append(line)

    trailing_nl = "\n" if text.endswith("\n") else ""
    return "\n".join(out_lines) + trailing_nl, joins


def parse_event_identity_from_header(header_body: str) -> Tuple[Optional[str], Optional[str]]:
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
            k, v = k.strip().lower(), v.strip().lower()
            if k and v:
                out[k] = v
    return out


def compare_event_identities(id_a: Optional[str], id_b: Optional[str]) -> str:
    ma = parse_identity_map(id_a)
    mb = parse_identity_map(id_b)
    if not ma or not mb:
        return "INSUFFICIENT"
    if ma.get("attempt") and mb.get("attempt") and ma["attempt"] != mb["attempt"]:
        return "MISMATCH"
    dist_a = {k: v for k, v in ma.items() if k != "attempt"}
    dist_b = {k: v for k, v in mb.items() if k != "attempt"}
    if not dist_a or not dist_b:
        return "INSUFFICIENT"
    if set(dist_a.keys()) != set(dist_b.keys()):
        for k in set(dist_a) & set(dist_b):
            if dist_a[k] != dist_b[k]:
                return "MISMATCH"
        return "INSUFFICIENT"
    for k in dist_a:
        if dist_a[k] != dist_b[k]:
            return "MISMATCH"
    return "MATCH"


def object_matches(claim_obj: str, query_obj: str) -> bool:
    c = normalize_object(claim_obj)
    q = normalize_object(query_obj)
    if c == q:
        return True
    c_toks = c.split()
    q_toks = q.split()
    if len(c_toks) < len(q_toks) and q_toks[-len(c_toks):] == c_toks:
        return True
    if len(q_toks) < len(c_toks) and c_toks[-len(q_toks):] == q_toks:
        return True
    return False
