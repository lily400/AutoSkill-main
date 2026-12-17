# B1 七任务联合修复 SkillBank 归档（安全复制迁移）

**迁移日期**：2026-12-17  
**迁移原则**：仅从 `runs/eval/sgb/`、`runs/gen/sgb/` 与 `D:\ASdoc\` 原件执行**只读安全复制与 SHA256 核验**；原位置资产完整保留未删改。

---

## 目录结构

- `A_Original_ReadOnly/`：7 个 B1 任务的完整原始 A 组 SkillBank（共 **246** 个 `SKILL.md`）。
- `B_Repaired_Candidate/`：7 个 B1 任务的完整联合修复后 B 组 SkillBank（共 **246** 个 `SKILL.md`，其中 **13** 个已修改、**233** 个原样保留）。
- `staged_eval_subsets/`：对应联合修复 A/B 实验实际装载投喂的受控供给子集（共 **36** 对 `SKILL.md`）。
- `repair_diffs/`：全部 **13** 份已修复 Skill 的 `A → B` 统一 diff 补丁。
- `evidence/`：原始跨任务结果汇总（[08_全部任务真实实验结果汇总.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B1_JointRepair_7Tasks_20261213/evidence/08_全部任务真实实验结果汇总.csv)）、配对变化明细、源文证据映射与研究报告。
- `manifests/`：[b1_7tasks_summary.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B1_JointRepair_7Tasks_20261213/manifests/b1_7tasks_summary.csv)、[b1_modified_skills_diffs.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B1_JointRepair_7Tasks_20261213/manifests/b1_modified_skills_diffs.csv)、`b1_7tasks_sha256_manifest.json`、`SHA256SUMS.txt`。

---

## 7 个任务汇总清单

| 任务简称 | Task ID | 对应联合实验 Run ID | 完整库 Skill 数 | 实测投喂数 | 修改 Skill 数 | 历史实测用例结果（A → B） |
|---|---|---|---:|---:|---:|---|
| **Reviews** | `reviews_csv_conformance_validator_007` | `csp-20261210-reviews-joint-timeout90-replication` | 50 | 1 | 1 | `A=3/21 → B=17/21 (+66.7pp)` |
| **Referee** | `referee_attempt_decision_router_009` | `csp-20261210-referee-joint-pilot` | 15 | 10 | 3 | `A=0/24 → B=19/24 (+79.2pp)` |
| **Monitoring** | `monitoring_gap_brief_classifier_001` | `csp-20261210-monitoring-joint-pilot-journalfix` | 7 | 7 | 3 | `A=4/30 → B=13/30 (+30.0pp)` |
| **Capacity** | `capacity_aware_edge_admission_controller_006` | `csp-20261213-capacity-geometry-exploration-journalfix` | 92 | 8 | 1 | `A=1/16 → B=7/16 (+37.5pp)` |
| **Scrapy050** | `scrapy-task-050` | `csp-20261213-scrapy050-joint-regression-journalfix` | 8 | 3 | 2 | `A=22/24 (2/3) → B=24/24 (3/3)` |
| **Scrapy041** | `scrapy-task-041` | `csp-20261213-scrapy041-joint-regression-journalfix` | 53 | 3 | 1 | `A=30/30 (3/3) → B=30/30 (3/3)` |
| **Pydantic001** | `pydantic-task-001` | `csp-20261213-pydantic001-joint-regression-journalfix` | 21 | 4 | 2 | `A=15/48 (0/3) → B=35/48 (1/3)` |
| **合计** | 7 个 B1 任务 | — | **246** | **36** | **13** | — |
