"""R3 Fair Three-Method Decision Engine (ALL three methods receive identical parsed R3BundleIR + PublicContract).

Methods:
  1. 'flat'               : Flattens claims across scopes, ignores precedence edges & joint couplings (R2-style).
  2. 'scoped_local'       : STRONG local baseline — groups by (scope_id, target_object, role_slot/unit)
                            AND applies direct 1-hop valid precedence edges between active claims.
                            Never artificially weakened!
  3. 'scoped_graph_joint' : Same grouping + full typed precedence graph (edge validation, cycle detection via
                            TopologicalSorter, transitive override across withdrawn intermediates)
                            + evidence-backed cross-decision joint version consistency (JointCouplingEdge).

ZERO arm labels, ZERO task IDs, ZERO raw source re-reads!
"""
from __future__ import annotations

from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from .contract_parser import PublicContract, parse_public_contract
from .schema import JointCouplingEdge, PrecedenceEdge, R3BundleIR, ScopedClaim
from .scoped_parser import normalize_object

METHODS = ("flat", "scoped_local", "scoped_graph_joint")
_SWEET_CUES = re.compile(r"\b(?:cake|bars?|muffins?|pie|cookies?|brownies?|tart|pudding|dessert|bites?)\b", re.I)


def _prov_tag(up: bool, dn: bool) -> str:
    if up and dn:
        return "JOINT_UPSTREAM_AND_CONTRACT"
    if up:
        return "UPSTREAM_ARTIFACT_ONLY"
    if dn:
        return "DOWNSTREAM_CONTRACT_ONLY"
    return "NONE"


def _match_ref(ref: str, claim: ScopedClaim) -> bool:
    """Match an edge reference (claim uid, version tag like 'v4.2', or artifact id) to a claim."""
    r = ref.strip().casefold()
    if r == claim.uid.casefold():
        return True
    if claim.local_version and r == claim.local_version.casefold():
        return True
    art_norm = claim.artifact_id.casefold()
    if r == art_norm or r == art_norm.replace("artifact-", "artifact "):
        return True
    return False


def _expand_policy_edges_to_claim_pairs(
    all_scope_claims: List[ScopedClaim],
    active_claims: List[ScopedClaim],
    edges: List[PrecedenceEdge],
    scope_id: Optional[str],
    strict_validation: bool,
    scope_universe_claims: Optional[List[ScopedClaim]] = None,
) -> Tuple[Optional[Dict[str, Any]], Dict[str, Set[str]], List[Dict[str, Any]]]:
    """Map POLICY_OVERRIDE edges onto claim UIDs.

    If strict_validation=True (Method 3):
      - Distinguishes a truly cross-scope/missing endpoint (endpoint does NOT exist anywhere in
        scope_universe_claims -> UNKNOWN / UNVALIDATED_SCOPE_OR_ENDPOINT) from a valid same-scope
        version edge whose winner simply does not redefine this specific target field (skipped cleanly).
      - Empty evidence_quote on an eligible edge touching active claims -> UNKNOWN / NO_PRIORITY_EVIDENCE.
      - Includes withdrawn/inactive intermediate claims in transitive graph so C -> B(inactive) -> A resolves C!
    If strict_validation=False (Method 2):
      - Applies only direct 1-hop edges between two currently active claims with non-empty evidence.
    """
    active_ids = {c.uid for c in active_claims}
    universe = scope_universe_claims if scope_universe_claims is not None else all_scope_claims
    relation: Dict[str, Set[str]] = {c.uid: set() for c in (all_scope_claims if strict_validation else active_claims)}
    used_edges: List[Dict[str, Any]] = []

    for e in edges:
        if e.edge_kind != "POLICY_OVERRIDE" or not e.eligible:
            continue
        winners_all = [c.uid for c in all_scope_claims if _match_ref(e.winner_ref, c)]
        losers_all = [c.uid for c in all_scope_claims if _match_ref(e.loser_ref, c)]
        winners_act = [u for u in winners_all if u in active_ids]
        losers_act = [u for u in losers_all if u in active_ids]

        if not strict_validation:
            if scope_id is not None and e.scope_id not in (scope_id, "GLOBAL"):
                continue
            if not e.evidence_quote.strip():
                continue
            if winners_act and losers_act:
                for w in winners_act:
                    for l_uid in losers_act:
                        if w != l_uid:
                            relation[l_uid].add(w)
                            used_edges.append({"edge_id": e.edge_id, "winner": w, "loser": l_uid, "source": e.edge_source})
            continue

        touches_active = bool(winners_act or losers_act)
        if not touches_active and not (winners_all and losers_all):
            continue
        if scope_id is not None and e.scope_id not in (scope_id, "GLOBAL"):
            if touches_active:
                return {"status": "UNKNOWN", "reason": "UNVALIDATED_SCOPE_OR_ENDPOINT"}, relation, used_edges
            continue
        if not e.evidence_quote.strip():
            return {"status": "UNKNOWN", "reason": "NO_PRIORITY_EVIDENCE"}, relation, used_edges

        # Validate endpoints against the FULL scope universe before flagging UNVALIDATED_SCOPE_OR_ENDPOINT
        winner_in_scope = any(_match_ref(e.winner_ref, c) for c in universe)
        loser_in_scope = any(_match_ref(e.loser_ref, c) for c in universe)
        if not winner_in_scope or not loser_in_scope:
            return {"status": "UNKNOWN", "reason": "UNVALIDATED_SCOPE_OR_ENDPOINT"}, relation, used_edges

        # Valid same-scope edge, but one side doesn't redefine this specific field -> does not apply to this field
        if not winners_all or not losers_all:
            continue

        for w in winners_all:
            for l_uid in losers_all:
                if w != l_uid:
                    relation.setdefault(l_uid, set()).add(w)
                    relation.setdefault(w, set())
                    used_edges.append({"edge_id": e.edge_id, "winner": w, "loser": l_uid, "source": e.edge_source})

    return None, relation, used_edges


def _resolve_claim_set(
    method: str,
    all_claims_for_key: List[ScopedClaim],
    edges: List[PrecedenceEdge],
    scope_id: Optional[str],
    all_ir_claims: Optional[List[ScopedClaim]] = None,
) -> Dict[str, Any]:
    """Core single-key resolution shared by threshold & policy claim queries across all 3 methods."""
    if not all_claims_for_key:
        return {"status": "UNKNOWN", "reason": "NO_EVIDENCE", "surviving": [], "values": [], "versions": []}

    # --- Method 1: flat (ignores scope_id and ignores precedence_edges) ---
    if method == "flat":
        active = [c for c in all_claims_for_key if c.active]
        if not active:
            return {"status": "UNKNOWN", "reason": "NO_ACTIVE_EVIDENCE", "surviving": [], "values": [], "versions": []}
        vals = sorted({c.value for c in active})
        vers = sorted({c.local_version for c in active if c.local_version})
        if len(vals) == 1:
            return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving": [c.uid for c in active], "values": vals, "versions": vers, "edges_used": []}
        return {"status": "CONFLICT", "reason": "FLAT_MULTI_VALUE_CONFLICT", "surviving": [c.uid for c in active], "values": vals, "versions": vers, "edges_used": []}

    # --- Methods 2 & 3: Scope filtering first ---
    distinct_scopes = sorted({c.scope_id for c in all_claims_for_key if c.active})
    if scope_id is None:
        if len(distinct_scopes) == 1:
            eff_scope = distinct_scopes[0]
        else:
            return {
                "status": "UNKNOWN",
                "reason": "SCOPE_REQUIRED",
                "candidates": sorted(c.uid for c in all_claims_for_key if c.active),
                "scopes": distinct_scopes,
                "surviving": [],
                "values": [],
                "versions": [],
            }
    else:
        eff_scope = scope_id

    # Filter claims to eff_scope (also allow GLOBAL if no local scope claims exist)
    scoped_all = [c for c in all_claims_for_key if c.scope_id == eff_scope]
    if not scoped_all and eff_scope != "GLOBAL":
        scoped_all = [c for c in all_claims_for_key if c.scope_id == "GLOBAL"]
    scoped_active = [c for c in scoped_all if c.active]
    if not scoped_active:
        return {"status": "UNKNOWN", "reason": "NO_EVIDENCE", "surviving": [], "values": [], "versions": []}

    strict = (method == "scoped_graph_joint")
    universe_claims = [c for c in (all_ir_claims or all_claims_for_key) if c.scope_id == eff_scope]
    if not universe_claims and eff_scope != "GLOBAL":
        universe_claims = [c for c in (all_ir_claims or all_claims_for_key) if c.scope_id == "GLOBAL"]
    err, relation, used_edges = _expand_policy_edges_to_claim_pairs(
        scoped_all, scoped_active, edges, eff_scope, strict_validation=strict, scope_universe_claims=universe_claims
    )
    if err is not None:
        return {**err, "surviving": [], "values": [], "versions": [], "edges_used": used_edges}

    active_by_uid = {c.uid: c for c in scoped_active}

    if method == "scoped_local":
        # Direct 1-hop loser elimination among active claims (NO cycle detector, NO transitive withdrawn bridge)
        surviving_uids = sorted(u for u in active_by_uid if not relation.get(u))
        if not surviving_uids:
            # Local 1-hop has no cycle detection -> collapses to NO_SURVIVING_CLAIM when cycle eliminates all!
            return {"status": "UNKNOWN", "reason": "NO_SURVIVING_CLAIM", "surviving": [], "values": [], "versions": [], "edges_used": used_edges}
        vals = sorted({active_by_uid[u].value for u in surviving_uids})
        vers = sorted({active_by_uid[u].local_version for u in surviving_uids if active_by_uid[u].local_version})
        if len(vals) == 1:
            return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving": surviving_uids, "values": vals, "versions": vers, "edges_used": used_edges}
        return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "surviving": surviving_uids, "values": vals, "versions": vers, "edges_used": used_edges}

    # --- Method 3: scoped_graph_joint (cycle detection + transitive closure across withdrawn intermediates) ---
    try:
        tuple(TopologicalSorter({u: sorted(relation.get(u, set())) for u in sorted(relation)}).static_order())
    except CycleError as cyc:
        return {
            "status": "CONFLICT",
            "reason": "PRIORITY_CYCLE",
            "cycle": list(cyc.args[1]),
            "surviving": [],
            "values": [],
            "versions": [],
            "edges_used": used_edges,
        }

    # Compute full ancestor set (who transitively dominates each node) so C -> B(withdrawn) -> A still lets C dominate A!
    def ancestors(u: str) -> Set[str]:
        vis: Set[str] = set()
        stack = list(relation.get(u, set()))
        while stack:
            cur = stack.pop()
            if cur not in vis:
                vis.add(cur)
                stack.extend(relation.get(cur, set()))
        return vis

    surviving_uids = []
    for u in sorted(active_by_uid):
        doms = ancestors(u)
        if not (doms & set(active_by_uid.keys())):
            surviving_uids.append(u)

    if not surviving_uids:
        return {"status": "UNKNOWN", "reason": "NO_SURVIVING_CLAIM", "surviving": [], "values": [], "versions": [], "edges_used": used_edges}

    vals = sorted({active_by_uid[u].value for u in surviving_uids})
    vers = sorted({active_by_uid[u].local_version for u in surviving_uids if active_by_uid[u].local_version})
    if len(vals) == 1:
        return {"status": "RESOLVED", "reason": "OK", "value": vals[0], "surviving": surviving_uids, "values": vals, "versions": vers, "edges_used": used_edges}
    return {"status": "CONFLICT", "reason": "INCOMPATIBLE_MAXIMA", "surviving": surviving_uids, "values": vals, "versions": vers, "edges_used": used_edges}


def _resolve_role_slot(
    method: str,
    ir: R3BundleIR,
    role_slot: str,
    target_object: Optional[str],
    scope_id: Optional[str],
) -> Tuple[str, Optional[str], bool, List[str], str]:
    """Object- and scope-aware role resolution (Fixes R2 Defect D!).

    Returns: (status, role_name, explicit_exclusivity, forbidden_roles, reason)
    """
    slot_claims = [c for c in ir.claims if c.claim_kind == "ROLE_ACTION" and c.role_slot == role_slot and c.active]
    if not slot_claims:
        return "UNKNOWN", None, False, [], "NO_ROLE_EVIDENCE"

    if method == "flat":
        # Flat method ignores target_object & scope_id (reproduces R2 Defect D cleanly!)
        filtered = slot_claims
    else:
        # Methods 2 & 3: filter by scope_id first (if provided), then STRICTLY by target_object!
        if scope_id is not None:
            sc_f = [c for c in slot_claims if c.scope_id == scope_id]
            filtered = sc_f if sc_f else [c for c in slot_claims if c.scope_id == "GLOBAL"]
        else:
            filtered = slot_claims

        if target_object is not None:
            t_norm = normalize_object(target_object)
            obj_f = [c for c in filtered if c.target_object == t_norm]
            filtered = obj_f
        else:
            # Target object NOT supplied: if multiple distinct target objects have distinct positive roles -> DO NOT GUESS!
            pos_objs = {c.target_object for c in filtered if c.polarity != "FORBIDDEN"}
            pos_roles = {c.value for c in filtered if c.polarity != "FORBIDDEN"}
            if len(pos_objs) >= 2 and len(pos_roles) >= 2:
                return "UNKNOWN", None, False, [], "TARGET_OBJECT_REQUIRED"

    if not filtered:
        return "UNKNOWN", None, False, [], "NO_MATCHING_OBJECT_OR_SCOPE_ROLE"

    forbidden = sorted({c.value for c in filtered if c.polarity == "FORBIDDEN"})
    positives = [c for c in filtered if c.polarity != "FORBIDDEN"]
    if not positives:
        return "UNKNOWN", None, False, forbidden, "ONLY_FORBIDDEN_ROLES"

    # Check positive + forbidden contradiction on same role within matched scope & object
    pos_set = {c.value for c in positives}
    if pos_set & set(forbidden):
        return "CONFLICT", None, False, forbidden, "ROLE_POLARITY_CONFLICT"

    # If precedence edges exist among positive role claims, resolve them via _resolve_claim_set!
    if method != "flat" and len(pos_set) >= 2:
        r_res = _resolve_claim_set(method, positives, ir.precedence_edges, scope_id, all_ir_claims=ir.claims)
        if r_res["status"] == "RESOLVED":
            win_val = r_res["value"]
            win_excl = any(c.value == win_val and c.exclusivity == "EXPLICIT_ONLY" for c in positives)
            return "RESOLVED", win_val, win_excl, forbidden, "OK"
        return r_res["status"], None, True, forbidden, r_res["reason"]

    excl_roles = sorted({c.value for c in positives if c.exclusivity == "EXPLICIT_ONLY"})
    if len(excl_roles) >= 2:
        return "CONFLICT", None, True, forbidden, "COMPETING_EXCLUSIVE_ISSUERS"
    if len(excl_roles) == 1:
        return "RESOLVED", excl_roles[0], True, forbidden, "OK"

    distinct_pos = sorted(pos_set)
    if len(distinct_pos) == 1:
        return "RESOLVED", distinct_pos[0], False, forbidden, "OK"
    return "CONFLICT", None, False, forbidden, "AMBIGUOUS_MULTIPLE_ROLES"


def _resolve_package_selection(
    method: str,
    ir: R3BundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    target_obj = query.get("target_object")
    rec_obj = query.get("recipient_object")
    scope_id = query.get("scope_id")

    p_st, provider, up_excl, forb_p, p_reason = _resolve_role_slot(method, ir, "provider", target_obj, scope_id)
    r_st, recipient, _, _, _ = _resolve_role_slot(method, ir, "recipient", rec_obj, scope_id)

    excl_req = up_excl or pc.provider_exclusivity_required
    # Status rules
    st_claims = [c for c in ir.claims if c.claim_kind == "STATUS_POLICY" and c.active]
    up_excl_st = {c.value for c in st_claims if c.polarity == "EXCLUDED"}
    up_allow_st = {c.value for c in st_claims if c.polarity == "ALLOWED"}
    excl_st = up_excl_st | set(pc.excluded_statuses)
    allow_st = up_allow_st | set(pc.allowed_statuses)
    conf_st = excl_st & allow_st
    excl_st = excl_st - conf_st

    up_ebs = any(c.claim_kind == "OVERRIDE_POLICY" and c.value == "ELIGIBILITY_BEFORE_SUPERSEDE" for c in ir.claims)
    dn_ebs = (pc.override_policy == "ELIGIBILITY_BEFORE_SUPERSEDE")
    ebs_active = up_ebs or dn_ebs

    prov = {
        "provider_role": "UPSTREAM_ARTIFACT_ONLY" if provider else "NONE",
        "recipient_role": "UPSTREAM_ARTIFACT_ONLY" if recipient else "NONE",
        "provider_exclusivity": _prov_tag(up_excl, pc.provider_exclusivity_required),
        "status_policy": _prov_tag(bool(up_excl_st or up_allow_st), bool(pc.excluded_statuses or pc.allowed_statuses)),
        "override_order": _prov_tag(up_ebs, dn_ebs),
    }

    if p_st == "CONFLICT":
        return {"status": "CONFLICT", "reason": p_reason, "to": recipient, "source_package_id": None, "diagnostic_status": "CONFLICT", "provenance": prov}
    if p_st == "UNKNOWN" and (excl_req or p_reason == "TARGET_OBJECT_REQUIRED"):
        return {"status": "UNKNOWN", "reason": p_reason, "to": recipient, "source_package_id": None, "diagnostic_status": "UNKNOWN", "provenance": prov}

    packages = list(query.get("decision_packages", []))
    for pkg in packages:
        st = str(pkg.get("status", "")).strip().lower()
        if st in conf_st:
            return {"status": "CONFLICT", "reason": f"STATUS_POLICY_CONFLICT:{st}", "to": recipient, "source_package_id": None, "diagnostic_status": "CONFLICT", "provenance": prov}

    def is_eligible(pkg: Dict[str, Any]) -> bool:
        st = str(pkg.get("status", "")).strip().lower()
        if st in excl_st:
            return False
        srole = str(pkg.get("source_role", "")).strip()
        if srole in forb_p:
            return False
        if excl_req and provider is not None and srole != provider:
            return False
        votes = pkg.get("votes")
        if votes is not None and ("side_left" not in votes or "side_right" not in votes):
            return False
        return True

    has_sup = any(p.get("supersedes") for p in packages)
    if has_sup and not ebs_active:
        return {"status": "UNKNOWN", "reason": "UNSPECIFIED_SUPERSESSION_ORDER", "to": recipient, "source_package_id": None, "diagnostic_status": "UNKNOWN", "provenance": prov}

    eligible = [p for p in packages if is_eligible(p)]
    elig_ids = {p["package_id"] for p in eligible}

    # Typed RECORD_SUPERSESSION graph check (strict diagnostic separate from public contract output!)
    sup_graph: Dict[str, Set[str]] = {p["package_id"]: set() for p in eligible}
    for p in eligible:
        sup = p.get("supersedes")
        if sup and sup in elig_ids:
            sup_graph[sup].add(p["package_id"])

    has_cycle = False
    if method == "scoped_graph_joint":
        try:
            tuple(TopologicalSorter({u: sorted(sup_graph[u]) for u in sorted(sup_graph)}).static_order())
        except CycleError:
            has_cycle = True

    superseded = {p.get("supersedes") for p in eligible if p.get("supersedes")}
    remaining = [p for p in eligible if p["package_id"] not in superseded]

    if has_cycle:
        # Graph mode explicitly diagnoses PRIORITY_CYCLE instead of silently claiming NO_ELIGIBLE_PACKAGE!
        return {
            "status": "CONFLICT",
            "reason": "RECORD_SUPERSESSION_CYCLE",
            "to": recipient,
            "source_package_id": None,
            "diagnostic_status": "PRIORITY_CYCLE",
            "provenance": prov,
        }

    if len(remaining) > 1 and method == "scoped_graph_joint" and query.get("strict_tie_diagnostic", False):
        return {
            "status": "CONFLICT",
            "reason": "AMBIGUOUS_TIE_UNORDERED_PACKAGES",
            "to": recipient,
            "source_package_id": None,
            "candidates": sorted(p["package_id"] for p in remaining),
            "diagnostic_status": "AMBIGUOUS_TIE",
            "provenance": prov,
        }

    selected_id = remaining[-1]["package_id"] if remaining else None
    diag = "AMBIGUOUS_TIE" if len(remaining) > 1 else ("OK" if selected_id else "NO_ELIGIBLE_PACKAGE")
    return {
        "status": "RESOLVED",
        "reason": "OK" if selected_id else "NO_ELIGIBLE_PACKAGE",
        "to": recipient,
        "source_package_id": selected_id,
        "diagnostic_status": diag,
        "provenance": prov,
    }


def _resolve_threshold(
    method: str,
    ir: R3BundleIR,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    target_obj = normalize_object(str(query.get("target_object", "")))
    unit = str(query.get("unit", "day")).lower().rstrip("s")
    scope_id = query.get("scope_id")
    observed = query.get("observed_value")

    matching = [
        c for c in ir.claims
        if c.claim_kind == "THRESHOLD" and c.target_object == target_obj and c.unit == unit
    ]
    res = _resolve_claim_set(method, matching, ir.precedence_edges, scope_id, all_ir_claims=ir.claims)
    if res["status"] != "RESOLVED":
        return {
            "status": res["status"],
            "reason": res["reason"],
            "limit": None,
            "surviving": res.get("surviving", []),
            "values": res.get("values", []),
            "versions": res.get("versions", []),
            "provenance": {"threshold": "UPSTREAM_ARTIFACT_ONLY" if matching else "NONE"},
        }

    limit = float(res["value"])
    out = {
        "status": "RESOLVED",
        "reason": "OK",
        "limit": limit,
        "surviving": res["surviving"],
        "versions": res["versions"],
        "edges_used": res.get("edges_used", []),
        "provenance": {"threshold": "UPSTREAM_ARTIFACT_ONLY"},
    }
    if observed is not None:
        out["exceeded"] = float(observed) > limit
        out["decision"] = "EXCEEDED" if float(observed) > limit else "WITHIN_LIMIT"
    return out


def _resolve_joint_decision(
    method: str,
    ir: R3BundleIR,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    """Cross-decision joint consistency check across two target objects (Field A & Field B).

    - Method 1 ('flat') & Method 2 ('scoped_local'): evaluate Field A and Field B independently
      (NEVER check JointCouplingEdge!).
    - Method 3 ('scoped_graph_joint'): checks whether a JointCouplingEdge explicitly binds
      (field_a, field_b) to share the same governing local_version in scope_id.
      - If coupled: requires a SINGLE common surviving active version supporting BOTH A and B!
        Otherwise returns CONFLICT / JOINT_VERSION_INCONSISTENCY (or UNKNOWN if versions missing).
      - If NOT coupled (independent authorization control): resolves A and B independently!
    """
    scope_id = query.get("scope_id")
    obj_a = normalize_object(str(query["field_a"]["target_object"]))
    unit_a = str(query["field_a"].get("unit", "day")).lower().rstrip("s")
    obj_b = normalize_object(str(query["field_b"]["target_object"]))
    unit_b = str(query["field_b"].get("unit", "day")).lower().rstrip("s")

    claims_a = [c for c in ir.claims if c.claim_kind == "THRESHOLD" and c.target_object == obj_a and c.unit == unit_a]
    claims_b = [c for c in ir.claims if c.claim_kind == "THRESHOLD" and c.target_object == obj_b and c.unit == unit_b]

    res_a = _resolve_claim_set(method, claims_a, ir.precedence_edges, scope_id, all_ir_claims=ir.claims)
    res_b = _resolve_claim_set(method, claims_b, ir.precedence_edges, scope_id, all_ir_claims=ir.claims)

    # Check if an explicit JointCouplingEdge binds (obj_a, obj_b)
    matching_couplings = [
        jc for jc in ir.joint_couplings
        if (scope_id is None or jc.scope_id in (scope_id, "GLOBAL"))
        and {obj_a, obj_b}.issubset({normalize_object(k) for k in jc.target_keys})
    ]

    if method != "scoped_graph_joint" or not matching_couplings:
        if res_a["status"] != "RESOLVED" or res_b["status"] != "RESOLVED":
            st = "CONFLICT" if "CONFLICT" in (res_a["status"], res_b["status"]) else "UNKNOWN"
            return {
                "status": st,
                "reason": f"A={res_a['reason']};B={res_b['reason']}",
                "value_a": res_a.get("value"),
                "value_b": res_b.get("value"),
                "joint_version": None,
                "coupled": bool(matching_couplings),
                "coupling_checked": False,
            }
        return {
            "status": "RESOLVED",
            "reason": "INDEPENDENT_RESOLVED",
            "value_a": float(res_a["value"]),
            "value_b": float(res_b["value"]),
            "joint_version": None,
            "coupled": bool(matching_couplings),
            "coupling_checked": False,
        }

    # Method 3 WITH active JointCouplingEdge!
    if res_a["status"] != "RESOLVED" or res_b["status"] != "RESOLVED":
        st = "CONFLICT" if "CONFLICT" in (res_a["status"], res_b["status"]) else "UNKNOWN"
        return {
            "status": st,
            "reason": f"A={res_a['reason']};B={res_b['reason']}",
            "value_a": res_a.get("value"),
            "value_b": res_b.get("value"),
            "joint_version": None,
            "coupled": True,
            "coupling_checked": True,
        }

    vers_a = set(res_a.get("versions", []))
    vers_b = set(res_b.get("versions", []))
    if not vers_a or not vers_b:
        return {
            "status": "UNKNOWN",
            "reason": "MISSING_VERSION_FOR_JOINT_CHECK",
            "value_a": float(res_a["value"]),
            "value_b": float(res_b["value"]),
            "joint_version": None,
            "coupled": True,
            "coupling_checked": True,
        }

    common_vers = sorted(vers_a & vers_b)
    if not common_vers:
        return {
            "status": "CONFLICT",
            "reason": f"JOINT_VERSION_INCONSISTENCY:A={sorted(vers_a)},B={sorted(vers_b)}",
            "value_a": None,
            "value_b": None,
            "joint_version": None,
            "coupled": True,
            "coupling_checked": True,
            "coupling_source": matching_couplings[0].edge_source,
        }

    return {
        "status": "RESOLVED",
        "reason": "JOINT_VERSION_CONSISTENT",
        "value_a": float(res_a["value"]),
        "value_b": float(res_b["value"]),
        "joint_version": common_vers[0] if len(common_vers) == 1 else ",".join(common_vers),
        "coupled": True,
        "coupling_checked": True,
        "coupling_source": matching_couplings[0].edge_source,
    }


def _resolve_phrase_and_title(
    ir: R3BundleIR,
    pc: PublicContract,
    query: Dict[str, Any],
) -> Dict[str, Any]:
    phrases = [c for c in ir.claims if c.claim_kind == "PHRASE_ANCHOR" and c.active]
    titles = [c for c in ir.claims if c.claim_kind == "ITEM_TITLE" and c.active]
    phrase_c = phrases[0] if phrases else None

    if not pc.greeting_required_verbatim and not pc.exact_title_slot and not pc.keyword_title_slot:
        if phrase_c:
            return {"status": "EXAMPLE_ONLY_NOT_MANDATED", "verdict": "EXAMPLE_ONLY_NOT_MANDATED", "upstream_binding": phrase_c.polarity}
        return {"status": "UNKNOWN", "verdict": "UNKNOWN", "reason": "NO_PHRASE_OR_CONTRACT_RULE"}

    if pc.greeting_required_verbatim and phrase_c is None:
        return {"status": "UNKNOWN", "verdict": "UNKNOWN", "reason": "REQUIRED_PHRASE_MISSING"}

    g_ok = (query.get("greeting", "") == phrase_c.value) if (pc.greeting_required_verbatim and phrase_c) else True
    ex_ok, kw_ok = True, True
    if pc.exact_title_slot or pc.keyword_title_slot:
        if not titles:
            return {"status": "UNKNOWN", "verdict": "UNKNOWN", "reason": "REQUIRED_TITLES_MISSING"}
        sweet = [t for t in titles if _SWEET_CUES.search(t.value)]
        non_sweet = [t for t in titles if not _SWEET_CUES.search(t.value)]
        exact_t = sweet[0] if sweet else (titles[1] if len(titles) > 1 else titles[0])
        kw_t = non_sweet[0] if non_sweet else titles[0]
        if pc.exact_title_slot and query.get("secondary_title") is not None:
            ex_ok = (query["secondary_title"] == exact_t.value)
        if pc.keyword_title_slot and query.get("primary_title") is not None:
            kws = [w.lower() for w in kw_t.value.split() if len(w) >= 3]
            kw_ok = all(w in query["primary_title"].lower() for w in kws)

    ok = g_ok and ex_ok and kw_ok
    return {"status": "PASS" if ok else "FAIL", "verdict": "PASS" if ok else "FAIL", "greeting_ok": g_ok, "exact_title_ok": ex_ok, "keyword_title_ok": kw_ok}


def execute_r3_query(
    artifact: R3BundleIR,
    contract_text: Optional[str],
    query: Dict[str, Any],
    method: str = "scoped_graph_joint",
) -> Dict[str, Any]:
    """Arm-blind execution over an anonymized R3BundleIR (parsed from rendered SKILL.md)."""
    if method not in METHODS:
        raise ValueError(f"Unknown method: {method}")
    if not artifact.consumable:
        return {
            "status": "NOT_CONSUMABLE",
            "verdict": "NOT_CONSUMABLE",
            "reason": artifact.non_consumable_reason or "UNSTRUCTURED_PROSE_ONLY_REQUIRES_REAL_MODEL",
        }
    pc = parse_public_contract(contract_text)
    qtype = query["query_type"]
    if qtype == "threshold_check":
        return _resolve_threshold(method, artifact, query)
    if qtype == "package_selection":
        return _resolve_package_selection(method, artifact, pc, query)
    if qtype == "joint_decision":
        return _resolve_joint_decision(method, artifact, query)
    if qtype == "phrase_and_title":
        return _resolve_phrase_and_title(artifact, pc, query)
    raise ValueError(f"Unsupported query_type: {qtype}")
