"""R3.4 Strictly Independent Disk Read-Back Verifier CLI.

CRITICAL ISOLATION GUARANTEE:
  - Executed as a standalone subprocess:
      python -I -B -m prototype_m1m2m3_r3_4.verifier_cli --bank-dir <DIR> --queries-json <FILE>
  - Reads ONLY the published `SKILL.md` files inside `--bank-dir` and the queries in `--queries-json`.
  - NEVER reads intermediate IR, raw source documents, provenance indexes, or expected answers!
  - Parses the visible `format_version: r3.4-v1` Markdown cleanly (including adaptive tilde-fenced
    payloads with backticks, pipes `|`, colons `:`, nested code fences, exact spaces, & multiline text).
  - Enforces strict event-scope matching:
      * Rejects malformed, empty, partial, or duplicate-key event queries (`INVALID_EVENT_QUERY`).
      * Single unique event allows unspecified `event_identity`.
      * Multiple events with unspecified `event_identity` -> explicit `AMBIGUOUS_EVENT` (NEVER picks latest!).
      * Same-event unresolved contradiction -> explicit `CONFLICT` (distinct from `AMBIGUOUS_EVENT`!).
      * Nonexistent event -> explicit `UNKNOWN`.
  - Never promotes `Document Examples (Non-Normative)` into normative facts or rules.
  - Never defaults unknown permissions to permitted.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

# Minimal self-contained normalization + condition helpers so subprocess needs NO compiler/extractor imports!
GRAMMATICAL_STOPWORDS: Set[str] = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "that", "this", "these", "those",
    "there", "it", "its", "of", "with", "for", "on", "in", "at", "to", "by", "as",
    "only", "if", "when", "provided", "assuming", "then", "unless", "except",
}
NEGATION_WORDS: Set[str] = {"not", "no", "never", "without", "non", "absent", "lacks", "lacking", "missing"}
RE_FENCE_OPEN_INDENTED = re.compile(r"^  (~{4,})(?:text)?\s*$")
RE_ENTRY_HDR = re.compile(r"^###\s+\[([^\]]+)\]\s+(.+?)\s*$")
RE_KV_LINE = re.compile(r"^- ([a-z0-9_]+):(?:\s+(.*))?$")


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _norm_obj(raw: str) -> str:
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


def _norm_unit(raw: str) -> str:
    u = str(raw).strip().lower()
    if u in ("days", "hours", "minutes", "seconds", "percents", "meters"):
        return u[:-1]
    if u == "m":
        return "meter"
    if u == "%":
        return "percent"
    return u


def _obj_matches(a: str, b: str) -> bool:
    na, nb = _norm_obj(a), _norm_obj(b)
    if na == nb:
        return True
    at, bt = na.split(), nb.split()
    if len(at) < len(bt) and bt[-len(at):] == at:
        return True
    if len(bt) < len(at) and at[-len(bt):] == bt:
        return True
    return False


def _validate_and_parse_event_identity(raw: Optional[str]) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Strictly validate an explicit `event_identity` query string.

    Returns (parsed_map, error_reason). If `raw` is None, returns (None, None).
    Rejects empty strings, missing `=`, empty keys/values, duplicate keys, control chars,
    or partial wildcard markers (`*`, `?`).
    """
    if raw is None:
        return None, None
    if not isinstance(raw, str):
        return None, "MALFORMED_EVENT_IDENTITY_TYPE"
    if raw == "" or raw.strip() == "":
        return None, "EMPTY_EVENT_IDENTITY"
    if any(ord(ch) < 32 for ch in raw):
        return None, "CONTROL_CHAR_IN_EVENT_IDENTITY"
    if "*" in raw or "?" in raw:
        return None, "WILDCARD_NOT_ALLOWED"

    parts = [p.strip() for p in raw.split(";")]
    if any(not p for p in parts):
        return None, "EMPTY_EVENT_SEGMENT"

    parsed: Dict[str, str] = {}
    for seg in parts:
        if "=" not in seg:
            return None, "MISSING_KV_SEPARATOR"
        k, v = seg.split("=", 1)
        kn = k.strip().lower()
        vn = re.sub(r"\s+", " ", v.strip().lower())
        if not kn or not vn:
            return None, "EMPTY_KEY_OR_VALUE"
        if not re.fullmatch(r"[a-z][a-z0-9_]*", kn):
            return None, "INVALID_KEY_SYNTAX"
        if kn in parsed:
            return None, f"DUPLICATE_EVENT_KEY:{kn}"
        parsed[kn] = vn
    return parsed, None


def _parse_stored_event_map(raw: str) -> Dict[str, str]:
    if not raw:
        return {}
    out: Dict[str, str] = {}
    for seg in raw.split(";"):
        if "=" in seg:
            k, v = seg.split("=", 1)
            kn, vn = k.strip().lower(), re.sub(r"\s+", " ", v.strip().lower())
            if kn and vn:
                out[kn] = vn
    return out


def _event_maps_exact_match(query_map: Dict[str, str], stored_map: Dict[str, str]) -> bool:
    """Exact key-value match (NO partial prefix fallback!)."""
    if not query_map or not stored_map:
        return False
    for k, qv in query_map.items():
        if k not in stored_map:
            return False
        if stored_map[k] != qv:
            return False
    return True


def _eval_condition(cond: str, cond_mode: str, query_conditions: Optional[Dict[str, bool]]) -> str:
    if not cond or cond_mode in ("", "NONE"):
        return "SATISFIED"
    if not query_conditions:
        return "MISSING"

    def _toks(t: str) -> Set[str]:
        return {w for w in re.sub(r"[^a-z0-9_\s]+", " ", t.lower()).split() if w and w not in GRAMMATICAL_STOPWORDS}

    def _has_neg(t: str) -> bool:
        return any(w in NEGATION_WORDS for w in re.sub(r"[^a-z0-9_\s]+", " ", t.lower()).split())

    cn = re.sub(r"\s+", " ", cond.strip(" .,;:\"'")).lower()
    req_toks = _toks(cn)
    votes: Set[str] = set()
    for qk, qv in query_conditions.items():
        qkn = re.sub(r"\s+", " ", qk.strip(" .,;:\"'")).lower()
        q_neg = _has_neg(qkn)
        q_toks = _toks(qkn) - NEGATION_WORDS
        if qkn == cn or (req_toks and req_toks.issubset(q_toks)):
            eff = (not bool(qv)) if q_neg else bool(qv)
            votes.add("SATISFIED" if eff else "UNSATISFIED")

    if len(votes) > 1:
        raw_res = "CONTRADICTORY"
    elif votes:
        raw_res = next(iter(votes))
    else:
        raw_res = "MISSING"

    if cond_mode == "UNLESS":
        if raw_res == "SATISFIED":
            return "UNSATISFIED"
        if raw_res == "UNSATISFIED":
            return "SATISFIED"
    return raw_res


@dataclass
class ParsedEntry:
    entry_id: str
    kind: str
    section: str
    fields: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedSkillBank:
    frontmatter: Dict[str, str] = field(default_factory=dict)
    source_docs: List[Dict[str, str]] = field(default_factory=list)
    facts: List[ParsedEntry] = field(default_factory=list)
    rules: List[ParsedEntry] = field(default_factory=list)
    anchors: List[ParsedEntry] = field(default_factory=list)
    precedence: List[ParsedEntry] = field(default_factory=list)
    joint_constraints: List[ParsedEntry] = field(default_factory=list)
    examples: List[ParsedEntry] = field(default_factory=list)
    unresolved: List[ParsedEntry] = field(default_factory=list)
    parse_errors: List[str] = field(default_factory=list)


def parse_r34_skill_markdown(text: str) -> ParsedSkillBank:
    """Losslessly parse a single visible `r3.4-v1` SKILL.md back into structured entries."""
    bank = ParsedSkillBank()
    lines = text.replace("\r\n", "\n").split("\n")
    idx = 0
    n = len(lines)

    # 1. YAML Frontmatter
    if n > 0 and lines[0].strip() == "---":
        idx = 1
        while idx < n and lines[idx].strip() != "---":
            if ":" in lines[idx]:
                k, v = lines[idx].split(":", 1)
                bank.frontmatter[k.strip()] = v.strip()
            idx += 1
        idx += 1

    if bank.frontmatter.get("format_version") != "r3.4-v1":
        bank.parse_errors.append(f"UNSUPPORTED_FORMAT_VERSION:{bank.frontmatter.get('format_version')}")
        return bank

    cur_section = ""
    cur_entry: Optional[ParsedEntry] = None

    def _commit_entry() -> None:
        nonlocal cur_entry
        if cur_entry is None:
            return
        sec = cur_entry.section
        if sec == "Facts":
            bank.facts.append(cur_entry)
        elif sec == "Normative Rules":
            bank.rules.append(cur_entry)
        elif sec == "Verbatim Anchors":
            bank.anchors.append(cur_entry)
        elif sec == "Scoped Precedence & Overrides":
            if cur_entry.kind in ("SHARED_POLICY_VERSION", "SHARED_BASIS"):
                bank.joint_constraints.append(cur_entry)
            else:
                bank.precedence.append(cur_entry)
        elif sec == "Document Examples (Non-Normative)":
            bank.examples.append(cur_entry)
        elif sec == "Unresolved & Ambiguous Items":
            bank.unresolved.append(cur_entry)
        cur_entry = None

    while idx < n:
        ln = lines[idx]
        if ln.startswith("## "):
            _commit_entry()
            cur_section = ln[3:].strip()
            idx += 1
            continue

        if cur_section == "Source Documents" and ln.startswith("- doc_id="):
            rec: Dict[str, str] = {}
            for seg in ln[2:].split(" | "):
                if "=" in seg:
                    k, v = seg.split("=", 1)
                    rec[k.strip()] = v.strip()
            bank.source_docs.append(rec)
            idx += 1
            continue

        m_hdr = RE_ENTRY_HDR.match(ln)
        if m_hdr:
            _commit_entry()
            cur_entry = ParsedEntry(entry_id=m_hdr.group(1), kind=m_hdr.group(2), section=cur_section)
            idx += 1
            continue

        if cur_entry is not None:
            m_kv = RE_KV_LINE.match(ln)
            if m_kv:
                key = m_kv.group(1)
                val_inline = m_kv.group(2)
                if val_inline is None:
                    # Adaptive tilde-fenced multiline/exact payload block on next line!
                    if idx + 1 < n:
                        m_open = RE_FENCE_OPEN_INDENTED.match(lines[idx + 1])
                        if m_open:
                            fence = m_open.group(1)
                            idx += 2
                            buf: List[str] = []
                            while idx < n and lines[idx] != f"  {fence}":
                                # Strip the 2-space indentation added by renderer ONLY
                                buf.append(lines[idx][2:] if lines[idx].startswith("  ") else lines[idx])
                                idx += 1
                            cur_entry.fields[key] = "\n".join(buf)
                            idx += 1  # consume closing fence
                            continue
                    cur_entry.fields[key] = ""
                    idx += 1
                    continue
                if val_inline in ("true", "false"):
                    cur_entry.fields[key] = (val_inline == "true")
                else:
                    cur_entry.fields[key] = val_inline
                idx += 1
                continue

        idx += 1

    _commit_entry()
    return bank


def load_published_bank(bank_dir: pathlib.Path) -> ParsedSkillBank:
    merged = ParsedSkillBank()
    skill_files = sorted(bank_dir.rglob("SKILL.md"))
    if not skill_files:
        merged.parse_errors.append("NO_PUBLISHED_SKILL_FILES")
        return merged
    for sf in skill_files:
        txt = sf.read_text(encoding="utf-8")
        sub = parse_r34_skill_markdown(txt)
        if not merged.frontmatter:
            merged.frontmatter = dict(sub.frontmatter)
        merged.source_docs.extend(sub.source_docs)
        merged.facts.extend(sub.facts)
        merged.rules.extend(sub.rules)
        merged.anchors.extend(sub.anchors)
        merged.precedence.extend(sub.precedence)
        merged.joint_constraints.extend(sub.joint_constraints)
        merged.examples.extend(sub.examples)
        merged.unresolved.extend(sub.unresolved)
        merged.parse_errors.extend(sub.parse_errors)
    return merged


def _resolve_value_query(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    """Resolve fact or normative-value query strictly from parsed visible SKILL.md entries."""
    enable_multihop = query.get("enable_multihop")
    if enable_multihop is None:
        enable_multihop = (bank.frontmatter.get("multihop_enabled", "true").lower() == "true")

    ckind = str(query.get("claim_kind", "THRESHOLD"))
    target_obj = _norm_obj(str(query["target_object"]))
    unit = _norm_unit(query.get("unit", "any"))
    scope_id = query.get("scope_id")
    event_scope = query.get("event_scope")
    q_conds = query.get("conditions")

    # Strict event_identity validation — NEVER silently degrade malformed/empty/duplicate event keys!
    ev_map, ev_err = _validate_and_parse_event_identity(query.get("event_identity"))
    if ev_err is not None:
        return {"status": "INVALID_EVENT_QUERY", "reason": ev_err, "value": None, "edges_used": []}

    # Collect matching candidate nodes from Facts + Normative Rules (NEVER from Examples!)
    pool = list(bank.facts) + list(bank.rules)
    matching = [
        e for e in pool
        if (ckind == "ANY" or e.kind == ckind)
        and _obj_matches(str(e.fields.get("object", "")), target_obj)
        and (unit == "any" or _norm_unit(str(e.fields.get("unit", "none"))) == unit)
    ]
    if not matching:
        return {"status": "UNKNOWN", "reason": "NO_MATCHING_ENTRY", "value": None, "edges_used": []}

    # Scope selection
    active_scopes = sorted({str(e.fields.get("scope", "GLOBAL")) for e in matching if e.fields.get("active", True)})
    if scope_id is None:
        if len(active_scopes) == 1:
            eff_scope = active_scopes[0]
        else:
            return {"status": "UNKNOWN", "reason": "SCOPE_REQUIRED", "value": None, "scopes": active_scopes, "edges_used": []}
    else:
        eff_scope = str(scope_id)

    scoped = [e for e in matching if str(e.fields.get("scope", "GLOBAL")) == eff_scope]
    if not scoped and eff_scope != "GLOBAL":
        scoped = [e for e in matching if str(e.fields.get("scope", "GLOBAL")) == "GLOBAL"]

    if event_scope is not None:
        scoped = [e for e in scoped if str(e.fields.get("event_scope", "")).lower() == str(event_scope).lower()]

    if ev_map is not None:
        scoped = [e for e in scoped if _event_maps_exact_match(ev_map, _parse_stored_event_map(str(e.fields.get("event_identity", ""))))]
        if not scoped:
            return {"status": "UNKNOWN", "reason": "EVENT_NOT_FOUND", "value": None, "edges_used": []}
    else:
        # Unspecified event_identity: if 2+ distinct event identities exist in this scope -> AMBIGUOUS_EVENT!
        distinct_events = sorted({
            str(e.fields.get("event_identity", "")).strip()
            for e in scoped
            if e.fields.get("active", True) and str(e.fields.get("event_identity", "")).strip()
        })
        if len(distinct_events) >= 2:
            return {
                "status": "AMBIGUOUS_EVENT",
                "reason": "MULTIPLE_EVENTS_SPECIFY_EVENT_IDENTITY",
                "value": None,
                "distinct_events": distinct_events,
                "edges_used": [],
            }

    scoped_active = [e for e in scoped if e.fields.get("active", True) is not False]
    if not scoped_active:
        return {"status": "UNKNOWN", "reason": "NO_ACTIVE_ENTRY", "value": None, "edges_used": []}

    scoped_ids = {e.entry_id for e in scoped}
    active_ids = {e.entry_id for e in scoped_active}
    by_id = {e.entry_id: e for e in scoped}

    # Evaluate precedence relations from visible SKILL.md
    relation: Dict[str, Set[str]] = {e.entry_id: set() for e in (scoped if enable_multihop else scoped_active)}
    used_edges: List[Dict[str, Any]] = []
    pending_missing_cond = False
    pending_contra_cond = False

    for p in bank.precedence:
        if p.fields.get("eligible", True) is False:
            continue
        if str(p.fields.get("polarity", "AFFIRMATIVE")) == "DENIED":
            continue
        if str(p.fields.get("scope", "GLOBAL")) != eff_scope:
            continue
        if ev_map is not None and p.fields.get("event_identity"):
            if not _event_maps_exact_match(ev_map, _parse_stored_event_map(str(p.fields.get("event_identity", "")))):
                continue

        w_id = str(p.fields.get("winner_id", ""))
        l_id = str(p.fields.get("loser_id", ""))
        if w_id == l_id and w_id in active_ids:
            return {"status": "CONFLICT", "reason": "SELF_LOOP_PRECEDENCE", "value": None, "edges_used": used_edges}

        if not enable_multihop:
            if w_id not in active_ids or l_id not in active_ids:
                continue
        else:
            if w_id not in scoped_ids or l_id not in scoped_ids:
                # Allow cross-field DRAFT_INVALIDATION if loser is active in scoped
                if p.kind == "DRAFT_INVALIDATION" and l_id in active_ids:
                    pass
                else:
                    continue

        c_state = _eval_condition(str(p.fields.get("condition", "")), str(p.fields.get("condition_mode", "NONE")), q_conds)
        if c_state == "CONTRADICTORY":
            pending_contra_cond = True
            continue
        if c_state == "UNSATISFIED":
            continue
        if c_state == "MISSING":
            pending_missing_cond = True
            continue

        relation.setdefault(l_id, set()).add(w_id)
        relation.setdefault(w_id, set())
        used_edges.append({"id": p.entry_id, "winner": w_id, "loser": l_id, "kind": p.kind, "uncertainty": p.fields.get("uncertainty", "NONE")})

    if pending_contra_cond and not used_edges:
        return {"status": "UNKNOWN", "reason": "CONDITION_CONTRADICTORY", "value": None, "edges_used": []}
    if pending_missing_cond and not used_edges:
        return {"status": "UNKNOWN", "reason": "CONDITION_MISSING", "value": None, "edges_used": []}

    if not enable_multihop:
        surv = [by_id[u] for u in sorted(active_ids) if not relation.get(u)]
    else:
        try:
            tuple(TopologicalSorter({u: sorted(relation.get(u, set())) for u in sorted(relation)}).static_order())
        except CycleError:
            return {"status": "CONFLICT", "reason": "PRIORITY_CYCLE", "value": None, "edges_used": used_edges}

        inval_winners = {u["winner"] for u in used_edges if u.get("kind") == "DRAFT_INVALIDATION"}

        def _dom_by_active(uid: str) -> bool:
            vis: Set[str] = set()
            st = list(relation.get(uid, set()))
            while st:
                cur = st.pop()
                if cur in vis:
                    continue
                vis.add(cur)
                if cur in active_ids or cur in inval_winners:
                    return True
                st.extend(relation.get(cur, set()))
            return False

        surv = [by_id[u] for u in sorted(active_ids) if not _dom_by_active(u)]

    if not surv:
        has_missing = any(u.get("uncertainty") == "MISSING_FIELDS" for u in used_edges)
        return {
            "status": "UNKNOWN",
            "reason": "DRAFT_INVALIDATED_MISSING_FIELDS" if has_missing else "NO_SURVIVING_ENTRY",
            "value": None,
            "edges_used": used_edges,
        }

    vals = sorted({str(e.fields.get("value", "")) for e in surv})
    if len(vals) == 1:
        return {
            "status": "RESOLVED",
            "reason": "OK",
            "value": vals[0],
            "surviving_ids": [e.entry_id for e in surv],
            "surviving_versions": sorted({str(e.fields.get("version", "")) for e in surv if e.fields.get("version")}),
            "timezone": next((str(e.fields.get("timezone", "")) for e in surv if e.fields.get("timezone")), ""),
            "edges_used": used_edges,
        }
    return {
        "status": "CONFLICT",
        "reason": "INCOMPATIBLE_MAXIMA",
        "value": None,
        "values": vals,
        "surviving_ids": [e.entry_id for e in surv],
        "surviving_entries": [{"id": e.entry_id, "value": str(e.fields.get("value", "")), "version": str(e.fields.get("version", ""))} for e in surv],
        "edges_used": used_edges,
    }


def _resolve_joint_query(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    enable_joint = query.get("enable_joint_constraints")
    if enable_joint is None:
        enable_joint = (bank.frontmatter.get("joint_constraints_enabled", "true").lower() == "true")

    scope_id = str(query.get("scope_id", "GLOBAL"))
    completeness = str(query.get("candidate_completeness", "CLOSED")).upper()
    fa, fb = query["field_a"], query["field_b"]

    qa = {
        "claim_kind": fa.get("claim_kind", "THRESHOLD"),
        "target_object": fa["target_object"],
        "unit": fa.get("unit", "day"),
        "scope_id": scope_id,
        "conditions": query.get("conditions"),
        "enable_multihop": query.get("enable_multihop"),
    }
    qb = {
        "claim_kind": fb.get("claim_kind", "THRESHOLD"),
        "target_object": fb["target_object"],
        "unit": fb.get("unit", "day"),
        "scope_id": scope_id,
        "conditions": query.get("conditions"),
        "enable_multihop": query.get("enable_multihop"),
    }
    ra = _resolve_value_query(bank, qa)
    rb = _resolve_value_query(bank, qb)

    obj_a, obj_b = _norm_obj(fa["target_object"]), _norm_obj(fb["target_object"])
    couplings = []
    for jc in bank.joint_constraints:
        if str(jc.fields.get("scope", "GLOBAL")) != scope_id:
            continue
        keys = {_norm_obj(k.strip()) for k in str(jc.fields.get("target_keys", "")).split(",") if k.strip()}
        if {obj_a, obj_b}.issubset(keys):
            couplings.append(jc)

    if not enable_joint or not couplings:
        if ra["status"] == "RESOLVED" and rb["status"] == "RESOLVED":
            return {"status": "RESOLVED", "reason": "INDEPENDENT_RESOLVED", "value_a": ra["value"], "value_b": rb["value"], "coupled": bool(couplings)}
        st = "CONFLICT" if "CONFLICT" in (ra["status"], rb["status"]) else "UNKNOWN"
        return {"status": st, "reason": f"A={ra['reason']};B={rb['reason']}", "value_a": ra.get("value"), "value_b": rb.get("value"), "coupled": bool(couplings)}

    # Collect version->values map from surviving entries of A and B
    by_id = {e.entry_id: e for e in list(bank.facts) + list(bank.rules)}
    va_map: Dict[str, Set[str]] = defaultdict(set)
    vb_map: Dict[str, Set[str]] = defaultdict(set)
    for uid in ra.get("surviving_ids", []):
        e = by_id[uid]
        if e.fields.get("version"):
            va_map[str(e.fields["version"])].add(str(e.fields.get("value", "")))
    for uid in rb.get("surviving_ids", []):
        e = by_id[uid]
        if e.fields.get("version"):
            vb_map[str(e.fields["version"])].add(str(e.fields.get("value", "")))

    if not va_map or not vb_map:
        return {"status": "UNKNOWN", "reason": "MISSING_VERSION_FOR_JOINT_CHECK", "value_a": None, "value_b": None, "coupled": True}
    if completeness == "OPEN" and (len(va_map) > 1 or len(vb_map) > 1):
        return {"status": "UNKNOWN", "reason": "INCOMPLETE_CANDIDATE_SET", "value_a": None, "value_b": None, "coupled": True}

    common = sorted(set(va_map) & set(vb_map))
    if not common:
        return {"status": "CONFLICT", "reason": "JOINT_VERSION_INCONSISTENCY", "value_a": None, "value_b": None, "coupled": True}

    pairs = sorted({(x, y) for v in common for x in va_map[v] for y in vb_map[v]})
    if len(pairs) == 1:
        return {"status": "RESOLVED", "reason": "JOINT_VERSION_CONSISTENT", "value_a": pairs[0][0], "value_b": pairs[0][1], "joint_version": ",".join(common), "coupled": True}
    return {"status": "CONFLICT", "reason": "JOINT_AMBIGUOUS_VERSIONS", "value_a": None, "value_b": None, "coupled": True}


def _resolve_role_query(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    role = str(query["role"]).strip()
    obj = _norm_obj(str(query["target_object"]))
    direction = str(query["direction"]).upper()
    scope_id = str(query.get("scope_id", "GLOBAL"))
    q_conds = query.get("conditions")

    cands = [
        r for r in bank.rules
        if r.kind == "ROLE_ACTION"
        and r.fields.get("active", True) is not False
        and str(r.fields.get("scope", "GLOBAL")) in (scope_id, "GLOBAL")
        and str(r.fields.get("direction", "")).upper() == direction
        and _obj_matches(str(r.fields.get("object", "")), obj)
    ]
    if not cands:
        return {"status": "UNKNOWN", "reason": "NO_ROLE_RULE", "decision": "UNDECIDED"}

    active_mods: Set[str] = set()
    exclusive_roles: Set[str] = set()
    pending_missing = False

    for r in cands:
        c_state = _eval_condition(str(r.fields.get("condition", "")), str(r.fields.get("condition_mode", "NONE")), q_conds)
        if c_state == "UNSATISFIED":
            continue
        if c_state in ("MISSING", "CONTRADICTORY"):
            pending_missing = True
            continue
        subj = str(r.fields.get("subject", "")).strip()
        mod = str(r.fields.get("modality", "REQUIRED")).upper()
        if str(r.fields.get("exclusivity", "")) == "EXPLICIT_ONLY" and mod in ("REQUIRED", "PERMITTED", "ALLOWED"):
            exclusive_roles.add(subj.casefold())
        if subj.casefold() == role.casefold():
            active_mods.add(mod)

    if "FORBIDDEN" in active_mods and ({"REQUIRED", "PERMITTED", "ALLOWED"} & active_mods):
        return {"status": "CONFLICT", "reason": "ROLE_MODALITY_CONFLICT", "decision": "CONFLICT"}
    if "FORBIDDEN" in active_mods:
        return {"status": "RESOLVED", "reason": "EXPLICIT_FORBIDDEN", "decision": "FORBIDDEN"}
    if {"REQUIRED", "PERMITTED", "ALLOWED"} & active_mods:
        mod = "REQUIRED" if "REQUIRED" in active_mods else "PERMITTED"
        return {"status": "RESOLVED", "reason": "EXPLICIT_AUTHORIZED", "decision": mod}
    if exclusive_roles and role.casefold() not in exclusive_roles:
        return {"status": "RESOLVED", "reason": "EXCLUDED_BY_EXCLUSIVE_ROLE", "decision": "FORBIDDEN"}
    if pending_missing:
        return {"status": "UNKNOWN", "reason": "CONDITION_MISSING", "decision": "UNDECIDED"}
    return {"status": "UNKNOWN", "reason": "ROLE_NOT_AUTHORIZED_IN_BANK", "decision": "UNDECIDED"}


def _resolve_verbatim_query(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    needle = str(query["exact_text"])
    scope_id = query.get("scope_id")
    matches = [
        a for a in bank.anchors
        if (scope_id is None or str(a.fields.get("scope", "GLOBAL")) == str(scope_id))
        and str(a.fields.get("exact_text", "")) == needle
    ]
    if not matches:
        return {"status": "UNKNOWN", "reason": "EXACT_LITERAL_NOT_FOUND", "modality": None}
    mods = sorted({str(a.fields.get("modality", "REFERENCE")) for a in matches})
    if len(mods) > 1 and {"REQUIRED", "FORBIDDEN"}.issubset(set(mods)):
        return {"status": "CONFLICT", "reason": "VERBATIM_MODALITY_CONFLICT", "modality": None}
    # Verify exact SHA-256 integrity recorded in SKILL.md
    for m in matches:
        rec_sha = str(m.fields.get("exact_sha256", ""))
        if rec_sha and rec_sha != _sha256_text(str(m.fields.get("exact_text", ""))):
            return {"status": "CONFLICT", "reason": "VERBATIM_SHA256_MISMATCH", "modality": None}
    return {
        "status": "RESOLVED",
        "reason": "OK",
        "modality": mods[0],
        "exact_text": needle,
        "anchor_ids": [m.entry_id for m in matches],
        "verification_status": str(matches[0].fields.get("verification_status", "")),
    }


def _resolve_capability_query(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    """Query prose Normative Rules ONLY (strictly ignores Document Examples!)."""
    target_obj = _norm_obj(str(query["target_object"]))
    required_terms = [str(t).lower() for t in query.get("must_mention", [])]
    forbid_from_examples = bool(query.get("reject_if_only_example", True))

    matching_rules = [
        r for r in bank.rules
        if r.kind == "CAPABILITY_RULE"
        and (
            _obj_matches(str(r.fields.get("object", "")), target_obj)
            or _obj_matches(str(r.fields.get("subject", "")), target_obj)
            or target_obj in str(r.fields.get("excerpt", "")).lower()
        )
    ]
    for r in matching_rules:
        blob = (
            f"{r.fields.get('subject', '')} {r.fields.get('action', '')} "
            f"{r.fields.get('object', '')} {r.fields.get('value', '')} {r.fields.get('excerpt', '')}"
        ).lower()
        if all(t in blob for t in required_terms):
            return {
                "status": "RESOLVED",
                "reason": "OK",
                "modality": str(r.fields.get("modality", "PERMITTED")),
                "rule_id": r.entry_id,
                "doc_id": str(r.fields.get("doc_id", "")),
                "value": str(r.fields.get("value", "")),
            }

    if forbid_from_examples and required_terms:
        for ex in bank.examples:
            ex_blob = str(ex.fields.get("content", "")).lower()
            if all(t in ex_blob for t in required_terms):
                return {"status": "UNKNOWN", "reason": "PRESENT_ONLY_IN_NON_NORMATIVE_EXAMPLE", "modality": None}

    return {"status": "UNKNOWN", "reason": "CAPABILITY_RULE_NOT_FOUND", "modality": None}


def evaluate_query_on_parsed_bank(bank: ParsedSkillBank, query: Dict[str, Any]) -> Dict[str, Any]:
    if bank.parse_errors:
        return {"status": "BANK_ERROR", "reason": ";".join(bank.parse_errors)}
    qt = str(query["query_type"])
    if qt in ("claim_resolution", "threshold_check", "fact_resolution"):
        return _resolve_value_query(bank, query)
    if qt == "joint_decision":
        return _resolve_joint_query(bank, query)
    if qt == "role_authorization":
        return _resolve_role_query(bank, query)
    if qt == "verbatim_check":
        return _resolve_verbatim_query(bank, query)
    if qt == "capability_check":
        return _resolve_capability_query(bank, query)
    return {"status": "ERROR", "reason": f"UNSUPPORTED_QUERY_TYPE:{qt}"}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="R3.4 Independent Subprocess Disk Read-Back Verifier")
    ap.add_argument("--bank-dir", required=True, type=pathlib.Path)
    ap.add_argument("--queries-json", required=True, type=pathlib.Path)
    args = ap.parse_args(argv)

    bank = load_published_bank(args.bank_dir.resolve())
    queries = json.loads(args.queries_json.read_text(encoding="utf-8"))
    results = []
    for q in queries:
        res = evaluate_query_on_parsed_bank(bank, q)
        results.append({"query_id": q.get("query_id", ""), "query_type": q.get("query_type", ""), "result": res})

    payload = {
        "bank_dir": str(args.bank_dir.resolve()),
        "format_version": bank.frontmatter.get("format_version", ""),
        "parse_errors": bank.parse_errors,
        "entry_counts": {
            "source_docs": len(bank.source_docs),
            "facts": len(bank.facts),
            "rules": len(bank.rules),
            "anchors": len(bank.anchors),
            "precedence": len(bank.precedence),
            "joint_constraints": len(bank.joint_constraints),
            "examples": len(bank.examples),
            "unresolved": len(bank.unresolved),
        },
        "predictions": results,
    }
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
