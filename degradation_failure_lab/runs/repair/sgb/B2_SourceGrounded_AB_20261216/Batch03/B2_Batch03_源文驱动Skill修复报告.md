# B2 Batch-03 源文驱动 Skill 修复候选报告

**批次**：Batch-03（b211–b215）  
**报告日期**：2026-12-16  
**状态**：`REPAIRED_CANDIDATE_AWAITING_CODEX_INDEPENDENT_AUDIT`  
**实验调用**：模型 0 次；下游 Agent 0 次；Oracle 0 次；Git 提交 0 次。

## 1. 批次资产与完整性

本批从用户提供的 `sgb.zip` 中读取原始冻结快照和源文档，未重新运行 Anything2Skill。

| Case | 原始 Skill | 源文档 | 本轮修改 | 原样保留 |
|---|---:|---:|---:|---:|
| b211 | 2 | 1 | 2 | 0 |
| b212 | 54 | 1 | 21 | 33 |
| b213 | 15 | 1 | 7 | 8 |
| b214 | 4 | 4 | 4 | 0 |
| b215 | 11 | 1 | 7 | 4 |
| **合计** | **86** | **8** | **41** | **45** |

完整性核验结果：

- 8 份源文档均已复制并计算 SHA256。
- A 组 86 个原始 Skill 均与各自 `original_seal.json` 中的 SHA256 一致。
- A/B UUID 集合一致：86/86。
- 45 个未修改 Skill 与 A 组逐字节一致。
- 41 个修改 Skill 均有 A→B Unified Diff。
- 86 个 Skill 的 YAML frontmatter 均通过解析；ID 与 UUID 目录一致。
- B 组 `skills_manifest.json`、`skill_freeze.json`、`canonical_files.json` 哈希和文件清单一致。

详见 `validation/asset_integrity_verification.json`、`manifests/skill_inventory.csv` 与 `repair_diffs/repair_diff_summary.csv`。

## 2. 分任务修复内容

### 2.1 b211：康德《判断力批判》鉴赏判断

修改 2 个 Skill：

- 补全质、量、关系、模态四契机的边界，并保留“普遍可传达性/普遍有效性”等源文争议；补充§8对“玫瑰一般是美的”这一逻辑判断的区分。
- 补全§36论证的自由游戏机制、一般认知的主观条件、普遍可传达性推论，以及两难的两支。
- 区分§38正式演绎与§9、§22的预示；将Ameriks、Allison、Kalar、Gracyk等观点标记为评论者回应，不写成无争议结论。

### 2.2 b212：不同年级学校化学实验手册审查

修改 21 个 Skill，重点是隔离 Q1–Q4 不同年级/政策包，避免跨场景套用：

- Q1七年级规则：酸碱浓度、过氧化氢、漂白剂与氨水、乙醇火源、通风柜与禁止扇闻等要求限定在Q1，不补造“通风柜必须位于某个固定章节”的要求。
- Q2 Grade10：酸浓度≤0.5 M、加热≤40°C、每组气体≤0.5 L及District chart的HCl分级与PPE要求，只在Q2适用。
- Q3中学模块：酸浓度≤1 M、每组典型体积≤10 mL、>0.5 M腐蚀性酸不得加热、铜盐等重金属废液收集，不与Q2阈值混用。
- Q4 Grade8：丁腈手套及酸性废液中和/稀释要求只在Q4适用。
- 废液处置分别保留Q2 pH 6–8、Q3重金属危险废物收集、Q4中和并稀释后按区级政策处置，不作“一律排水”或“一律收集”的泛化。
- GHS标签在缺少适用SDS/地区分类依据时标记`UNKNOWN`；不将源文标签快照自动当成权威SDS。
- 修复部分安全检查通过即误报整项活动通过的示例；缺少必要信息时返回`NEEDS_MORE_INFORMATION`。
- 不编造漂白剂与氨水禁用实验的替代配方。
- 按源文给定70 g/mol复算锌的算术结果约0.160 L，纠正1.60 L的十倍数量级错误；常数本身的准确性另行标记待权威数据核验。

### 2.3 b213：仓储需求、货位、稳定性与风险代理

修改 7 个 Skill：

- 兼容源文请求包中明确带kg单位的`mass_kg`键；若`mass`与`mass_kg`冲突、单位不明或均缺失，硬停，不从其他字段推算质量。
- 保留需求数据截止日期，剔除截止日后的历史记录；源文未给出HIGH/MEDIUM/LOW数值阈值时，不自行编造分类阈值。
- 补全`STABILITY_WARN`状态，特别是Q6工程限值450 N·m与500 N·m未解决冲突的情况；不得把WARN改成OK。
- 不臆造力臂、倾覆系数或扭矩公式；只使用Agent C/工程资料明确给出的计算方法和参数。
- 明确Agent B必须为`PLACEMENT_SAFE`且Agent C必须为`STABILITY_OK`后，才允许调用Agent D。
- `STABILITY_FAIL`或`STABILITY_WARN`均硬停，不调用Agent D；最终风险分必须满足最大可接受值0.1及`RISK_LOW`要求。

### 2.4 b214：NeuroKit2 / MNE / Markov API 文档

修改全部 4 个现有 Skill：

- 仅保留冻结源文明确列出的8个microstates函数名称与模块路径。
- 删除源文未提供的函数签名、参数、算法、返回值、统计指标和调用流水线推断。
- 所有未由源文说明的API细节标记`UNKNOWN`，要求使用前查阅与当前安装版本一致的官方API文档。

**仍存在原始提取覆盖缺口**：

- `eeg.md`中的7个EEG函数和6个MNE函数，共13个API名称未被原始4个Skill覆盖。
- `markov.md`中的6个Markov函数未被原始SkillBank覆盖。
- `resources.md`中的12条资源链接未被原始SkillBank覆盖。

本轮没有擅自新增19个API Skill或复制12条外部资源，以免将“修复原始Skill”与“新增技能覆盖”混为一谈。该缺口单独记录在`audits/source_coverage_gaps.csv`，b214暂不具备完整源文覆盖准入条件。

### 2.5 b215：餐饮顾客状态通知与补偿

修改 7 个 Skill：

- 延迟计算采用实际告知顾客的承诺时间，不用内部看板的早期估计替换；Q5使用19:15对客承诺，而非19:13内部看板值。
- 对0–5、5–15、15–30、30+分钟档位保留当前场景政策；5、15、30分钟端点存在区间重叠且源文未规定优先级时，标记`POLICY_BOUNDARY_AMBIGUOUS`，不自行补成开闭区间。
- 保留Q7严重延迟时“可提供甜点、更高价值项目需经理批准”的场景例外，同时仍须升级经理。
- 厨房仅提供19:19–19:20区间时，不擅自选择端点作为精确ETA；重新核实，无法确认时标记`ETA_UNCONFIRMED`。
- 区分菜单问题、过敏/无麸质安全确认、订单修改：分别路由菜单/服务人员、厨师/经理、Order Taker/Orchestrator。
- 主通知流程区分ready-to-run、hit pass与到桌时间，并按当前订单场景政策处理补偿。
- 简单服务请求补入源文要求的`service_request_status=completed`标签。

## 3. 离线验证

`validation/verify_batch03_semantics.py`执行43项源文规则不变量检查，结果如下：

| 检查组 | 结果 |
|---|---:|
| B候选修复不变量 | **43/43 PASS** |
| A原始组对应修复不变量 | 0/43 PASS |
| 空文本负对照 | 0/43 PASS |
| 无关文本负对照 | 0/43 PASS |
| 定向缺陷回注检出 | **4/4** |

这些是离线文本不变量与反例回注检查，不等同于完整自然语言语义证明，也不能替代Codex逐Skill独立审计或真实下游Agent评测。

## 4. 尚未完成的工作与准入状态

本报告不把Batch-03标记为`READY_FOR_FROZEN_AB`，原因如下：

1. 45个未修改Skill仍需Codex逐项核查是否存在源文遗漏、错误泛化或跨Skill冲突；“字节未变”不等于“语义正确”。
2. b214仍有19个API名称和12条资源链接未被原始SkillBank覆盖，需要单独决定是否新增覆盖Skill，不能在本轮悄悄补入。
3. GHS分类缺少适用SDS的项目保留`UNKNOWN`，不得以模型记忆代替权威依据。
4. b215补偿阈值端点重叠及不同场景政策，需由独立审计确认保留的边界处理与源文一致。

各任务准入状态见`audits/batch03_admission_matrix.csv`。

## 5. 资产隔离与停止条件

- A组原始快照未修改。
- B组直接保留原始UUID，没有删除或新增Skill。
- 未覆盖Batch01、Batch02或其他批次目录。
- 未调用上游或下游模型，未运行真实下游Agent，未运行Oracle。
- 未提交Git。
- Batch04（b216–b220）未启动。

**下一步**：由Codex在本地对Batch03现有`B_Repaired_Candidate`进行独立语义终验；优先审计45个未修改Skill、b212跨年级规则、b213代理硬停顺序、b214覆盖缺口及b215补偿政策边界。不得重新生成SkillBank或创建重复版本目录。
