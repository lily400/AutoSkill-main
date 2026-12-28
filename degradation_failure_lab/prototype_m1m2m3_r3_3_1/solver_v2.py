"""R3.3.1 Solver Wrapper Adding 3-State Public Contract Exclusivity Guard.

Reuses frozen R3.3 execute_r33_query read-only while enforcing:
  - EXCLUSIVITY_UNRESOLVED -> explicit UNKNOWN (NEVER silently accepts non-authoritative roles!)
  - EXCLUSIVITY_CONFIRMED  -> strict authoritative-only filtering
  - NO_EXCLUSIVITY         -> permits other valid roles unless upstream source explicitly restricts
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from prototype_m1m2m3_r3_3.schema import R33BundleIR
from prototype_m1m2m3_r3_3.solver import execute_r33_query

from .contract_parser_v2 import PublicContractV2Spec


def execute_r331_query(
    ir: R33BundleIR,
    query: Dict[str, Any],
    *,
    method: str = "graph_plus_joint",
    public_contract_v2: Optional[PublicContractV2Spec] = None,
) -> Dict[str, Any]:
    if (
        query.get("query_type") == "package_selection"
        and public_contract_v2 is not None
        and public_contract_v2.exclusivity_status == "EXCLUSIVITY_UNRESOLVED"
    ):
        return {
            "status": "UNKNOWN",
            "reason": "PUBLIC_CONTRACT_EXCLUSIVITY_UNRESOLVED",
            "source_package_id": None,
            "exclusivity_status": public_contract_v2.exclusivity_status,
            "exclusivity_notes": list(public_contract_v2.exclusivity_notes),
            "edges_used": [],
        }

    pc_r33 = public_contract_v2.to_r33_contract() if public_contract_v2 is not None else None
    res = execute_r33_query(ir, query, method=method, public_contract=pc_r33)
    if public_contract_v2 is not None:
        res = dict(res)
        res["exclusivity_status"] = public_contract_v2.exclusivity_status
    return res
