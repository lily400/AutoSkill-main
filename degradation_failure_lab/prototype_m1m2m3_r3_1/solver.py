"""R3.1 Validation-Matched Three-Method Solver (ZERO arm/task/source leakage).

ALL THREE METHODS share IDENTICAL:
  - Parsed R31BundleIR (round-tripped from rendered SKILL.md)
  - Scope, object, and event_scope filtering
  - Strict edge validation (denial polarity, conditional activation, self-loop detection,
    same-scope broken-endpoint check, empty-evidence check)

Pure algorithmic progression:
  1. 'local_direct'         : Scoped + Strict Validation + Direct 1-Hop Active Override.
  2. 'graph_multihop_cycle' : + TopologicalSorter cycle detection + explicit withdrawn-bridge transitivity.
  3. 'graph_plus_joint'     : + True Joint Constraint Solver (intersect candidate sets by version FIRST).
"""
from __future__ import annotations

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from typing import Any, Dict, List, Optional, Set, Tuple

from .extractor import normalize_condition, normalize_object
from .schema import PrecedenceEdge, R31BundleIR, ScopedClaim

METHODS = ("local_direct", "graph_multihop_cycle", "graph_plus_joint")


def _norm_unit(raw: str) -> str:
    u = str(raw).strip().lower()
    return u[:-1] if u in ("days", "hours", "minutes", "seconds", "percents") else u

CLAIM_KIND_TO_EDGE_KIND = {
    "THRESHOLD": "POLICY_OVERRIDE",
    "PERCENT_CAP": "POLICY_OVERRIDE",
    "ROLE_ACTION": "POLICY_OVERRIDE",
    "DATA_FIELD": "DATA_UPDATE",
    "EVENT_ENTRY": "LOG_STATUS_UPDATE",
    "DECISION_RECORD": "RECORD_SUPERSESSION",
}


def _match_ref(ref: str, claim: ScopedClaim) -> bool:
    r = ref.strip().casefold()
    if r == claim.uid.casefold():
        return True
    if claim.local_version and r == claim.local_version.casefold():
        return True
    art_norm = claim.artifact_id.casefold()
    if r == art_norm or r == art_norm.replace("artifact-", "artifact "):
        return True
    return False


def _evaluate_condition(edge_cond: Optional[str], query_conditions: Optional[Dict[str, bool]]) -> str:
    """Return 'SATISFIED' | 'UNSATISFIED' | 'MISSING'."""
    if not edge_cond:
        return "SATISFIED"
    if not query_conditions:
        return "MISSING"
    norm_q = {normalize_condition(k): v for k, v in query_conditions.items() if normalize_condition(k)}
    ec = normalize_condition(edge_cond)
    if ec in norm_q:
        return "SATISFIED" if norm_q[ec] else "UNSATISFIED"
    # Substring match for concise condition keys (e.g. 'red tag' matching 'the container has a red tag')
    for k, val in norm_q.items():
        if k and ec and (k in ec or ec in k):
            return "SATISFIED" if val else "UNSATISFIED"
    return "MISSING"


def _validate_and_build_edges(
    method: str,
    edge_kind: str,
    eff_scope: str,
    target_object: str,
    event_scope: Optional[str],
    scoped_all: List[ScopedClaim],
    scoped_active: List[ScopedClaim],
    scope_universe: List[ScopedClaim],
    all_edges: List[PrecedenceEdge],
    query_conditions: Optional[Dict[str, bool]],
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Set[str]], List[Dict[str, Any]]]:
    """Shared strict edge validation across ALL 3 methods (never confounds validation with graph!)."""
    active_ids = {c.uid for c in scoped_active}
    use_inactive_nodes = (method != "local_direct")
    relation: Dict[str, Set[str]] = {c.uid: set() for c in (scoped_all if use_inactive_nodes else scoped_active)}
    used: List[Dict[str, Any]] = []
    pending_missing_cond = False

    for e in all_edges:
        if e.edge_kind != edge_kind or not e.eligible:
            continue
        # 1. STRICT SCOPE ISOLATION FIRST! Edges in OTHER scopes (e.g. Q2 when querying Q1) are completely ignored!
        if e.scope_id != eff_scope and not (e.scope_id == "GLOBAL" and eff_scope == "GLOBAL"):
            continue
        # 2. Target object & event_scope isolation
        if e.target_object not in ("any", "data_packet", target_object):
            continue
        if event_scope is not None and e.event_scope is not None and e.event_scope != event_scope:
            continue

        # 3. Denial polarity -> NEVER produces an active override!
        if e.polarity == "DENIED":
            continue

        # 4. Self-loop check ('Version v1 overrides Version v1')
        if e.winner_ref.strip().casefold() == e.loser_ref.strip().casefold():
            # Only flag if this ref actually applies to our active claims
            if any(_match_ref(e.winner_ref, c) for c in scoped_active):
                return {"status": "CONFLICT", "reason": "SELF_LOOP_PRECEDENCE"}, relation, used
            continue

        # 5. Evidence presence check (shared across ALL 3 methods!)
        winners_all = [c.uid for c in scoped_all if _match_ref(e.winner_ref, c)]
        losers_all = [c.uid for c in scoped_all if _match_ref(e.loser_ref, c)]
        winners_act = [u for u in winners_all if u in active_ids]
        losers_act = [u for u in losers_all if u in active_ids]

        # Skip edges whose references don't touch our claims at all unless they are broken within THIS scope
        w_in_univ = any(_match_ref(e.winner_ref, c) for c in scope_universe)
        l_in_univ = any(_match_ref(e.loser_ref, c) for c in scope_universe)
        touches_active = bool(winners_act or losers_act)

        if not touches_active and not (winners_all and losers_all):
            continue

        if not e.evidence_quote.strip():
            return {"status": "UNKNOWN", "reason": "NO_PRIORITY_EVIDENCE"}, relation, used

        # Broken endpoint WITHIN eff_scope (preserves R3-11 where Q1 edge references nonexistent v2 in Q1!)
        # Note: placeholder 'prior@...' for single-package event_scope does NOT count as broken endpoint
        if not e.loser_ref.startswith("prior@") and (not w_in_univ or not l_in_univ):
            return {"status": "UNKNOWN", "reason": "UNVALIDATED_SCOPE_OR_ENDPOINT"}, relation, used

        if not winners_all or not losers_all:
            continue

        # 6. Conditional edge evaluation (SATISFIED / UNSATISFIED / MISSING)
        cond_state = _evaluate_condition(e.condition, query_conditions)
        if cond_state == "UNSATISFIED":
            continue
        if cond_state == "MISSING":
            pending_missing_cond = True
            continue

        # Add valid active edge
        w_nodes = winners_all if use_inactive_nodes else winners_act
        l_nodes = losers_all if use_inactive_nodes else losers_act
        for w in w_nodes:
            for l_u in l_nodes:
                if w == l_u:
                    return {"status": "CONFLICT", "reason": "SELF_LOOP_PRECEDENCE"}, relation, used
                relation.setdefault(l_u, set()).add(w)
                relation.setdefault(w, set())
                used.append({"edge_id": e.edge_id, "winner": w, "loser": l_u, "kind": e.edge_kind, "source": e.edge_source})

    if pending_missing_cond and not used:
        return {"status": "UNKNOWN", "reason": "CONDITION_UNSATISFIED_OR_MISSING"}, relation, used

    return None, relation, used


def _surviving_claims_for_key(
    method: str,
    claim_kind: str,
    all_claims_for_key: List[ScopedClaim],
    all_ir_claims: List[ScopedClaim],
    all_edges: List[PrecedenceEdge],
    scope_id: Optional[str],
    target_object: str,
    event_scope: Optional[str] = None,
    query_conditions: Optional[Dict[str, bool]] = None,
    allow_inactive_bridge: bool = True,
) -> Dict[str, Any]:
    """Resolve surviving claims for one key under the selected method (shared strict validation!)."""
    if not all_claims_for_key:
        return {"status": "UNKNOWN", "reason": "NO_EVIDENCE", "surviving_claims": [], "edges_used": []}

    distinct_scopes = sorted({c.scope_id for c in all_claims_for_key if c.active})
    if scope_id is None:
        if len(distinct_scopes) == 1:
            eff_scope = distinct_scopes[0]
        else:
            return {
                "status": "UNKNOWN", "reason": "SCOPE_REQUIRED",
                "scopes": distinct_scopes, "surviving_claims": [], "edges_used": [],
            }
    else:
        eff_scope = scope_id

    scoped_all = [c for c in all_claims_for_key if c.scope_id == eff_scope]
    if not scoped_all and eff_scope != "GLOBAL":
        scoped_all = [c for c in all_claims_for_key if c.scope_id == "GLOBAL"]
    if event_scope is not None:
        ev_f = [c for c in scoped_all if c.event_scope == event_scope]
        scoped_all = ev_f
    scoped_active = [c for c in scoped_all if c.active]
    if not scoped_active:
        return {"status": "UNKNOWN", "reason": "NO_EVIDENCE", "surviving_claims": [], "edges_used": []}

    scope_universe = [c for c in all_ir_claims if c.scope_id == eff_scope]
    if not scope_universe and eff_scope != "GLOBAL":
        scope_universe = [c for c in all_ir_claims if c.scope_id == "GLOBAL"]

    edge_kind = CLAIM_KIND_TO_EDGE_KIND.get(claim_kind, "POLICY_OVERRIDE")
    err, relation, used = _validate_and_build_edges(
        method, edge_kind, eff_scope, target_object, event_scope,
        scoped_all, scoped_active, scope_universe, all_edges, query_conditions,
    )
    if err is not None:
        return {**err, "surviving_claims": [], "edges_used": used}

    active_by_uid = {c.uid: c for c in scoped_active}

    # --- Method 1: local_direct (direct 1-hop active elimination; NO cycle detector, NO withdrawn-bridge transitivity) ---
    if method == "local_direct":
        surv_uids = sorted(u for u in active_by_uid if not relation.get(u))
        if not surv_uids:
            return {"status": "UNKNOWN", "reason": "NO_SURVIVING_CLAIM", "surviving_claims": [], "edges_used": used}
        surv_claims = [active_by_uid[u] for u in surv_uids]
        vals = sorted({c.value for c in surv_claims})
        if len(vals) == 1:
            return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving_claims": surv_claims, "edges_used": used}
        return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "values": vals, "surviving_claims": surv_claims, "edges_used": used}

    # --- Methods 2 & 3: graph_multihop_cycle / graph_plus_joint ---
    try:
        tuple(TopologicalSorter({u: sorted(relation.get(u, set())) for u in sorted(relation)}).static_order())
    except CycleError as cyc:
        return {"status": "CONFLICT", "reason": "PRIORITY_CYCLE", "cycle": list(cyc.args[1]), "surviving_claims": [], "edges_used": used}

    # Transitive dominance: bridge through withdrawn/inactive intermediates ONLY for POLICY_OVERRIDE when enabled
    can_bridge = allow_inactive_bridge and (edge_kind == "POLICY_OVERRIDE")

    def dominated_by_active(u: str) -> bool:
        vis: Set[str] = set()
        stack = list(relation.get(u, set()))
        while stack:
            cur = stack.pop()
            if cur in vis:
                continue
            vis.add(cur)
            if cur in active_by_uid:
                return True
            if can_bridge:
                stack.extend(relation.get(cur, set()))
        return False

    surv_uids = [u for u in sorted(active_by_uid) if not dominated_by_active(u)]
    if not surv_uids:
        return {"status": "UNKNOWN", "reason": "NO_SURVIVING_CLAIM", "surviving_claims": [], "edges_used": used}
    surv_claims = [active_by_uid[u] for u in surv_uids]
    vals = sorted({c.value for c in surv_claims})
    if len(vals) == 1:
        return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving_claims": surv_claims, "edges_used": used}
    return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "values": vals, "surviving_claims": surv_claims, "edges_used": used}


def _resolve_joint_decision(
    method: str,
    ir: R31BundleIR,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    """Joint decision solver comparing:
      - local_direct / graph_multihop_cycle: independent per-field resolution (NO joint coupling solver)
      - graph_plus_joint: TRUE joint constraint solver (joins surviving per-version candidate sets FIRST!)
    """
    scope_id = query.get("scope_id")
    completeness = str(query.get("candidate_completeness", "CLOSED")).upper()  # CLOSED | OPEN
    q_conds = query.get("conditions")

    obj_a = normalize_object(str(query["field_a"]["target_object"]))
    unit_a = str(query["field_a"].get("unit", "day")).lower().rstrip("s")
    kind_a = str(query["field_a"].get("claim_kind", "THRESHOLD"))

    obj_b = normalize_object(str(query["field_b"]["target_object"]))
    unit_b = str(query["field_b"].get("unit", "day")).lower().rstrip("s")
    kind_b = str(query["field_b"].get("claim_kind", "THRESHOLD"))

    claims_a = [c for c in ir.claims if c.claim_kind == kind_a and c.target_object == obj_a and c.unit == unit_a]
    claims_b = [c for c in ir.claims if c.claim_kind == kind_b and c.target_object == obj_b and c.unit == unit_b]

    res_a = _surviving_claims_for_key(method, kind_a, claims_a, ir.claims, ir.precedence_edges, scope_id, obj_a, None, q_conds)
    res_b = _surviving_claims_for_key(method, kind_b, claims_b, ir.claims, ir.precedence_edges, scope_id, obj_b, None, q_conds)

    eff_scope = scope_id or "GLOBAL"
    couplings = [
        jc for jc in ir.joint_couplings
        if jc.scope_id == eff_scope and {obj_a, obj_b}.issubset({normalize_object(k) for k in jc.target_keys})
    ]

    # Without joint solver OR when no coupling edge binds A and B -> independent resolution
    if method != "graph_plus_joint" or not couplings:
        if res_a["status"] != "RESOLVED" or res_b["status"] != "RESOLVED":
            st = "CONFLICT" if "CONFLICT" in (res_a["status"], res_b["status"]) else "UNKNOWN"
            return {
                "status": st, "reason": f"A={res_a['reason']};B={res_b['reason']}",
                "value_a": res_a.get("value"), "value_b": res_b.get("value"),
                "joint_version": None, "coupled": bool(couplings),
            }
        return {
            "status": "RESOLVED", "reason": "INDEPENDENT_RESOLVED",
            "value_a": res_a["value"], "value_b": res_b["value"],
            "joint_version": None, "coupled": bool(couplings),
        }

    # --- True Joint Constraint Solver (graph_plus_joint WITH active JointCouplingEdge) ---
    # Hard failures (cycles, unknown conditions, missing evidence) still propagate immediately
    for tag, r in (("A", res_a), ("B", res_b)):
        if r["status"] == "UNKNOWN" or r["reason"] in ("PRIORITY_CYCLE", "SELF_LOOP_PRECEDENCE"):
            return {
                "status": r["status"], "reason": f"{tag}={r['reason']}",
                "value_a": None, "value_b": None, "joint_version": None, "coupled": True,
            }

    surv_a: List[ScopedClaim] = res_a["surviving_claims"]
    surv_b: List[ScopedClaim] = res_b["surviving_claims"]

    by_ver_a: Dict[str, Set[str]] = defaultdict(set)
    by_ver_b: Dict[str, Set[str]] = defaultdict(set)
    for c in surv_a:
        if c.local_version:
            by_ver_a[c.local_version].add(c.value)
    for c in surv_b:
        if c.local_version:
            by_ver_b[c.local_version].add(c.value)

    if not by_ver_a or not by_ver_b:
        return {"status": "UNKNOWN", "reason": "MISSING_VERSION_FOR_JOINT_CHECK", "value_a": None, "value_b": None, "joint_version": None, "coupled": True}

    # Under OPEN (incomplete) candidate set: do NOT back-infer unique version from missing versions!
    if completeness == "OPEN" and (len(by_ver_a) > 1 or len(by_ver_b) > 1):
        return {"status": "UNKNOWN", "reason": "INCOMPLETE_CANDIDATE_SET", "value_a": None, "value_b": None, "joint_version": None, "coupled": True}

    common_vers = sorted(set(by_ver_a) & set(by_ver_b))
    if not common_vers:
        return {
            "status": "CONFLICT",
            "reason": f"JOINT_VERSION_INCONSISTENCY:A={sorted(by_ver_a)},B={sorted(by_ver_b)}",
            "value_a": None, "value_b": None, "joint_version": None, "coupled": True,
        }

    compatible_pairs = sorted({
        (va, vb, v)
        for v in common_vers
        for va in by_ver_a[v]
        for vb in by_ver_b[v]
    })
    distinct_val_pairs = sorted({(va, vb) for va, vb, _ in compatible_pairs})
    if len(distinct_val_pairs) == 1:
        va, vb = distinct_val_pairs[0]
        jvers = sorted({v for _, _, v in compatible_pairs})
        was_inferred = (res_a["status"] != "RESOLVED" or res_b["status"] != "RESOLVED")
        return {
            "status": "RESOLVED",
            "reason": "JOINT_VERSION_INFERRED_UNIQUE" if was_inferred else "JOINT_VERSION_CONSISTENT",
            "value_a": va, "value_b": vb,
            "joint_version": jvers[0] if len(jvers) == 1 else ",".join(jvers),
            "coupled": True,
            "inferred_beyond_independent": was_inferred,
        }

    return {
        "status": "CONFLICT",
        "reason": f"JOINT_AMBIGUOUS_VERSIONS:{common_vers}",
        "value_a": None, "value_b": None, "joint_version": None, "coupled": True,
    }


def _resolve_package_selection(
    method: str,
    ir: R31BundleIR,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    """Strictly scope- & object-isolated package selection (fixes other_scope_status!)."""
    scope_id = query.get("scope_id")
    eff_scope = scope_id or "GLOBAL"
    target_obj = query.get("target_object")
    t_norm = normalize_object(target_obj) if target_obj else None

    # 1. Scoped provider role lookup
    prov_claims = [c for c in ir.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.active]
    sc_prov = [c for c in prov_claims if c.scope_id == eff_scope]
    if not sc_prov and eff_scope != "GLOBAL":
        sc_prov = [c for c in prov_claims if c.scope_id == "GLOBAL"]
    if t_norm:
        sc_prov = [c for c in sc_prov if c.target_object == t_norm]
    elif len({c.target_object for c in sc_prov if c.polarity != "FORBIDDEN"}) >= 2:
        return {"status": "UNKNOWN", "reason": "TARGET_OBJECT_REQUIRED", "source_package_id": None}

    pos_roles = sorted({c.value for c in sc_prov if c.polarity != "FORBIDDEN"})
    forb_roles = {c.value for c in sc_prov if c.polarity == "FORBIDDEN"}
    if len(pos_roles) >= 2:
        return {"status": "CONFLICT", "reason": "COMPETING_EXCLUSIVE_ISSUERS", "source_package_id": None}
    provider = pos_roles[0] if pos_roles else None
    excl_req = any(c.exclusivity == "EXPLICIT_ONLY" for c in sc_prov if c.polarity != "FORBIDDEN")

    # 2. STRICTLY SCOPED status policy lookup (Q2's 'reject draft' NEVER pollutes Q1!)
    st_all = [c for c in ir.claims if c.claim_kind == "STATUS_POLICY" and c.active]
    sc_st = [c for c in st_all if c.scope_id == eff_scope]
    if not sc_st and eff_scope != "GLOBAL":
        sc_st = [c for c in st_all if c.scope_id == "GLOBAL"]

    excl_st = {c.value for c in sc_st if c.polarity == "EXCLUDED"}
    allow_st = {c.value for c in sc_st if c.polarity == "ALLOWED"}
    conf_st = excl_st & allow_st
    excl_st = excl_st - conf_st

    packages = list(query.get("decision_packages", []))
    for pkg in packages:
        st = str(pkg.get("status", "")).strip().lower()
        if st in conf_st:
            return {"status": "CONFLICT", "reason": f"STATUS_POLICY_CONFLICT:{st}", "source_package_id": None}

    def is_elig(pkg: Dict[str, Any]) -> bool:
        st = str(pkg.get("status", "")).strip().lower()
        if st in excl_st:
            return False
        srole = str(pkg.get("source_role", "")).strip()
        if srole in forb_roles:
            return False
        if excl_req and provider is not None and srole != provider:
            return False
        votes = pkg.get("votes")
        if votes is not None and ("side_left" not in votes or "side_right" not in votes):
            return False
        return True

    eligible = [p for p in packages if is_elig(p)]
    elig_ids = {p["package_id"] for p in eligible}

    if method != "local_direct":
        sup_g = {p["package_id"]: set() for p in eligible}
        for p in eligible:
            if p.get("supersedes") in elig_ids:
                sup_g[p["supersedes"]].add(p["package_id"])
        try:
            tuple(TopologicalSorter({u: sorted(sup_g[u]) for u in sorted(sup_g)}).static_order())
        except CycleError:
            return {"status": "CONFLICT", "reason": "RECORD_SUPERSESSION_CYCLE", "source_package_id": None}

    superseded = {p.get("supersedes") for p in eligible if p.get("supersedes")}
    remaining = [p for p in eligible if p["package_id"] not in superseded]
    sel = remaining[-1]["package_id"] if remaining else None
    return {"status": "RESOLVED", "reason": "OK" if sel else "NO_ELIGIBLE_PACKAGE", "source_package_id": sel}


def execute_r31_query(
    artifact: R31BundleIR,
    query: Dict[str, Any],
    method: str = "graph_plus_joint",
) -> Dict[str, Any]:
    """Arm-blind execution strictly over rendered-and-parsed R31BundleIR."""
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    if not artifact.consumable:
        return {"status": "NOT_CONSUMABLE", "reason": artifact.non_consumable_reason or "UNSTRUCTURED_PROSE"}

    qtype = query["query_type"]
    if qtype in ("threshold_check", "claim_resolution"):
        ckind = str(query.get("claim_kind", "THRESHOLD"))
        target_obj = normalize_object(str(query["target_object"]))
        unit = _norm_unit(query.get("unit", "day" if ckind == "THRESHOLD" else "none"))
        scope_id = query.get("scope_id")
        event_scope = normalize_object(query["event_scope"]) if query.get("event_scope") else None
        q_conds = query.get("conditions")
        allow_bridge = bool(query.get("allow_inactive_bridge", True))

        matching = [
            c for c in artifact.claims
            if c.claim_kind == ckind and c.target_object == target_obj and (unit == "any" or c.unit == unit)
        ]
        res = _surviving_claims_for_key(
            method, ckind, matching, artifact.claims, artifact.precedence_edges,
            scope_id, target_obj, event_scope, q_conds, allow_bridge,
        )
        out = {
            "status": res["status"],
            "reason": res["reason"],
            "value": res.get("value"),
            "surviving_uids": [c.uid for c in res.get("surviving_claims", [])],
            "edges_used": res.get("edges_used", []),
        }
        if ckind in ("THRESHOLD", "PERCENT_CAP") and res.get("value") is not None:
            out["limit"] = float(res["value"])
        return out

    if qtype == "joint_decision":
        return _resolve_joint_decision(method, artifact, query)

    if qtype == "package_selection":
        return _resolve_package_selection(method, artifact, query)

    raise ValueError(f"Unsupported query_type: {qtype}")
