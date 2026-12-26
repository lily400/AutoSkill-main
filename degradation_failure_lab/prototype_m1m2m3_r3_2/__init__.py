"""R3.2 Scoped Relation Extraction, Strict Verification & Fair Extractor Comparison Prototype."""
from .extractor_a import extract_a_r31_end_to_end, extract_a_r31_candidates
from .extractor_b import extract_b_general, extract_claims_and_context
from .extractor_c import load_gemini_assisted_candidates, run_extractor_c_replay
from .schema import (
    JointCouplingEdge,
    PrecedenceEdge,
    R32BundleIR,
    RelationCandidate,
    ScopedClaim,
    VerificationRecord,
)
from .skill_codec import parse_r32_skillbank, render_r32_markdown, verify_r32_roundtrip
from .solver import METHODS, evaluate_condition_strict, execute_r32_query
from .verifier import verify_candidates

__all__ = [
    "METHODS",
    "ScopedClaim",
    "RelationCandidate",
    "VerificationRecord",
    "PrecedenceEdge",
    "JointCouplingEdge",
    "R32BundleIR",
    "extract_claims_and_context",
    "extract_a_r31_end_to_end",
    "extract_a_r31_candidates",
    "extract_b_general",
    "load_gemini_assisted_candidates",
    "run_extractor_c_replay",
    "verify_candidates",
    "render_r32_markdown",
    "parse_r32_skillbank",
    "verify_r32_roundtrip",
    "evaluate_condition_strict",
    "execute_r32_query",
]
