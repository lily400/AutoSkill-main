"""R3.3 Structured Condition & Modality Evaluator (Fixes P0-04 and P0-05).

Preserves:
  1. Non-assertive modality detection (hypotheticals 'Suppose...' and interrogatives 'Does ...?').
  2. Positive guards ('if', 'only if', 'only when', 'when', 'provided that', 'assuming that')
     vs inverted guards ('unless', 'except when', 'except if').
  3. Comparison operators (<, <=, >, >=, ==, !=, =) and numeric operands + units.
  4. Ordered relational argument positions (Subject verb Object — swapping subject/object NEVER matches!).
  5. Subject/item mismatch rejection (e.g. fact about a different object cannot satisfy target condition).
  6. Logical conjunction ('and') vs disjunction ('or').
  7. Order-independent contradiction detection across all query condition keys.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Set, Tuple

from .normalize import normalize_condition, normalize_object, normalize_unit

GRAMMATICAL_STOPWORDS: Set[str] = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "that", "this", "these", "those",
    "there", "it", "its", "of", "with", "for", "on", "in", "at", "to", "by", "as",
    "only", "if", "when", "provided", "assuming", "then", "unless", "except",
}

NEGATION_WORDS: Set[str] = {"not", "no", "never", "without", "non", "absent", "lacks", "lacking", "missing"}

# Non-assertive modalities: hypotheticals & questions MUST NEVER activate an override!
RE_HYPOTHETICAL = re.compile(
    r"^\s*(?:suppose|imagine|assume|assuming|what\s+if|let\s+us\s+(?:suppose|assume)|consider\s+if|hypothetically)\b",
    re.I,
)
RE_INTERROGATIVE = re.compile(
    r"\?\s*$|^\s*(?:does|do|did|is|are|was|were|can|could|would|should|will|may|might)\s+(?:version|policy|rule|manual|this|that|artifact|v\d)",
    re.I,
)

# Leading & trailing conditional clauses (explicitly distinguishes IF vs UNLESS!)
RE_LEADING_IF = re.compile(
    r"(?:^|;\s*)(?:only\s+if|only\s+when|provided\s+that|assuming\s+that|when\s+and\s+only\s+when|if|when)\s+([^,;.\n]{3,90}?)(?:,|\s+then\b)",
    re.I,
)
RE_LEADING_UNLESS = re.compile(
    r"(?:^|;\s*)(?:unless|except\s+(?:when|if))\s+([^,;.\n]{3,90}?)(?:,|\s+then\b)",
    re.I,
)
RE_TRAILING_IF = re.compile(
    r"\b(?:only\s+if|only\s+when|provided\s+that|assuming\s+that|when\s+and\s+only\s+when|if|when)\s+([^.;?\n]{3,90}?)(?:[.;?\n]|$)",
    re.I,
)
RE_TRAILING_UNLESS = re.compile(
    r"\b(?:unless|except\s+(?:when|if))\s+([^.;?\n]{3,90}?)(?:[.;?\n]|$)",
    re.I,
)

# Comparison predicate: <lhs> <op> <num> [unit]
RE_COMPARISON = re.compile(
    r"^\s*([A-Za-z][A-Za-z0-9_\- ]{0,40}?)\s*(<=|>=|!=|==|<|>|=)\s*(-?\d+(?:\.\d+)?)\s*([A-Za-z%°]+)?\s*$",
    re.I,
)

# Ordered binary action predicate: <Subj> <Verb> <Obj> (e.g., 'PersonA authorizes PersonB')
RE_ORDERED_SVO = re.compile(
    r"^\s*([A-Za-z][A-Za-z0-9_\-]{1,30}(?:\s+[A-Za-z][A-Za-z0-9_\-]{1,25})?)\s+"
    r"(authorizes?|approves?|signs?\s+off\s+on|delegates?\s+to|overrides?|notifies?|certifies?|validates?|directs?|permits?|blocks?|rejects?|sends?\s+to|issues?\s+to)\s+"
    r"([A-Za-z][A-Za-z0-9_\-]{1,30}(?:\s+[A-Za-z][A-Za-z0-9_\-]{1,25})?)\s*$",
    re.I,
)

# Explicit '<subject> has/have/is/with <attribute>' split to prevent cross-item leakage!
RE_SUBJ_ATTR = re.compile(
    r"^\s*(?:the\s+|an?\s+)?([A-Za-z][A-Za-z0-9_\- ]{1,35}?)\s+(?:has|have|had|is|are|carries?|bears?|shows?)\s+(?:an?\s+|the\s+)?(.+?)\s*$",
    re.I,
)


def is_non_assertive_sentence(sent: str) -> bool:
    s = sent.strip()
    return bool(RE_HYPOTHETICAL.search(s) or RE_INTERROGATIVE.search(s))


def extract_condition_and_mode(sent: str) -> Tuple[Optional[str], str]:
    """Extract (normalized_condition, mode) where mode in {'NONE', 'IF', 'UNLESS'}."""
    for rx, mode in (
        (RE_LEADING_UNLESS, "UNLESS"),
        (RE_LEADING_IF, "IF"),
        (RE_TRAILING_UNLESS, "UNLESS"),
        (RE_TRAILING_IF, "IF"),
    ):
        m = rx.search(sent)
        if m:
            cond = normalize_condition(m.group(1))
            if cond:
                return cond, mode
    return None, "NONE"


def _toks(text: str, drop: Optional[Set[str]] = None) -> Set[str]:
    norm = re.sub(r"[^a-z0-9_\s]+", " ", text.lower())
    out = {t for t in norm.split() if t and t not in GRAMMATICAL_STOPWORDS}
    if drop:
        out -= drop
    return out


def _has_neg(text: str) -> bool:
    norm = re.sub(r"[^a-z0-9_\s]+", " ", text.lower())
    return any(t in NEGATION_WORDS for t in norm.split())


def _parse_comparison(text: str) -> Optional[Tuple[str, str, float, str]]:
    m = RE_COMPARISON.match(text.strip())
    if not m:
        return None
    lhs = normalize_object(m.group(1))
    op = "==" if m.group(2) == "=" else m.group(2)
    val = float(m.group(3))
    unit = normalize_unit(m.group(4)) if m.group(4) else ""
    return lhs, op, val, unit


def _compare_op_entailment(req: Tuple[str, str, float, str], fact: Tuple[str, str, float, str], fact_val: bool) -> str:
    """Check whether fact comparison entails or refutes required comparison."""
    rlhs, rop, rval, runit = req
    flhs, fop, fval, funit = fact
    if rlhs != flhs:
        return "MISSING"
    if runit and funit and runit != funit:
        return "MISSING"

    # Exact same operator & value
    if rop == fop and rval == fval:
        return "SATISFIED" if fact_val else "UNSATISFIED"

    if not fact_val:
        # Negated fact: only handle clean exact negation above; avoid over-inferring
        return "MISSING"

    # Sound interval entailment for positive facts:
    if rop == ">":
        if fop in (">", ">=", "==") and (fval > rval or (fop == ">" and fval >= rval)):
            return "SATISFIED"
        if fop in ("<", "<=", "==") and fval <= rval:
            return "UNSATISFIED"
    elif rop == ">=":
        if fop in (">", ">=", "==") and fval >= rval:
            return "SATISFIED"
        if fop == "<" and fval <= rval or (fop in ("<=", "==") and fval < rval):
            return "UNSATISFIED"
    elif rop == "<":
        if fop in ("<", "<=", "==") and (fval < rval or (fop == "<" and fval <= rval)):
            return "SATISFIED"
        if fop in (">", ">=", "==") and fval >= rval:
            return "UNSATISFIED"
    elif rop == "<=":
        if fop in ("<", "<=", "==") and fval <= rval:
            return "SATISFIED"
        if fop == ">" and fval >= rval or (fop in (">=", "==") and fval > rval):
            return "UNSATISFIED"
    elif rop == "==":
        if fop == "==" and fval != rval:
            return "UNSATISFIED"
        if fop == "!=" and fval == rval:
            return "UNSATISFIED"
        if fop == ">" and fval >= rval or fop == "<" and fval <= rval:
            return "UNSATISFIED"
    elif rop == "!=":
        if fop == "==" and fval == rval:
            return "UNSATISFIED"
        if fop == "==" and fval != rval:
            return "SATISFIED"
    return "MISSING"


def _parse_svo(text: str) -> Optional[Tuple[str, str, str]]:
    m = RE_ORDERED_SVO.match(text.strip())
    if not m:
        return None
    subj = re.sub(r"\s+", " ", m.group(1).strip().lower())
    verb = re.sub(r"\s+", " ", m.group(2).strip().lower()).rstrip("s")
    obj = re.sub(r"\s+", " ", m.group(3).strip().lower())
    return subj, verb, obj


def _extract_subject_and_attr(text: str) -> Tuple[Optional[str], str]:
    m = RE_SUBJ_ATTR.match(text.strip())
    if m:
        return normalize_object(m.group(1)), m.group(2).strip().lower()
    return None, text.strip().lower()


def _eval_atomic_clause(
    clause: str,
    query_conditions: Dict[str, bool],
    target_object: Optional[str] = None,
) -> str:
    """Evaluate one atomic condition clause over ALL query facts (order-independent!).

    Returns 'SATISFIED' | 'UNSATISFIED' | 'MISSING' | 'CONTRADICTORY'.
    """
    c_norm = normalize_condition(clause)
    if not c_norm:
        return "SATISFIED"

    # 1. Comparison operator predicate ('temperature > 40')
    req_cmp = _parse_comparison(c_norm)
    if req_cmp is not None:
        votes: Set[str] = set()
        for qk, qv in query_conditions.items():
            f_cmp = _parse_comparison(qk)
            if f_cmp is not None:
                v = _compare_op_entailment(req_cmp, f_cmp, bool(qv))
                if v in ("SATISFIED", "UNSATISFIED"):
                    votes.add(v)
        if len(votes) > 1:
            return "CONTRADICTORY"
        return next(iter(votes)) if votes else "MISSING"

    # 2. Ordered relational predicate ('PersonA authorizes PersonB')
    req_svo = _parse_svo(c_norm)
    if req_svo is not None:
        votes = set()
        for qk, qv in query_conditions.items():
            q_neg = _has_neg(qk)
            cleaned_qk = re.sub(r"\b(?:not|never|does\s+not|do\s+not)\b", " ", qk, flags=re.I)
            cleaned_qk = re.sub(r"\s+", " ", cleaned_qk).strip()
            f_svo = _parse_svo(cleaned_qk)
            if f_svo is not None and f_svo == req_svo:
                eff = (not bool(qv)) if q_neg else bool(qv)
                votes.add("SATISFIED" if eff else "UNSATISFIED")
        if len(votes) > 1:
            return "CONTRADICTORY"
        return next(iter(votes)) if votes else "MISSING"

    # 3. Attribute/predicate clause with strict subject-compatibility & order-independent contradiction checks
    req_subj, req_attr = _extract_subject_and_attr(c_norm)
    obj_toks = _toks(target_object) if target_object else set()
    req_subj_toks = _toks(req_subj) if req_subj else obj_toks
    req_attr_toks = _toks(req_attr, drop=obj_toks) or _toks(c_norm)

    votes = set()
    for qk, qv in query_conditions.items():
        qkn = normalize_condition(qk)
        if not qkn:
            continue

        # Reject disjunctive fact ('green or white') trying to satisfy conjunctive or atomic requirement!
        if re.search(r"\bor\b", qkn) and not re.search(r"\bor\b", c_norm):
            continue

        q_neg = _has_neg(qkn)
        q_subj, q_attr = _extract_subject_and_attr(qkn)

        # Subject mismatch guard: if the query fact explicitly names a DIFFERENT subject ('crate has a crimson tag')
        # whose tokens do NOT overlap with target_object / req_subj, it CANNOT satisfy a condition about target_object!
        if q_subj is not None:
            q_subj_toks = _toks(q_subj)
            allowed_subj_toks = req_subj_toks | obj_toks
            if allowed_subj_toks and q_subj_toks and not (q_subj_toks & allowed_subj_toks):
                continue

        q_attr_toks = _toks(q_attr, drop=obj_toks) - NEGATION_WORDS

        # Exact normalized match OR strict superset entailment on predicate tokens
        if qkn == c_norm or (req_attr_toks and req_attr_toks.issubset(q_attr_toks)):
            eff = (not bool(qv)) if q_neg else bool(qv)
            votes.add("SATISFIED" if eff else "UNSATISFIED")

    if len(votes) > 1:
        return "CONTRADICTORY"
    return next(iter(votes)) if votes else "MISSING"


def evaluate_condition_structured(
    edge_cond: Optional[str],
    query_conditions: Optional[Dict[str, bool]],
    *,
    condition_mode: str = "IF",
    target_object: Optional[str] = None,
) -> str:
    """Evaluate structured condition with IF/UNLESS mode and conjunction/disjunction support.

    Returns 'SATISFIED' | 'UNSATISFIED' | 'MISSING' | 'CONTRADICTORY'.
    """
    if not edge_cond or condition_mode == "NONE":
        return "SATISFIED"
    if not query_conditions:
        return "MISSING"

    ec_norm = normalize_condition(edge_cond)
    if not ec_norm:
        return "SATISFIED"

    # Handle explicit logical 'and' vs 'or' clauses cleanly
    if re.search(r"\band\b", ec_norm) and not re.search(r"\bor\b", ec_norm):
        parts = [p.strip() for p in re.split(r"\band\b", ec_norm) if p.strip()]
        # If the whole string directly matches a single atomic query key, allow exact check first
        whole_res = _eval_atomic_clause(ec_norm, query_conditions, target_object)
        if whole_res != "MISSING":
            raw_res = whole_res
        else:
            sub_res = [_eval_atomic_clause(p, query_conditions, target_object) for p in parts]
            if "CONTRADICTORY" in sub_res:
                raw_res = "CONTRADICTORY"
            elif "UNSATISFIED" in sub_res:
                raw_res = "UNSATISFIED"
            elif all(r == "SATISFIED" for r in sub_res):
                raw_res = "SATISFIED"
            else:
                raw_res = "MISSING"
    elif re.search(r"\bor\b", ec_norm) and not re.search(r"\band\b", ec_norm):
        parts = [p.strip() for p in re.split(r"\bor\b", ec_norm) if p.strip()]
        sub_res = [_eval_atomic_clause(p, query_conditions, target_object) for p in parts]
        if "CONTRADICTORY" in sub_res:
            raw_res = "CONTRADICTORY"
        elif "SATISFIED" in sub_res:
            raw_res = "SATISFIED"
        elif all(r == "UNSATISFIED" for r in sub_res):
            raw_res = "UNSATISFIED"
        else:
            raw_res = "MISSING"
    else:
        raw_res = _eval_atomic_clause(ec_norm, query_conditions, target_object)

    # Apply UNLESS inversion: 'X overrides Y unless C' activates ONLY when C is UNSATISFIED!
    if condition_mode == "UNLESS":
        if raw_res == "SATISFIED":
            return "UNSATISFIED"
        if raw_res == "UNSATISFIED":
            return "SATISFIED"
        return raw_res  # MISSING or CONTRADICTORY stays non-activating!
    return raw_res
