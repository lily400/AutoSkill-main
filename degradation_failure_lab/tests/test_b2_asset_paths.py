"""Regression tests for B2 asset path resolution, zero-skill boundaries, B1 preservation, and independent B candidate isolation."""
import json
import sys
import unittest
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
SCRIPTS_B2 = LAB / "scripts/sgb/b2"
sys.path[:0] = [str(LAB), str(LAB / "src"), str(SCRIPTS_B2)]

import asset_paths  # noqa: E402
from common import WORK, read, within  # noqa: E402
from degradation_lab.io import sha256  # noqa: E402


VALID_18_CASES = [
    "b201", "b202", "b203", "b204", "b205", "b206", "b207", "b208", "b209",
    "b210", "b211", "b212", "b213", "b214", "b215", "b217", "b218", "b219",
]


class B2AssetPathsRegression(unittest.TestCase):
    def setUp(self):
        self.config = read(asset_paths.CONFIG)

    def test_all_18_original_banks_resolve_by_case(self):
        self.assertEqual(sorted(self.config["original_banks"].keys()), VALID_18_CASES)
        for case in VALID_18_CASES:
            gen = asset_paths.asset_path("generation", case=case)
            orig = asset_paths.asset_path("original", case=case)
            snap = asset_paths.asset_path("snapshot", case=case)
            agent = asset_paths.asset_path("original-agent", case=case)
            self.assertTrue((gen / "artifact_manifest.json").is_file())
            self.assertTrue(orig.is_dir())
            self.assertTrue(snap.is_dir())
            self.assertTrue((agent / "skills_manifest.json").is_file())

    def test_zero_skill_runs_b216_and_b220_boundaries(self):
        zero_cfg = self.config["zero_skill_runs"]
        self.assertEqual(sorted(zero_cfg.keys()), ["b216", "b220"])
        for case, entry in zero_cfg.items():
            # Zero-skill failures must NOT masquerade as valid A banks
            with self.assertRaises(ValueError):
                asset_paths.asset_path("original-agent", case=case)
            # Reporting helper resolves their generation paths & freeze records accurately
            resolved_gen = asset_paths.generation_for_reporting(
                WORK,
                {"case_id": entry["cohort_case_id"]},
                entry["version"],
                Path("fallback") / entry["run_id"],
            )
            self.assertEqual(resolved_gen, within(LAB, entry["generation"]))
            self.assertTrue((resolved_gen / "artifact_manifest.json").is_file())
            freeze_record = read(within(LAB, entry["zero_skill_run_freeze"]))
            self.assertFalse(freeze_record["official_bank_exists"])
            self.assertEqual(freeze_record["registered_skill_count"], 0)

    def test_b202_default_backward_compatibility(self):
        self.assertEqual(
            asset_paths.asset_path("original-agent"),
            asset_paths.asset_path("original-agent", case="b202"),
        )
        self.assertEqual(
            asset_paths.asset_path("generation"),
            asset_paths.asset_path("generation", case="b202"),
        )
        self.assertEqual(
            asset_paths.asset_path("snapshot"),
            asset_paths.asset_path("snapshot", case="b202"),
        )

    def test_b1_bank_registry_untouched(self):
        b1_registry = LAB / "data/manifests/sgb/b1/bank_registry.v1.jsonl"
        rows = [json.loads(line) for line in b1_registry.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        self.assertEqual(len(rows), 10)
        for row in rows:
            snap_manifest = within(LAB, row["manifest_path"])
            self.assertEqual(sha256(snap_manifest), row["manifest_sha256"])

    def test_batch01_repaired_candidate_loads_independently_without_mutating_group_a(self):
        batch01_b = LAB / "runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch01/B_Repaired_Candidate"
        for case in ("b201", "b202", "b203", "b204", "b205"):
            case_b = batch01_b / case
            manifest = read(case_b / "skills_manifest.json")
            freeze = read(case_b / "skill_freeze.json")
            self.assertEqual(sha256(case_b / "skills_manifest.json"), freeze["manifest_sha256"])
            self.assertEqual(len(manifest["packages"]), freeze["skill_count"])
            # Group A snapshot stays distinct from repaired B candidate root
            group_a = asset_paths.asset_path("original-agent", case=case)
            self.assertNotEqual(group_a.resolve(), case_b.resolve())
            self.assertEqual(
                len(read(group_a / "skills_manifest.json")["packages"]),
                freeze["skill_count"],
            )


if __name__ == "__main__":
    unittest.main()
