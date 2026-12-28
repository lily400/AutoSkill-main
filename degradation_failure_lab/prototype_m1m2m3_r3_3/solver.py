"""R3.3 Unified Validation-Matched Three-Method Solver with Three-Layer Public Contract Separation.

Fixes P0-04, P0-05, P0-06:
  1. Evaluates edge conditions BEFORE applying ANY edge (including cross-field DRAFT_INVALIDATION!).
  2. Uses condition_eval.evaluate_condition_structured (IF vs UNLESS, operator/SVO/subject/contradiction checks).
  3. Cleanly separates Layer 1 (Source Facts), Layer 2 (PublicContractSpec via R3 contract_parser),
     and Layer 3 (Runtime objects & RUNTIME_RECORD_SUPERSEDE distinct from document PrecedenceEdge).
  4. In package_selection:
       - Qualification FIRST (role exclusivity + object/scope-isolated statuses + vote completeness),
       - Runtime supersedes ONLY among eligible packages,
       - Order-independent tie ambiguity detection when 2+ unrelated eligible packages remain,
       - Supports explicit target_object OR automatic target_object inference (reported explicitly!).
"""
from __future__ import annotations

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
from typing import Any, Dict, List, Optional, Set, Tuple

from .condition_eval import evaluate_condition_structured
from .contract_bridge import infer_package_target_object, parse_public_contract_r33
from .normalize import (
    compare_event_identities,
    normalize_object,
    normalize_unit,
    object_matches,
    parse_identity_map,
)
from .schema import PrecedenceEdge, PublicContractSpec, R33BundleIR, ScopedClaim

METHODS = ("local_direct", "graph_multihop_cycle", "graph_plus_joint")

CLAIM_KIND_TO_EDGE_KINDS: Dict[str, Set[str]] = {
    "THRESHOLD": {"POLICY_OVERRIDE"},
    "PERCENT_CAP": {"POLICY_OVERRIDE"},
    "ROLE_ACTION": {"POLICY_OVERRIDE"},
    "DATA_FIELD": {"DATA_UPDATE", "TABLE_OVERRIDE", "DRAFT_INVALIDATION"},
    "TABLE_VALUE": {"TABLE_OVERRIDE", "DATA_UPDATE"},
    "EVENT_ENTRY": {"LOG_STATUS_UPDATE"},
    "DECISION_RECORD": {"RECORD_SUPERSESSION"},
    "POLICY_RULE": {"POLICY_EXCEPTION_OVERRIDE", "POLICY_OVERRIDE"},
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


def _validate_and_build_edges(
    method: str,
    allowed_edge_kinds: Set[str],
    eff_scope: str,
    target_object: str,
    event_scope: Optional[str],
    event_identity: Optional[str],
    scoped_all: List[ScopedClaim],
    scoped_active: List[ScopedClaim],
    scope_universe: List[ScopedClaim],
    all_edges: List[PrecedenceEdge],
    query_conditions: Optional[Dict[str, bool]],
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Set[str]], List[Dict[str, Any]]]:
    active_ids = {c.uid for c in scoped_active}
    use_inactive_nodes = (method != "local_direct")
    relation: Dict[str, Set[str]] = {c.uid: set() for c in (scoped_all if use_inactive_nodes else scoped_active)}
    used: List[Dict[str, Any]] = []
    pending_missing_cond = False
    pending_contradictory_cond = False

    for e in all_edges:
        if e.edge_kind not in allowed_edge_kinds or not e.eligible:
            continue
        if e.scope_id != eff_scope and not (e.scope_id == "GLOBAL" and eff_scope == "GLOBAL"):
            continue
        if e.target_object not in ("any", "data_packet") and not object_matches(e.target_object, target_object):
            continue
        if event_scope is not None and e.event_scope is not None and e.event_scope != event_scope:
            continue
        if event_identity is not None and e.event_identity is not None:
            if compare_event_identities(event_identity, e.event_identity) != "MATCH":
                continue
        if e.polarity == "DENIED":
            continue

        # Self-loop check
        if e.winner_ref.strip().casefold() == e.loser_ref.strip().casefold():
            if any(_match_ref(e.winner_ref, c) for c in scoped_active):
                return {"status": "CONFLICT", "reason": "SELF_LOOP_PRECEDENCE"}, relation, used
            continue

        winners_all = [c.uid for c in scoped_all if _match_ref(e.winner_ref, c)]
        losers_all = [c.uid for c in scoped_all if _match_ref(e.loser_ref, c)]
        winners_act = [u for u in winners_all if u in active_ids]
        losers_act = [u for u in losers_all if u in active_ids]

        w_in_univ = any(_match_ref(e.winner_ref, c) for c in scope_universe)
        l_in_univ = any(_match_ref(e.loser_ref, c) for c in scope_universe)
        touches_active = bool(winners_act or losers_act)

        if not touches_active and not (winners_all and losers_all):
            continue

        if not e.evidence_quote.strip():
            return {"status": "UNKNOWN", "reason": "NO_PRIORITY_EVIDENCE"}, relation, used

        if not e.loser_ref.startswith("prior@") and (not w_in_univ or not l_in_univ):
            return {"status": "UNKNOWN", "reason": "UNVALIDATED_SCOPE_OR_ENDPOINT"}, relation, used

        # ALWAYS evaluate edge condition BEFORE inserting ANY edge (including cross-field DRAFT_INVALIDATION!)
        cond_mode = e.condition_mode if e.condition else "NONE"
        if e.condition and cond_mode == "NONE":
            cond_mode = "IF"
        cond_state = evaluate_condition_structured(
            e.condition, query_conditions, condition_mode=cond_mode, target_object=target_object
        )
        if cond_state == "CONTRADICTORY":
            pending_contradictory_cond = True
            continue
        if cond_state == "UNSATISFIED":
            continue
        if cond_state == "MISSING":
            pending_missing_cond = True
            continue

        # Now apply valid, condition-satisfied edge!
        if not winners_all or not losers_all:
            if e.edge_kind == "DRAFT_INVALIDATION" and losers_act and w_in_univ:
                w_univ_uids = [c.uid for c in scope_universe if _match_ref(e.winner_ref, c)]
                for w_u in w_univ_uids:
                    for l_u in losers_act:
                        if w_u != l_u:
                            relation.setdefault(l_u, set()).add(w_u)
                            relation.setdefault(w_u, set())
                            used.append({
                                "edge_id": e.edge_id, "winner": w_u, "loser": l_u,
                                "kind": e.edge_kind, "source": e.edge_source,
                                "uncertainty": e.uncertainty,
                            })
            continue

        if e.edge_kind == "RECORD_SUPERSESSION":
            by_uid = {c.uid: c for c in scoped_all}
            valid_pairs: List[Tuple[str, str]] = []
            for w in (winners_all if use_inactive_nodes else winners_act):
                for l_u in (losers_all if use_inactive_nodes else losers_act):
                    if compare_event_identities(by_uid[w].event_identity, by_uid[l_u].event_identity) == "MATCH":
                        valid_pairs.append((w, l_u))
            if not valid_pairs:
                continue
        else:
            w_nodes = winners_all if use_inactive_nodes else winners_act
            l_nodes = losers_all if use_inactive_nodes else losers_act
            valid_pairs = [(w, l_u) for w in w_nodes for l_u in l_nodes]

        for w, l_u in valid_pairs:
            if w == l_u:
                return {"status": "CONFLICT", "reason": "SELF_LOOP_PRECEDENCE"}, relation, used
            relation.setdefault(l_u, set()).add(w)
            relation.setdefault(w, set())
            used.append({
                "edge_id": e.edge_id, "winner": w, "loser": l_u,
                "kind": e.edge_kind, "source": e.edge_source,
                "uncertainty": e.uncertainty,
            })

    if pending_contradictory_cond and not used:
        return {"status": "UNKNOWN", "reason": "CONDITION_CONTRADICTORY"}, relation, used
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
    event_identity: Optional[str] = None,
    query_conditions: Optional[Dict[str, bool]] = None,
    allow_inactive_bridge: bool = True,
) -> Dict[str, Any]:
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
        scoped_all = [c for c in scoped_all if c.event_scope == event_scope]
    if event_identity is not None:
        q_map = parse_identity_map(event_identity)
        scoped_all = [c for c in scoped_all if all(parse_identity_map(c.event_identity).get(k) == v for k, v in q_map.items())]

    scoped_active = [c for c in scoped_all if c.active]
    if not scoped_active:
        return {"status": "UNKNOWN", "reason": "NO_EVIDENCE", "surviving_claims": [], "edges_used": []}

    if claim_kind == "DECISION_RECORD" and event_identity is None and len(scoped_active) > 1:
        distinct_ids = sorted({c.event_identity or "" for c in scoped_active})
        if len(distinct_ids) > 1:
            for i in range(len(distinct_ids)):
                for j in range(i + 1, len(distinct_ids)):
                    if compare_event_identities(distinct_ids[i], distinct_ids[j]) in ("MISMATCH", "INSUFFICIENT"):
                        return {
                            "status": "UNKNOWN", "reason": "INSUFFICIENT_EVENT_IDENTITY",
                            "distinct_events": distinct_ids, "surviving_claims": [], "edges_used": [],
                        }

    scope_universe = [c for c in all_ir_claims if c.scope_id == eff_scope]
    if not scope_universe and eff_scope != "GLOBAL":
        scope_universe = [c for c in all_ir_claims if c.scope_id == "GLOBAL"]

    allowed_edge_kinds = CLAIM_KIND_TO_EDGE_KINDS.get(claim_kind, {"POLICY_OVERRIDE"})
    err, relation, used = _validate_and_build_edges(
        method, allowed_edge_kinds, eff_scope, target_object, event_scope, event_identity,
        scoped_all, scoped_active, scope_universe, all_edges, query_conditions,
    )
    if err is not None:
        return {**err, "surviving_claims": [], "edges_used": used}

    active_by_uid = {c.uid: c for c in scoped_active}

    if method == "local_direct":
        surv_uids = sorted(u for u in active_by_uid if not relation.get(u))
        if not surv_uids:
            has_missing = any(u.get("uncertainty") == "MISSING_FIELDS" for u in used)
            return {
                "status": "UNKNOWN",
                "reason": "DRAFT_INVALIDATED_MISSING_FIELDS" if has_missing else "NO_SURVIVING_CLAIM",
                "surviving_claims": [], "edges_used": used,
            }
        surv_claims = [active_by_uid[u] for u in surv_uids]
        vals = sorted({c.value for c in surv_claims})
        if len(vals) == 1:
            return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving_claims": surv_claims, "edges_used": used}
        return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "values": vals, "surviving_claims": surv_claims, "edges_used": used}

    try:
        tuple(TopologicalSorter({u: sorted(relation.get(u, set())) for u in sorted(relation)}).static_order())
    except CycleError as cyc:
        return {"status": "CONFLICT", "reason": "PRIORITY_CYCLE", "cycle": list(cyc.args[1]), "surviving_claims": [], "edges_used": used}

    can_bridge = allow_inactive_bridge and ("POLICY_OVERRIDE" in allowed_edge_kinds)
    inval_winners = {u["winner"] for u in used if u.get("kind") == "DRAFT_INVALIDATION"}

    def dominated_by_active(u: str) -> bool:
        vis: Set[str] = set()
        stack = list(relation.get(u, set()))
        while stack:
            cur = stack.pop()
            if cur in vis:
                continue
            vis.add(cur)
            if cur in active_by_uid or cur in inval_winners:
                return True
            if can_bridge:
                stack.extend(relation.get(cur, set()))
        return False

    surv_uids = [u for u in sorted(active_by_uid) if not dominated_by_active(u)]
    if not surv_uids:
        has_missing = any(u.get("uncertainty") == "MISSING_FIELDS" for u in used)
        return {
            "status": "UNKNOWN",
            "reason": "DRAFT_INVALIDATED_MISSING_FIELDS" if has_missing else "NO_SURVIVING_CLAIM",
            "surviving_claims": [], "edges_used": used,
        }
    surv_claims = [active_by_uid[u] for u in surv_uids]
    vals = sorted({c.value for c in surv_claims})
    if len(vals) == 1:
        return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving_claims": surv_claims, "edges_used": used}
    return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "values": vals, "surviving_claims": surv_claims, "edges_used": used}


def _resolve_joint_decision(method: str, ir: R33BundleIR, query: Dict[str, Any]) -> Dict[str, Any]:
    scope_id = query.get("scope_id")
    completeness = str(query.get("candidate_completeness", "CLOSED")).upper()
    q_conds = query.get("conditions")

    obj_a = normalize_object(str(query["field_a"]["target_object"]))
    unit_a = normalize_unit(query["field_a"].get("unit", "day"))
    kind_a = str(query["field_a"].get("claim_kind", "THRESHOLD"))

    obj_b = normalize_object(str(query["field_b"]["target_object"]))
    unit_b = normalize_unit(query["field_b"].get("unit", "day"))
    kind_b = str(query["field_b"].get("claim_kind", "THRESHOLD"))

    claims_a = [c for c in ir.claims if c.claim_kind == kind_a and c.target_object == obj_a and c.unit == unit_a]
    claims_b = [c for c in ir.claims if c.claim_kind == kind_b and c.target_object == obj_b and c.unit == unit_b]

    res_a = _surviving_claims_for_key(method, kind_a, claims_a, ir.claims, ir.precedence_edges, scope_id, obj_a, None, None, q_conds)
    res_b = _surviving_claims_for_key(method, kind_b, claims_b, ir.claims, ir.precedence_edges, scope_id, obj_b, None, None, q_conds)

    eff_scope = scope_id or "GLOBAL"
    couplings = [
        jc for jc in ir.joint_couplings
        if jc.scope_id == eff_scope and {obj_a, obj_b}.issubset({normalize_object(k) for k in jc.target_keys})
    ]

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
    if completeness == "OPEN" and (len(by_ver_a) > 1 or len(by_ver_b) > 1):
        return {"status": "UNKNOWN", "reason": "INCOMPLETE_CANDIDATE_SET", "value_a": None, "value_b": None, "joint_version": None, "coupled": True}

    common_vers = sorted(set(by_ver_a) & set(by_ver_b))
    if not common_vers:
        return {
            "status": "CONFLICT",
            "reason": f"JOINT_VERSION_INCONSISTENCY:A={sorted(by_ver_a)},B={sorted(by_ver_b)}",
            "value_a": None, "value_b": None, "joint_version": None, "coupled": True,
        }

    compatible_pairs = sorted({(va, vb, v) for v in common_vers for va in by_ver_a[v] for vb in by_ver_b[v]})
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
            "coupled": True, "inferred_beyond_independent": was_inferred,
        }
    return {
        "status": "CONFLICT", "reason": f"JOINT_AMBIGUOUS_VERSIONS:{common_vers}",
        "value_a": None, "value_b": None, "joint_version": None, "coupled": True,
    }


def _resolve_package_selection(
    method: str,
    ir: R33BundleIR,
    query: Dict[str, Any],
    public_contract: Optional[PublicContractSpec] = None,
) -> Dict[str, Any]:
    """Three-layer package selection: Source Facts + Public Contract Constraints + Runtime Packages.

    Strictly separates document-level PrecedenceEdge from runtime record 'supersedes' links!
    """
    scope_id = query.get("scope_id")
    eff_scope = scope_id or "GLOBAL"

    # Optional explicit vs automatic target_object resolution (tracked transparently!)
    raw_target = query.get("target_object")
    if raw_target:
        t_norm = normalize_object(str(raw_target))
        target_source = "EXPLICIT"
    else:
        t_norm, auto_reason = infer_package_target_object(ir.claims, eff_scope)
        target_source = f"AUTO:{auto_reason}"
        if t_norm is None and auto_reason == "AMBIGUOUS_MULTIPLE_PROVIDER_OBJECTS":
            return {
                "status": "UNKNOWN", "reason": "TARGET_OBJECT_REQUIRED",
                "source_package_id": None, "target_object_source": target_source,
                "runtime_supersedes_used": [], "document_edges_used": [],
            }

    # Layer 1: Upstream source provider role facts
    prov_claims = [c for c in ir.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == "provider" and c.active]
    sc_prov = [c for c in prov_claims if c.scope_id == eff_scope]
    if not sc_prov and eff_scope != "GLOBAL":
        sc_prov = [c for c in prov_claims if c.scope_id == "GLOBAL"]
    if t_norm:
        sc_prov = [c for c in sc_prov if object_matches(c.target_object, t_norm)]

    pos_roles = sorted({c.value for c in sc_prov if c.polarity != "FORBIDDEN"})
    forb_roles = {c.value for c in sc_prov if c.polarity == "FORBIDDEN"}
    if len(pos_roles) >= 2:
        return {
            "status": "CONFLICT", "reason": "COMPETING_EXCLUSIVE_ISSUERS",
            "source_package_id": None, "target_object_source": target_source,
            "runtime_supersedes_used": [], "document_edges_used": [],
        }
    provider = pos_roles[0] if pos_roles else None

    # Layer 1 + Layer 2: Role exclusivity (source OR public contract, provenance kept separate!)
    src_excl_req = any(c.exclusivity == "EXPLICIT_ONLY" for c in sc_prov if c.polarity != "FORBIDDEN")
    pc_excl_req = bool(public_contract and public_contract.provider_exclusivity_required)
    excl_req = src_excl_req or pc_excl_req

    # Layer 1: Scoped & object-isolated source status policies
    st_all = [c for c in ir.claims if c.claim_kind == "STATUS_POLICY" and c.active]
    sc_st = [c for c in st_all if c.scope_id == eff_scope]
    if not sc_st and eff_scope != "GLOBAL":
        sc_st = [c for c in st_all if c.scope_id == "GLOBAL"]
    if t_norm:
        spec_st = [c for c in sc_st if c.target_object != "generic_record" and object_matches(c.target_object, t_norm)]
        gen_st = [c for c in sc_st if c.target_object == "generic_record"]
        spec_vals = {c.value for c in spec_st}
        eff_src_st = spec_st + [c for c in gen_st if c.value not in spec_vals]
    else:
        eff_src_st = sc_st

    excl_st = {c.value for c in eff_src_st if c.polarity == "EXCLUDED"}
    allow_st = {c.value for c in eff_src_st if c.polarity == "ALLOWED"}

    # Layer 2: Public contract status constraints (object-aware!)
    if public_contract is not None:
        if public_contract.constraints:
            for item in public_contract.constraints:
                if item.constraint_kind != "STATUS_POLICY":
                    continue
                if t_norm and item.target_object != "any_package" and not object_matches(item.target_object, t_norm):
                    continue
                if item.polarity == "EXCLUDED":
                    excl_st.add(item.value)
                elif item.polarity == "ALLOWED":
                    allow_st.add(item.value)
        else:
            excl_st.update(public_contract.excluded_statuses)
            allow_st.update(public_contract.allowed_statuses)

    conf_st = excl_st & allow_st
    excl_st = excl_st - conf_st

    # Layer 3: Runtime packages (qualification FIRST, THEN runtime supersedes among eligible!)
    packages = list(query.get("decision_packages", []))
    for pkg in packages:
        st = str(pkg.get("status", "")).strip().lower()
        if st in conf_st:
            return {
                "status": "CONFLICT", "reason": f"STATUS_POLICY_CONFLICT:{st}",
                "source_package_id": None, "target_object_source": target_source,
                "runtime_supersedes_used": [], "document_edges_used": [],
            }

    def is_eligible(pkg: Dict[str, Any]) -> bool:
        st = str(pkg.get("status", "")).strip().lower()
        if st in excl_st:
            return False
        srole = str(pkg.get("source_role", "")).strip()
        if srole in forb_roles:
            return False
        if excl_req:
            if provider is None or srole != provider:
                return False
        votes = pkg.get("votes")
        if votes is not None:
            if not isinstance(votes, dict) or ("side_left" not in votes or "side_right" not in votes):
                return False
        return True

    eligible = [p for p in packages if is_eligible(p)]
    elig_ids = {p["package_id"] for p in eligible}

    # Runtime 'supersedes' links ONLY among eligible packages (never conflated with document PrecedenceEdge!)
    rt_edges: List[Dict[str, str]] = []
    if method != "local_direct":
        sup_g = {p["package_id"]: set() for p in eligible}
        for p in eligible:
            sup_tgt = p.get("supersedes")
            if sup_tgt in elig_ids:
                sup_g[sup_tgt].add(p["package_id"])
                rt_edges.append({"kind": "RUNTIME_RECORD_SUPERSEDE", "winner": p["package_id"], "loser": sup_tgt})
        try:
            tuple(TopologicalSorter({u: sorted(sup_g[u]) for u in sorted(sup_g)}).static_order())
        except CycleError:
            return {
                "status": "CONFLICT", "reason": "RECORD_SUPERSESSION_CYCLE",
                "source_package_id": None, "target_object_source": target_source,
                "runtime_supersedes_used": rt_edges, "document_edges_used": [],
            }
    else:
        for p in eligible:
            sup_tgt = p.get("supersedes")
            if sup_tgt in elig_ids:
                rt_edges.append({"kind": "RUNTIME_RECORD_SUPERSEDE", "winner": p["package_id"], "loser": sup_tgt})

    superseded = {p.get("supersedes") for p in eligible if p.get("supersedes") in elig_ids}
    remaining = [p for p in eligible if p["package_id"] not in superseded]

    if not remaining:
        return {
            "status": "RESOLVED", "reason": "NO_ELIGIBLE_PACKAGE",
            "source_package_id": None, "target_object_source": target_source,
            "runtime_supersedes_used": rt_edges, "document_edges_used": [],
        }

    # Order-independent tie check: if 2+ distinct eligible packages survive with NO supersession link -> AMBIGUOUS_TIE!
    distinct_rem_ids = sorted({p["package_id"] for p in remaining})
    if len(distinct_rem_ids) > 1:
        return {
            "status": "CONFLICT", "reason": "AMBIGUOUS_MULTIPLE_ELIGIBLE_PACKAGES",
            "candidates": distinct_rem_ids,
            "source_package_id": None, "target_object_source": target_source,
            "runtime_supersedes_used": rt_edges, "document_edges_used": [],
        }

    return {
        "status": "RESOLVED", "reason": "OK",
        "source_package_id": distinct_rem_ids[0],
        "target_object_source": target_source,
        "runtime_supersedes_used": rt_edges,
        "document_edges_used": [],
    }


def execute_r33_query(
    artifact: R33BundleIR,
    query: Dict[str, Any],
    *,
    method: str = "graph_plus_joint",
    public_contract: Optional[PublicContractSpec] = None,
    public_contract_text: Optional[str] = None,
) -> Dict[str, Any]:
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    if not artifact.consumable:
        return {"status": "NOT_CONSUMABLE", "reason": artifact.non_consumable_reason or "UNSTRUCTURED_PROSE"}

    eff_contract = public_contract
    if eff_contract is None and public_contract_text is not None:
        eff_contract = parse_public_contract_r33(public_contract_text)

    qtype = query["query_type"]
    if qtype in ("threshold_check", "claim_resolution"):
        ckind = str(query.get("claim_kind", "THRESHOLD"))
        target_obj = normalize_object(str(query["target_object"]))
        unit = normalize_unit(query.get("unit", "day" if ckind == "THRESHOLD" else "none"))
        scope_id = query.get("scope_id")
        event_scope = normalize_object(query["event_scope"]) if query.get("event_scope") else None
        event_identity = query.get("event_identity")
        q_conds = query.get("conditions")
        allow_bridge = bool(query.get("allow_inactive_bridge", True))

        matching = [
            c for c in artifact.claims
            if c.claim_kind == ckind and object_matches(c.target_object, target_obj) and (unit == "any" or c.unit == unit)
        ]
        res = _surviving_claims_for_key(
            method, ckind, matching, artifact.claims, artifact.precedence_edges,
            scope_id, target_obj, event_scope, event_identity, q_conds, allow_bridge,
        )
        out = {
            "status": res["status"], "reason": res["reason"], "value": res.get("value"),
            "surviving_uids": [c.uid for c in res.get("surviving_claims", [])],
            "edges_used": res.get("edges_used", []),
        }
        if ckind in ("THRESHOLD", "PERCENT_CAP", "TABLE_VALUE") and res.get("value") is not None:
            try:
                out["limit"] = float(res["value"])
            except ValueError:
                pass
        return out

    if qtype == "joint_decision":
        return _resolve_joint_decision(method, artifact, query)

    if qtype == "package_selection":
        return _resolve_package_selection(method, artifact, query, public_contract=eff_contract)

    raise ValueError(f"Unsupported query_type: {qtype}")
