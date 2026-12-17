# B2 Batch-04（b216–b220）源文驱动 Skill 联合修复与独立验收工作区

本目录为 B2 第四批次（`b216`–`b220`）的独立源文驱动修复、双向审计、离线对抗验证与实验前冻结工作区：

- `A_Original_ReadOnly/`：原始 Anything2Skill 冻结对照集（只读；`b217` 46、`b218` 7、`b219` 48；`b216`/`b220` 为 `FROZEN_ZERO_SKILL` 共 0 个已注册 Skill）。
- `B_Repaired_Candidate/`：基于源文档一次性联合修复后的 B 组候选（保留原 UUID 与数量守恒：修改 53 个、原样保留 48 个，`b216`/`b220` 维持零注册 Skill 不单边造假）。
- `source_documents/`：经 SHA256 核验的 5 份原始 `context.md`。
- `source_knowledge_rules/`：逐行抽取的 39 条源文原子知识规则（区分 `SUPPORTED` 与 `UNKNOWN`）。
- `source_skill_mapping/`：源文—规则—Skill 双向映射（292 条记录）。
- `repair_diffs/`：53 份 `A → B` 统一 diff 补丁。
- `audits/`：`batch04_admission_matrix.csv`、`knowledge_defects.csv`、`skills_101_audit.csv`、`source_coverage_gaps.csv`。
- `manifests/`：`source_documents_manifest.*`、`skill_inventory.csv`、`original_skill_inventory.json`、`batch04_handoff_checkpoint.json`、`batch04_sha256_manifest.json`、`SHA256SUMS.txt`。
- `validation/`：资产完整性与 55 项 A/B 语义及负对照验证脚本与结果。
- `final_verification/`：24 项全库跨 Skill 检查、9 项临时副本缺陷注入测试与零样本负对照独立验证脚本与结果。
- `B2_Batch04_源文驱动Skill修复与独立验收报告.md`：正式独立验收与准入报告。
