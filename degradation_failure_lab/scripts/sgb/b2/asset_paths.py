"""Resolve explicitly selected B2 assets on the host."""
import argparse
from pathlib import Path

from common import LAB, WORK, frozen_batch, read, require, within

CONFIG = LAB / "configs/sgb/b2_asset_paths.json"


def asset_path(asset, case=None):
    config = read(CONFIG)
    if asset == "repaired":
        require(case in config["repair"]["case_ids"], f"No frozen D bank for B2 case: {case}")
        path = within(LAB, config["paths"]["repair-archive"]) / "D_SkillBank" / case
        if not (path / "skills_manifest.json").is_file():
            raise FileNotFoundError(path / "skills_manifest.json")
    else:
        require(case is None, f"A case selector is only valid for repaired assets: {asset}")
        path = within(LAB, config["paths"][asset])
    if not path.is_dir():
        raise FileNotFoundError(path)
    return path


def generation_for_reporting(work, task, version, workspace_run):
    if Path(work).resolve() != WORK.resolve():
        return workspace_run
    config = read(CONFIG)["original"]
    if (task["case_id"], version, workspace_run.name) == (config["cohort_case_id"], config["version"], config["run_id"]):
        target = asset_path("generation")
        if not (target / "artifact_manifest.json").is_file():
            raise FileNotFoundError(target / "artifact_manifest.json")
        return target
    return workspace_run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", choices=("generation", "original", "snapshot", "original-agent", "repair-archive", "repaired"))
    parser.add_argument("--case", help="Required for repaired, e.g. b205")
    parser.add_argument("--work", type=Path, default=WORK, help="Absolute path of the B2 twenty-task workspace")
    args = parser.parse_args()
    require(args.work.is_absolute() and args.work.resolve() == WORK.resolve(),
            f"This B2 asset configuration requires the twenty-task workspace: {WORK}")
    cohort = frozen_batch(args.work)
    config = read(CONFIG)
    require(cohort["batch_id"] == config["batch_id"] and len(cohort["tasks"]) == 20, "Wrong B2 frozen cohort")
    print(asset_path(args.asset, args.case))


if __name__ == "__main__":
    main()
