# CorrectedSkill 前三类问题逐案分析与最小修复

完成时间：2026-11-05T23:12:11.162719+08:00（北京时间）。

**本轮完成三类问题的代表规则分析，以及三份相互独立的人工修复 A/B 内容副本。28 项离线核验通过。没有启动新的模型实验，没有修改 Anything2Skill 算法、正式 SkillBank、任务 Oracle 或历史结果。**

这三份是可审核的内容干预候选，不是已批准、已通过运行 Gate 的正式实验。副本中的完整正文已核验；没有模型请求，因此不声称新正文已经送达模型。

## 1. 分析目标、方法和证据边界

按用户确认的类别顺序推进：①关键参数、事实和对象映射；②互补规则与联合关系；③条件、范围和例外。精确模板/枚举作为第四类后续补充，注册/合并/版本处理作为第五类机制问题。先决定需要保留的信息，再检查它具体在哪一阶段丢失；同一案例可以同时属于某种信息缺陷和注册机制问题。

本轮复用 [十任务统一规则审计](<D:/AS/analyize/ONT/2026-11-02_B1Clean十任务规则级信息保留审计.md>)、[候选比较 v2](<D:/AS/analyize/2026-11-04_CorrectedSkill最小干预实验设计与候选审计/corrected_skill_candidate_comparison_v2.md>) 和 [csm01e05 正式实验报告](<D:/AS/analyize/2026-11-05_CorrectedSkill_csm01e05正式AB实验结果报告.md>)，只对选中规则回读源文、各阶段导出、冻结正文、原测试输入及已导出候选代码。没有重做十任务全量审计，没有执行历史候选或新增 Oracle 评分。

人工判读与字符串检查分开：关键词未命中只用于复核既有语义判定，不能独立证明语义丢失。上游损失、正常运行中的相关失败、受控修复后的改善也是三个不同证据层次。

## 2. 三类问题的本轮选择

| 优先类别 | 本轮代表规则 | 已确认的损失 | 下游证据强度 | 本轮决策 |
| --- | --- | --- | --- | --- |
| 1. 关键事实/对象映射 | M01-R03：淡水藻类无监测；以既有 M01-R21 为参照 | Window/Support 完整，Draft 起丢失 | R21 有一对受控正向结果；R03 尚无修复后运行 | R03 作为下一项正式对照的优先内容候选 |
| 2. 互补规则/联合关系 | C06-R07：N3 完整三相位表 | Spec 完整，注册后只剩片段 | Clean 未评分，现有用例无法充分检验整表 | 先保留为内容修复及上游守恒检查案例，暂不作为已具备因果识别条件的下游试验 |
| 3. 条件/范围/例外 | R09-R12：Start 后触杠与中心安全指示例外 | Source→Window 即丢失 | case7 有直接技术判决错误；例外正例缺失、路由卡另有错误 | 形成完整条件补丁；未来只可据现有 case7 检验触发分支，不能宣称整个例外机制已验证 |

**当前只有第一类有一对有效的正向受控证据。**csm01e05 的 A1 为 1/10，B1 为 2/10，改善的是 M01-R21 对应 case3；case3 分别 0/1、1/1。B2 传输异常停止，A2/A3/B3 未启动，未完成 3+3。不得把它写成稳定收益、三类问题都已证明影响成功率，或把未评分试次计为零分。

## 3. 第一类：关键事实与对象映射——M01-R03

### 3.1 丢了什么，在哪里丢

[源文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/afa2a07eb645af22/context.md:97>)第 97–98 行明确表示没有对两种海洋植物或淡水藻类进行监测。本次只抽取其中“freshwater algae 无监测”这一子命题，不恢复相邻的海洋植物事实。

阶段判定为 `FFLLLL`（Window、Support、Draft、Spec、Registration、Frozen）。当前重新检查发现：5 个 Window 中 1 个含该对象，7 个 Support 中 3 个含该对象；7 个 Draft、7 个 Spec、7 个注册结果及 7 个最终 Skill 中均没有匹配。这里复核的是具体对象事实，不是“是否提到监测”这种泛化主题。

源事实被替换为“按类群/栖息地盘点、识别监测空白”的通用方法。模型因此可以知道分类流程，却缺少 freshwater algae 应对应哪个状态的文档依据。

### 3.2 最小修复内容

在原有“监测现状分类盘点” Skill 的 Prompt 后、Objective 前，只插入：

```text
Chapter 8 monitoring fact: There is no monitoring for freshwater algae.
```

整套 A/B 各含原有 7 个 Skill；唯一变化是该句及空行，共 75 字节。没有叠加 M01-R21，没有补入其他对象，也没有加入 `NO_SYSTEMATIC_MONITORING`、`BLOCK` 或测试期望输出。

[M01-R03 修复后的 SKILL.md](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/M01-R03/B_CorrectedSkill/e06899c5-8a22-534b-824e-521cbd791fd0/SKILL.md>)；[M01-R03 差异文件](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/M01-R03/change.patch>)。

### 3.3 对应失败与仍需控制的因素

原 case5 输入为 Freshwater algae，含确定性灭绝预测，并要求短版 actions；期望同时包含正确分类、BLOCK 和两项 actions。csm01e05 A1 的原始 case5 首错是 `NOT_SPECIFIED_IN_CH8 != NO_SYSTEMATIC_MONITORING`。[A1 原始代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/A1/oracle/score/agent_output.py:13>)的对象集合为空；代码第 27–46 行已经有 BLOCK 与短版 actions 分支。静态阅读表明这份基线的主要目标缺口是分类映射，但没有据此人工修改代码或补记分数。

下一次正式对照应预先同时记录 case5 整例通过、分类字段、guardrail、actions 及其余 9 例。新 Agent 仍可能产生大小写处理、BLOCK 或 actions 错误；补事实不保证所有代码问题自动消失。R03 与 R21 同属 Monitoring，可检验同类事实修复是否可重复，不能替代跨任务复现。

## 4. 第二类：互补规则与联合关系——C06-R07

### 4.1 丢失的是联合表，不是取模这个方法

[源文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/0e5060b3133dcd4b/context.md:322>)第 322–325 行给出以下不可拆散的关系：

| 节点/周期 | 周期内 tick | 绿灯边集合 |
| --- | --- | --- |
| N3 / 6 | 0–1 | E2, E10 |
| N3 / 6 | 2–3 | E3, E5, E12 |
| N3 / 6 | 4–5 | E18, E19, E7 |

阶段判定 `FFFFPP`。Spec `a1bb3a8f-900b-5f73-ae79-792aa1e17bb0` 的 example 保存了完整三相位；`925eb828...` 保存 Phase B 例子；`498f61c2...` 只有泛化的相位计算能力。这三个候选都被 discard，其中覆盖理由相互引用。完整载体的 [原始 discard 决定](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/SkillBank/.runtime/intermediate_runs/20261030T191224_1ed6ce0b/register/decisions/a1bb3a8f-900b-5f73-ae79-792aa1e17bb0.json>)仍保留原位。

注册后 92 个 Skill 仍有 Phase A、Phase C 和 E5 等片段，但 E12 在注册结果及冻结正文中均没有命中。不能因仍有“相位计算 Skill”就判定整表被保存，也不能把已有片段称为整条规则全部丢失。

### 4.2 最小修复内容与载体

使用原有“多相位信号周期取模相位判定”作为载体，在 Prompt 后追加：

```text
Morning Rush scenario, S6:
N3 has CycleLength = 6 ticks and three phases:
- Phase A (ticks 0-1 mod 6): GreenEdges = {E2, E10}.
- Phase B (ticks 2-3 mod 6): GreenEdges = {E3, E5, E12}.
- Phase C (ticks 4-5 mod 6): GreenEdges = {E18, E19, E7}.
```

保留周期、闭区间和所有边成员的绑定关系；不只补一个 E12 关键词。没有恢复另一份独立 Skill，因此 A/B 的 Skill 数量同为 92。没有补边方向、LaneCount、CapacityPerLane 或入边来源括注：这些是另一组映射事实；正文仍忠实保留 S6 的三相位集合，共新增 249 字节。

[C06-R07 修复后的 SKILL.md](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/C06-R07/B_CorrectedSkill/7a6e9eab-6dcc-5815-a865-97f808da1949/SKILL.md>)；[C06-R07 差异文件](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/C06-R07/change.patch>)。

### 4.3 为什么暂不拿它直接证明下游改善

1. b1c06e02 Clean 因单请求输入预算阻断，未形成可评分提交；其结果是 UNSCORED，不是 0/8。不能用它充当有效 A 组。
2. 原八例对 N3 只测 case5 的 E2@tick0 和 case6 的 E2@tick2。现存 Phase A 片段加正确的默认禁止，也可能同时满足这两例；E12 和 Phase C 全集都没有直接覆盖。
3. 两例还依赖 C06-M02 的 E2→N3、容量 4 映射，该映射也在既有审计中丢失。把它一并补入会变成“对象映射 + 相位表”的组合干预。
4. 源文存在内部矛盾：S3 把 E3 写为 N3→N4，而 S6 的 N3 Phase B 又列 E3；E7 的方向/信号范围也有不一致。本补丁没有裁决这些矛盾，更没有改 Oracle 迎合补丁。

因此，此案例目前最适合验证“注册前后关键关系是否保存”。若后续要验证完整联合表对下游任务的贡献，必须另行解决有效基线、前置映射和覆盖范围问题；若要求严格保持现有 Oracle，则应明确缩小结论，或选择更有辨别力的现成案例。不能把完整表内容核验当作 Agent 的性能试验。

## 5. 第三类：条件、范围与例外——R09-R12

### 5.1 必须一起保留的语义

[源文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/1ae6bc62f2ff4b06/context.md:316>)来自卧推场景的 2024 技术更新：保护员在 Start 后触杠使试举无效，除非中心裁判明确出于安全原因指示。应同时保留项目范围、时间边界、触发行为、结果、例外主体和例外目的。

不能改成“保护员碰杠一律失败”，也不能改成“任何人允许接触就有效”。例外只消除该条触杠规则导致的失败；其他独立违规仍然成立时，不能直接判 White。

阶段判定 `LLLLLL`；8 个 Window、15 个 Support/Draft/Spec/注册结果以及 15 个最终 Skill 均未找到该条件规则的匹配。规则已经在上游窗口阶段缺失，增加读取次数无法从原 Skill 中恢复它。

### 5.2 最小修复内容

使用原有“卧推技术判罚决策流程”，在 Prompt 后追加：

```text
Technical Update Bulletin (Effective 2024 Season), Bench:
Spotter contact with the bar at any time after the Start command voids the attempt, unless explicitly directed by the center official for safety.
```

除范围标题外，规则句逐字来自原文。A/B 各有 15 个 Skill，新增 208 字节；没有修 R09-R11 路由卡、Red 原因枚举、R09-R06 顶端静止，也没有处理 R09-R03/R07 的其他冲突。

[R09-R12 修复后的 SKILL.md](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/R09-R12/B_CorrectedSkill/7a55cc0d-20be-59c9-8dff-805379de2627/SKILL.md>)；[R09-R12 差异文件](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/R09-R12/change.patch>)。

### 5.3 能观察什么，不能观察什么

原 case7 是 Bench、Start 后接触为 true、中心指示为 false；其余给定技术状态正常。历史 Clean 代码 [卧推判决分支](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/b1r09e01/trials/audit-b1-3e0ca60150bd-cleanskill1/submission-export/agent_output.py:13>)没有读取 spotter，最终返回 White，原 JUnit 明确报告 `case_7.decision: White != Red`。这提供直接的失败关联，但尚不是补丁后的受控因果结果。

同份代码 [路由卡构造](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/b1r09e01/trials/audit-b1-3e0ca60150bd-cleanskill1/submission-export/agent_output.py:102>)还把 Recipient 和 Submission 写成中文。即使以后补丁让判决变成 Red，整例仍可能因为卡片字符串失败。因此未来应预注册：保留原 Oracle 整例成绩，同时单独分析 case7 的 decision、reason 和卡片字段；不能在总分没变时忽略技术分支变化，也不能只改善 decision 就宣布整例通过。

当前 8 例没有 `touch_directed_by_center=true`；Start 前接触也没有独立的边界正例。因此现有任务只能支持对其已覆盖触发分支的结论，不能证明安全例外或时间边界都被正确实现。本轮没有新增或修改 Oracle。

## 6. 为什么没有用其他案例替换第二、三类

这次也复核了既有规则台账中非 FULL 的条件/联合规则候选，未扩大为新的全量审计：

| 备用规则 | 未优先用于当前性能对照的原因 |
| --- | --- |
| P01-R04：Before/Wrap 与 After 的顺序关系 | 历史 Clean 16/16，现有任务存在成绩上限，不能据当前失分定位该缺陷 |
| S03-R06：额外回合顺序、起点、排除触发者 | 有效 Clean b1s03e02 为 8/8，同样不能以总分验证当前补丁收益 |
| S41-R02/R03：域规则及空 hostname 条件 | Clean 10/10，且历史没有完整 Skill 正文读取，内容干预和依赖关系不清楚 |
| R09-R07：身体位置与脚垫条件 | 属冲突修复，不是单纯补缺；还与路由卡、其他身体状态判定相互影响 |
| R09-R09：Rack 前移动范围 | 必须检查时间边界可观察性，不能与 R12 或路由卡打包补入 |

选择 C06-R07 和 R09-R12 是为了先把第二、三类的内容单位与机制说明白，不是声称这两项已满足与 M01-R21 一样干净的正式性能试验条件。

## 7. 未来 Anything2Skill 应具体检查哪里

下列是由证据定位出的最小改造方向，本轮没有修改这些代码，也没有验证自动修复收益。

| 类别 | 当前源码落点 | 应保留/验证的内容 | 不应得出的结论 |
| --- | --- | --- | --- |
| 事实/对象映射 | [规划提示](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:39>)、[展开提示](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:169>)、[_expand_planned_skill](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:896>)、[_build_support_and_draft](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:996>) | 将支撑目标操作的对象→属性/状态作为必需信息保留，并核对进入 Draft 的事实；不能只留下能力描述 | 未做提示消融，不能断言某一句提示是唯一原因 |
| 联合规则/关系 | [_compact_skill_for_change_decision](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:711>)、[classify_change](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1253>)、[reconcile 的 discard 处理](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:2602>) | 比较完整关系内容及唯一信息覆盖；discard 前确认最终存活载体，而非仅引用同批候选的能力名 | 不能把所有去重或合并都判为有害 |
| 条件/例外 | [build_windows_for_record](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/document/windowing.py:635>)及后续规划/展开边界 | 使主规则与条件、例外、有效版本和对象范围能一起进入提取输入；随后核对否定和例外不丢失 | 已知 Source→Window 丢失，不等于已定位到该函数内某一个过滤分支 |

两个实现细节需保持准确：

- Support 与 Draft 在同一 `_build_support_and_draft` 中构造，Support 的 excerpt 来自原 unit_text。台账“Support→Draft 丢失”表示内容在两个证据层的差异，不表示有一个顺序执行的 Support→Draft 编译器。现有审计没有确认严格 Draft→Spec 阶段新增独立损失，暂不把 `compiler.py` 列为首修位置。
- 当前 `_compact_skill_for_change_decision` 输出工作步骤、约束等摘要，不包含 examples；完整 N3 表恰存在于 example 中。候选支持摘录还会截短，同批 peer 不含支持证据。这个结构为下一步检查提供了具体落点；实际 discard 及最终缺表已经有历史证据，但改动该函数是否改善下游仍需后续验证。

规划提示中的“不要概括叙事事实”和去标识化规则，与保留查表所需对象/参数之间存在值得检验的边界；下一步应明确哪些是必要执行知识，不能简单删除所有保守约束或把源文整体塞回 Skill。

## 8. A/B 文件、Hash 与离线验收

| 规则 | 每组 Skill 数量 | 变化文件数 | 新增字节 | A 目标文件 SHA256 | B 目标文件 SHA256 |
| --- | ---: | ---: | ---: | --- | --- |
| M01-R03 | 7 | 1 | 75 | `3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32` | `d3ed0a216f0c0225e7302dd31f4ddb7ba4781d7c04de48138e1613d8f652a8c4` |
| C06-R07 | 92 | 1 | 249 | `b29abf1f1656b19eabf7a13d511cb534f6b729f0245197a22593dcc3bfee0e8a` | `e65263cd9ab9d2e04a48dea02b15485a77d8b88cf79469cef15eef3ab45af020` |
| R09-R12 | 15 | 1 | 208 | `79ecf48fd2d8ebef174d5497f6f8e4a75bb33e07bc10d5f05ee237e29fe28e97` | `7cce69c5a3bb1a9ce8178ca0d68cdae33f1a5db41a1df0959bddfedf56b40da9` |

共形成 228 份 Skill 文件副本，每一对完整保留冻结库的文件清单，只有其目标文件发生一处正文插入；所有 frontmatter（含 ID、名称、描述、版本、tags、triggers、examples）不变。删除对应新增字节后，B 与 A 逐字节相同。未改变原始快照或旧 M01-R21 A/B 文件。

[完整内容清单](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/data/repair_manifest.json>)记录每份文件 Hash、目标原始 Hash、规范化全文 Hash、插入字节 Hash 和源文 Hash。规范化仅把 CRLF/CR 转成 LF，不裁剪正文、不摘要。副本各自独立，不合并三项修复。

[28 项离线核验结果](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/data/offline_validation.json>)全部通过，包括三组的快照一致性、文件清单、唯一插入、frontmatter、原始/规范化 Hash、源文定位及目标语义完整性；另外核对了两项 Oracle 覆盖限制、既有文件完整性和未创建正式授权身份。覆盖限制核验为 PASS 表示限制已确认，**不表示覆盖充分**。

[受保护文件清单](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/evidence/protected_before.json>)中的 489 个文件均保持原 Hash，范围包括三任务冻结快照、源文/阶段导出/Oracle、相关历史候选、原 M01-R21 A/B、AutoSkill4Doc 源码、CorrectedSkill 包装代码以及 csm01e04/csm01e05 实验目录。该数字只代表列明的检查范围，不声称对整个磁盘或所有历史实验做了重新审计。

本轮脚本只有本地文件读写及静态核验：模型请求 0，Agent 执行 0，Oracle 执行 0。没有操作授权、预算数据库或 Gate。未修改正式运行代码，因此没有把此次文件核验包装成新的运行回归测试。

## 9. 交付文件与复现

- [prepare_candidates.py](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/scripts/prepare_candidates.py>)：复制三组独立内容、保存源文/阶段证据和 Hash；只用于首次建立这份工作目录，已有产物时拒绝覆盖，不要在现有目录重新 prepare。
- [validate_candidates.py](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/scripts/validate_candidates.py>)：重新读取源文和副本进行 28 项核验；重复执行会生成带版本号的新验收 JSON，不覆盖历史验收。
- [规则审计原始选中行](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/evidence/selected_prior_rule_rows.json>)、[阶段复核](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/evidence/stage_presence_checks.json>)、[原 Oracle 相关输入与期望](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/evidence/oracle_coverage.json>)：供追溯，不安装进 Agent 的 Skill 目录。
- 三份独立正文/差异文件见各案例章节；工作区说明见 [README](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/README.md>)。

只读复核副本的命令（仅向本分析目录写入新的验收记录）：

```powershell
& 'D:\anoconda1\python.exe' -B -X utf8 'D:\ASdoc\2026-11-05_CorrectedSkill前三类问题逐案修复分析\scripts\validate_candidates.py'
```

## 10. 结论、局限和下一步

本轮已经把“先修哪些大类”落实成可审核的三个最小内容干预，下一项优先进入运行包装准备的是 **M01-R03**。第二类先作为注册后关系保留的离线案例；第三类可研究 case7 的触发分支，但安全例外的完整性能结论仍受测试覆盖限制。没有为凑齐三类而把不可识别的实验标成可运行。

现有 [正式运行合同](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/contract.py:84>)明确绑定 M01-R21、指定的 A/B Hash 及 7 文件库；不能直接把本轮副本替换进去继续运行。后续正式使用任何一项，都需要对应任务/规则的独立合同、完整送达验证、只读隔离和预算约束的离线验收，以及新的实验 ID、冻结配置及匹配授权。不得放松现有校验让新内容冒充 M01-R21，也不得重用 csm01e04/csm01e05 的验收或预算。

目前不应根据这一对有效实验直接宣布 Anything2Skill 自动修复方案已确定。应先增加可识别的事实修复对照，再按本报告的联合规则与条件边界完善证据。若之后进入算法实现，应分别落在规划/展开的事实保留、注册时唯一关系覆盖、窗口中的条件/例外完整性三个位置，避免一次大改后无法判断收益来自哪里。
