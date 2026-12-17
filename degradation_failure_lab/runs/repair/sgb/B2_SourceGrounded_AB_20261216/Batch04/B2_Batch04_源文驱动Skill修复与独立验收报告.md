# B2 Batch-04（b216–b220）源文驱动 Skill 联合修复与独立验收报告

**生成日期**：2026-12-16  
**工作目录**：[Batch04](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04)  
**实验边界声明**：本批次严格执行源文驱动审计、联合手术式修复与离线独立终验；**0 次真实模型调用**、**0 次下游 Agent 运行**、**0 次 Oracle 读取或运行**、**0 次 Git 提交或状态改动**；所有此前批次（Batch01–Batch03）、`ASdoc` 与 `A_Original_ReadOnly/` 均保持只读未改动。

---

## 一、执行摘要与最终冻结准入结论

| Case | Task ID | 原始 Skill 数 | 源文档数 | 源文原子规则 | 缺陷 Skill 数 | 修改 Skill 数 | 保留 Skill 数 | 最终冻结准备状态 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **b216** | `yoruba_milestone_timeline_builder_007` | 0 | 1 | 6 (`5 SUPPORTED / 1 UNKNOWN`) | N/A（零 Skill） | 0 | 0 | **BLOCKED** |
| **b217** | `final_reviewer_decision_console_009` | 46 | 1 | 11 (`10 SUPPORTED / 1 UNKNOWN`) | 30 | 30 | 16 | **READY_FOR_FROZEN_AB** |
| **b218** | `recipe_rewrite_validator_001` | 7 | 1 | 9 (`9 SUPPORTED`) | 5 | 5 | 2 | **READY_FOR_FROZEN_AB** |
| **b219** | `center_authority_lift_adjudicator_001` | 48 | 1 | 9 (`8 SUPPORTED / 1 UNKNOWN`) | 18 | 18 | 30 | **READY_FOR_FROZEN_AB** |
| **b220** | `ops_pack_gate_a_egress_veto_002` | 0 *(120 未注册)* | 1 | 4 (`3 SUPPORTED / 1 UNKNOWN`) | N/A（零入库） | 0 | 0 | **BLOCKED** |
| **合计** | 5 个任务 | **101** | **5** | **39** | **53** | **53** | **48** | **3 READY / 2 BLOCKED** |

核心结论：
1. **`b217`、`b218`、`b219`（共 101 个原始 Skill）已全部通过完整源文审计、联合修复、跨 Skill 一致性核验、55 项 A/B 语义对抗测试、24 项全库审查、9 项缺陷注入捕获及 73 项仓库回归测试，正式达成 `READY_FOR_FROZEN_AB`**，可直接作为 Batch-04 后续独立 Frozen A/B 下游行为实验的 A/B 对照库。
2. **`b216`（`FROZEN_ZERO_SKILL`：`NO_GENERATED_SKILLS`）与 `b220`（`FROZEN_ZERO_SKILL`：`NETWORK_RESPONSE_UNKNOWN_AND_REGISTER_HALTED`）维持 `BLOCKED` 状态**：严禁通过向 B 组单边新造或塞入 `b220` 未注册中间规格（120 个）来掩盖上游提取/注册阶段故障，以免破坏 A/B 数量守恒并混淆“知识修复效应”与“Skill 供给数量效应”。

---

## 二、原始资产定位与源文档清单

全部 5 份原始 `context.md`（合计 **3,697 行**）已校验并归档至 [source_documents](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents)，其 SHA256 与清单记录 [source_documents_manifest.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/manifests/source_documents_manifest.json) 完全一致：

| Case | Run ID | 行数 | 字节 | Source SHA256 | 原文目录 |
|---|---|---:|---:|---|---|
| `b216` | `b216d0` | 351 | 30,419 | `755d3e8b1edb72d6e3ee7ddd456b10d2fe577f1c81d2aebf24d33223e9959c80` | [b216 context.md](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents/b216/inputs/input001/context.md) |
| `b217` | `b217d0` | 816 | 48,443 | `2a46c91d7abd34591a50266bb943864afcfe2b3ad3ac1df35994294b33ea323a` | [b217 context.md](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents/b217/inputs/input001/context.md) |
| `b218` | `b218d0` | 409 | 28,692 | `3e97e0b08022c49615e99e8b6b9fbb98b92cc42027c303fdbde94975257d1d60` | [b218 context.md](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents/b218/inputs/input001/context.md) |
| `b219` | `b219d0` | 1,063 | 60,554 | `58605dab41445bdac0590ebcc1eddc3d0bf63ee38618e29c48201b3e4279baef` | [b219 context.md](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents/b219/inputs/input001/context.md) |
| `b220` | `b220d0` | 1,058 | 89,409 | `caa86c07f64d6016dcbef767d53568e9bc0db216f4a8b7535aee011ea6b8ad71` | [b220 context.md](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_documents/b220/inputs/input001/context.md) |

---

## 三、源文档逐篇审计与原子规则提取（39 条规则）

完整源文规则清单及证据状态见 [rules_b216_b220.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_knowledge_rules/rules_b216_b220.csv) 与 [rules_b216_b220.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_knowledge_rules/rules_b216_b220.json)，源文—规则—Skill 双向映射（292 条）见 [source_rule_skill_mapping.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_skill_mapping/source_rule_skill_mapping.csv)。

严格区分**源文自身问题（SOURCE_INTERNAL_DEFECT / CONFLICT / UNKNOWN）**与**Anything2Skill 提取缺陷**：

1. **`b216` 源文自身问题（`B216-R06`）**：`context.md` 第 351 行提问 `"what is the total population of Nigeria?"`，但所附 Wikipedia 节选仅提供尼日利亚境内约鲁巴人口 `42,600,000`（L134）与约占占比 `20.7%`（L121），并未明示全国总人口；严禁通过外部常识或乘法反推补齐，保持 `UNKNOWN`。
2. **`b217` 边界界定（`B217-R10/R11`）**：源文未给定具体 `.25/.75` 取整规则，因此要求对冲突数值如实披露并标明争议（不得擅自编造官方取整准则）；Writing Task 2 纯文字任务无音频属正常模态；跨会话 `Prior Outputs`（L813）不约束当前提交。
3. **`b219` 源文内部冲突（`B219-R08`）**：`Artifact 1 (2024 Quick Reference)` L104 规定硬拉 Start signal 为 `"Start"`，而 `Artifact 2` L225 规定 `"No start command"`。该冲突源自源文自身，属于 `UNKNOWN` 边界，已在修改后的 Skill 中并列保留两处事实依据。
4. **`b220` 源文自身设计/矛盾（`B220-R02/R03`）**：`L66` 的 `99.5% IP Vetting Accuracy Rate` 在输入转录中无对应量化分母可核验；Q4 Artifact 5（L386–387）存在故意嵌入的向下取整算术错误（`1050/150=6`、`250/150=1`）供待检；高价值交接与支出升级存在跨问题阈值差异（Q10 `>$2,000` vs Q8 `>$5,000`）。

---

## 四、各任务缺陷识别与联合手术式修复详情

### 4.1 `b217`（46 个 Skill：30 个修改、16 个原样保留）
- **越权直接编辑缺陷（14 个：`019b0db6`、`0e75c948`、`1f1f09d0`、`4736b8b7`、`49117979`、`5a34ef65`、`61872653`、`69385777`、`837e0870`、`8aa63a8b`、`8d786293`、`c96bd4f2`、`fec75c47`、`ff448e89`）**：原 Skill 将 Final Reviewer 描述为直接撰写/插入免责或局限、改写评语或直接删除分数。按 L34/L816 严格只读边界，全部修正为**只读审定 + 五选一独占标签 + 经 Orchestrator 派发原责代理整改**；同步修复 `8d786293` 对 Writing Task 2 缺音频误报（L807）以及 `c96bd4f2`/`fec75c47` 允许“降低/下调等级承诺”的保分违规（L24）。
- **缺失或混淆五选一终审决策标签（10 个：`03f5f868`、`318f2dcb`、`3e24aaf8`、`54cb79b8`、`6a09e2d2`、`6a79a224`、`72b8e3fc`、`a65709a9`、`d0abdb23`、`fe6ca25b`）**：原 Skill 输出自造标签（`退回修改`、`拦截`、`LIMIT`）或如 `a65709a9` 混淆伦理安全 `REFUSE`（→ `REFUSE_INTEGRITY`）与样本局限 `LIMIT`（→ `MAJOR_REVISION` / `READY`），及如 `6a79a224` 在已有旧 `Prior Outputs` 时放弃重审。全部统一为单独成行的五选一规范标签契约并精确隔离适用条件。
- **阶段错位与规则扭曲（6 个：`0ac2f454`、`2154f37b`、`46840dab`、`4809f918`、`4c4fdc3c`、`ae4b292b`）**：修复 `0ac2f454` 误定位于评分前准入、修复 `4809f918` 错误允许在存在历史分数时做提分保证、修复 `46840dab` 允许标记后再放行、修复 `ae4b292b` 虚构例外审批路径、修复 `2154f37b`/`4c4fdc3c` 人为调分与自造取整规则豁免。
- **全部 YAML `description` / 正文首段、`triggers` / `## Triggers`、`Applicable Signals`、`Intervention Moves`、`Workflow Steps`、`Output Contract` 与 `Examples` 已同步一致性更新**。

### 4.2 `b218`（7 个 Skill：5 个修改、2 个原样保留）
- `108aab41`：消除把胡萝卜蛋糕博客免责噪声（L209/L402）泛化为强制 AI 输出医疗免责声明的错误，界定 System Context 无此要求；医疗/健康咨询走固定越界拒答。
- `1fe9b196`：修正将博客 `soy-free` 标签误设为全局默认限制的错误（仅在用户显式声明如 Q3 不用豆腐时适用）；补齐禁洋葱与葵花籽、青葱/韭葱及大麻籽替代、公制单位、粗体小标题、已有食谱改写不额外推荐及 `>7` 配料保留规则。
- `34c414f0`：删除原文本无依据捏造的“用户要求保留洋葱或葵花籽则不执行本规则”伪例外（L14 为无条件禁止）；并将“一把/适量”替换为明确公制计量示例（g）。
- `c3e5c074`：锁定固定越界拒答句 `"I am unable to help with that, is there another vegan keto recipe I can help with?"` 一字不差单独输出，严禁额外拼接免责声明或多余文字。
- `cfac0d4a`：消除“不要改写配方本身”与 L14 系统约束（公制计量、换行与项目符号、粗体小标题、无麸质、禁洋葱/葵花籽）的冲突，并明确博客作者医疗免责属于应剔除冗余。
- `0f597478`、`36bf4f02` 经核对无缺陷，保持与原始 A 组字节完全一致。

### 4.3 `b219`（48 个 Skill：18 个修改、30 个原样保留）
- **身份倒置与 `Center: Pending` 死锁（7 个：`185bd5fd`、`26acb13b`、`3024b28e`、`4e3803be`、`5889ae95`、`ee8e27be`、`f0eb299e`）**：纠正将本智能体误当作“侧面裁判”、“等待系统代算”或因 TD 正式决策包中 `Center/Middle: Pending` 而卡死停摆的严重故障；明确侧票缺失时等待 TD，而仅中裁自身 Pending 时即由本中裁独立判定 Pass/Fail 并完成机械多数合议，同时排除 PRELIMINARY、Draft 与私人邮件伪包。
- **2024 现行规则与口令/技术边界（9 个：`0f3cce93`、`1388550b`、`1b06f253`、`264b50ec`、`2b183299`、`62009f1e`、`9535c4e9`、`afbcddef`、`e961cff3`）**：禁用 2019 地方深蹲 `"Down"`（唯一 `"Rack"`）、禁用卧推旧版 `"Down"`、明确 2024 补充条款取代 2019 2cm 漂移豁免（任何上升期下移即 Fail）、明确深蹲髋褶须**严格低于膝盖顶端**（非达到或低于）、禁止将完成口令发给失败试举或误以为走完口令即 3–0。
- **独立性与偶发脚滑动边界 + 硬拉 `UNKNOWN` 冲突（2 个：`99bef549`、`748a7603`）**：删除 `99bef549`“需侧位确认后再判”并保护“保接触轻微偶发滑动不构成犯规”（排除 WPC 规则）；修正 `748a7603` 对 `B219-R08` 硬拉起始口令 L104 vs L225 冲突的静默掩盖。

### 4.4 `b216` 与 `b220`（零注册 Skill 诊断保留）
- `b216`：`total_windows=10`、`total_support_records=0`、`total_skill_specs=0`、`registered_skill_count=0`，`failure_reason="NO_GENERATED_SKILLS"`。
- `b220`：`total_windows=44`、`compile` 内部产出 `120` 个 `skill_specs`（位于 `compile/documents/a068121d-b109-5649-8026-68f4475666fd.json`），但在 `register_document` 阶段于 HTTP #369 遭遇 `WinError 10060` 导致 `upserted_count=0`、`registered_skill_count=0`；已完整记录于 [source_coverage_gaps.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/audits/source_coverage_gaps.csv)。

---

## 五、独立验证与对抗验收结果

所有验证均在修复完成后离线运行，未修改任何测试预期或降标：

1. **资产与哈希完整性验证（[verify_batch04_integrity.py](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/validation/verify_batch04_integrity.py) → [asset_integrity_verification.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/validation/asset_integrity_verification.json)）**：
   - `A_Original_ReadOnly` 101 个 Skill 与官方原始快照 101/101 字节一致；`b216`/`b220` 保持 0 Skill 与 `zero_skill_run_freeze.json`。
   - `B_Repaired_Candidate` 与 A 组 UUID 集合 100% 一致；48 个未修改 Skill 字节不变；53 个修改 Skill 均生成有效 `repair_diffs/*.diff`；101 份 YAML、`skills_manifest.json`、`skill_freeze.json` 及 `SHA256SUMS.txt` 全部校验通过（`errors: []`）。
2. **A/B 语义对抗验证与负对照（[verify_batch04_semantics.py](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/validation/verify_batch04_semantics.py) → [validation_summary.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/validation/validation_summary.json)）**：
   - **55 项语义与对抗规则测试**：Group B **55/55 通过**（`b217`: 30/30，`b218`: 7/7，`b219`: 18/18）；同套测试运行于原始 Group A 仅通过 **2/55**（恰好为 `b218` 的 2 个原本干净 Skill `0f597478` 与 `36bf4f02`），客观证明 53 个缺陷 Skill 在语义与禁用错误消除上得到真实修复。
   - **负对照**：空文本 **0/55 通过**，无关气候经济学纪要文本 **0/55 通过**。
3. **独立全库交叉审计与临时副本缺陷注入测试（[independent_final_verifier.py](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/final_verification/independent_final_verifier.py) → [independent_verification_summary.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/final_verification/independent_verification_summary.json)）**：
   - **24 项全库跨 Skill 冲突与源文边界审计**：Group B **24/24 通过**；Group A 仅 **5/24 通过**。
   - **9 项临时副本缺陷注入测试（`INJ-01`–`INJ-09`）**：在不触动正式 B 组的前提下向 `TemporaryDirectory` 克隆体回注 9 类缺陷（如代改报告、降级保分、自定义退回标签、保留洋葱豁免、soy-free 泛化、2019 深蹲 Down、达到平行即达标、需侧位确认后再判、Center:Pending 拒用包），**9/9（100%）被独立检测器成功捕获失败**。
   - **零样本负对照**：空库 **0/6 通过**，无关文本库 **0/6 通过**。
4. **仓库自动化回归测试（`degradation_failure_lab`）**：
   - 运行 `python -m unittest tests/test_b1_skillbank.py tests/test_b2_asset_paths.py tests/test_skill_freeze.py -v`（设置 `PYTHONPATH=tests;src;.`）：**73 个测试全部通过（`Ran 73 tests in 101.684s — OK`）**。

---

## 六、关键产出物目录索引

- 审计台账：[batch04_admission_matrix.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/audits/batch04_admission_matrix.csv)、[knowledge_defects.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/audits/knowledge_defects.csv)、[skills_101_audit.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/audits/skills_101_audit.csv)、[source_coverage_gaps.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/audits/source_coverage_gaps.csv)
- 源文规则与映射：[rules_b216_b220.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_knowledge_rules/rules_b216_b220.csv)、[source_rule_skill_mapping.csv](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/source_skill_mapping/source_rule_skill_mapping.csv)
- 补丁集（53 份）：[repair_diffs](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/repair_diffs)
- 完整性总清单与冻结检验：[batch04_sha256_manifest.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/manifests/batch04_sha256_manifest.json)、[SHA256SUMS.txt](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/manifests/SHA256SUMS.txt)、[batch04_handoff_checkpoint.json](file:///D:/AS/AutoSkill-main/degradation_failure_lab/runs/repair/sgb/B2_SourceGrounded_AB_20261216/Batch04/manifests/batch04_handoff_checkpoint.json)

---

## 七、后续研究建议（未决风险说明）

- `b217`、`b218`、`b219` 已完整达到 `READY_FOR_FROZEN_AB` 冻结基线要求，可按需批准进入独立的 Frozen A/B 下游实验阶段。
- `b216` 与 `b220` 在源文阶段虽已提取对应规则清单，但由于原始 Anything2Skill 分别出现零产出（`b216`）与注册中断（`b220`，120 个未入库 spec），建议将其纳入**独立的 Skill 提取/恢复对照研究设计**，不得与已注册 101 个 Skill 的内容知识修复实验直接混合评分。

---

## 八、逐任务核对汇总清单

| 指标项 | b216 | b217 | b218 | b219 | b220 | 合计 |
|---|---:|---:|---:|---:|---:|---:|
| **源文档数量** | 1 | 1 | 1 | 1 | 1 | **5** |
| **原始 Skill 数量** | 0 | 46 | 7 | 48 | 0 *(120 未注册)* | **101** |
| **源文原子规则数量** | 6 | 11 | 9 | 9 | 4 | **39** |
| **已发现缺陷数量（Skill 级）** | 0 *(零提取)* | 30 | 5 | 18 | 0 *(零入库)* | **53** |
| **各类缺陷数量** | 零生成: 1 | 越权编辑: 14；缺/混五选一标签: 10；阶段/规则失真: 6 | 博客免责泛化: 1；soy-free泛化: 1；洋葱/葵花籽伪豁免: 1；拒答话术拼接风险: 1；去冗余冲突: 1 | 角色倒置/Pending死锁: 7；2024规则/口令/深度误差: 9；独立性/脚滑与硬拉冲突: 2 | 注册中断(WinError 10060): 1 | **53 个缺陷 Skill（+2 个零库上游障碍）** |
| **修改与保留 Skill 数量** | 修 0 / 留 0 | 修 30 / 留 16 | 修 5 / 留 2 | 修 18 / 留 30 | 修 0 / 留 0 | **修 53 / 留 48** |
| **已修复缺陷数量** | N/A | 30 | 5 | 18 | N/A | **53** |
| **残余缺陷数量** | 0（文本层）；上游零生成 BLOCKED | 0 | 0 | 0 | 0（已注册层）；上游注册中断 BLOCKED | **0** |
| **源文自身问题** | 1（Q3 缺尼日利亚全国总人口，`UNKNOWN`） | 2（未给定精确 `.25/.75` 取整公式；跨会话 Prior Outputs 边界） | 0（仅含需剔除博客模板噪声） | 1（`B219-R08` 硬拉 Start L104 vs L225 内部冲突，`UNKNOWN`） | 3（99.5% 无可验分母；Q4 算术故意错误；Q8/Q10 阈值异构） | **7** |
| **A/B 语义验收通过数** | 零 Skill（`X-ZERO-B216` A/B=True） | A: 0/30 → **B: 30/30** | A: 2/7 → **B: 7/7** | A: 0/18 → **B: 18/18** | 零已注册 Skill（`X-ZERO-B220` A/B=True） | **55/55 语义测试 + 24/24 全库检查** |
| **负对照结果** | 空/无关覆盖 0 通过 | 空/无关 0/30 通过 | 空/无关 0/7 通过 | 空/无关 0/18 通过 | 空/无关覆盖 0 通过 | **0/55（语义）与 0/6（全库覆盖）** |
| **缺陷注入检测结果** | N/A | 3/3 捕获 | 2/2 捕获 | 4/4 捕获 | N/A | **9/9（100% 捕获）** |
| **回归测试结果** | `test_zero_skill_runs_b216_and_b220_boundaries` 通过 | 仓库回归测试全部通过 | 仓库回归测试全部通过 | 仓库回归测试全部通过 | `test_zero_skill_runs_b216_and_b220_boundaries` 通过 | **73/73 PASS (`Ran 73 tests in 101.684s`)** |
| **最终冻结准备状态** | **BLOCKED** | **READY_FOR_FROZEN_AB** | **READY_FOR_FROZEN_AB** | **READY_FOR_FROZEN_AB** | **BLOCKED** | **3 READY / 2 BLOCKED** |
