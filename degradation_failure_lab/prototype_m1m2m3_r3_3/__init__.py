"""R3.3 Three-Layer Public-Contract Bridge, Positively-Confirmed Verifier & Exhaustive Codec Prototype."""
from .condition_eval import evaluate_condition_structured, extract_condition_and_mode, is_non_assertive_sentence
from .contract_bridge import infer_package_target_object, parse_public_contract_r33
from .extractor_adapters import extract_a_r31_under_r33, load_gemini_proposals, run_extractor_c_under_r33
from .extractor_b import extract_b_r33, extract_claims_and_context_r33
from .normalize import preprocess_soft_wraps_general
from .schema import (
    CandidateFunnelRecord,
    EvidenceIndexEntry,
    JointCouplingEdge,
    PrecedenceEdge,
    PublicConstraintItem,
    PublicContractSpec,
    R33BundleIR,
    RelationCandidate,
    ScopedClaim,
)
from .skill_codec import (
    parse_r33_skillbank,
    render_r33_markdown,
    verify_r33_roundtrip,
    verify_r33_roundtrip_detailed,
)
from .solver import METHODS, execute_r33_query
from .verifier import verify_candidates_r33

__all__ = [
    "METHODS",
    "EvidenceIndexEntry",
    "ScopedClaim",
    "PublicConstraintItem",
    "PublicContractSpec",
    "RelationCandidate",
    "CandidateFunnelRecord",
    "PrecedenceEdge",
    "JointCouplingEdge",
    "R33BundleIR",
    "preprocess_soft_wraps_general",
    "evaluate_condition_structured",
    "extract_condition_and_mode",
    "is_non_assertive_sentence",
    "parse_public_contract_r33",
    "infer_package_target_object",
    "extract_claims_and_context_r33",
    "extract_a_r31_under_r33",
    "extract_b_r33",
    "load_gemini_proposals",
    "run_extractor_c_under_r33",
    "verify_candidates_r33",
    "render_r33_markdown",
    "parse_r33_skillbank",
    "verify_r33_roundtrip",
    "verify_r33_roundtrip_detailed",
    "execute_r33_query",
]
