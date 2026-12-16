# B2 Batch-03

本目录包含 b211–b215 的源文驱动修复候选。

- `A_Original_ReadOnly/`：86个原始Skill及原始封存元数据，保持不变。
- `B_Repaired_Candidate/`：直接修复后的同UUID SkillBank。
- `source_documents/`：8份冻结源文档。
- `source_knowledge_rules/`：37条源文规则。
- `source_skill_mapping/`：本轮修改Skill到源文规则的99条证据映射。
- `audits/`：86 Skill清单、41项修复记录、b214覆盖缺口和准入矩阵。
- `repair_diffs/`：41份A→B完整Diff及汇总。
- `validation/`：资产完整性验证、43项离线规则不变量检查和负对照结果。
- `manifests/`：源文清单、技能清单和Batch03接续检查点。

**注意**：本批是修复候选，不是最终冻结的A/B实验输入。需先完成Codex独立语义终验。b214仍存在19个API函数和12条资源链接覆盖缺口。
