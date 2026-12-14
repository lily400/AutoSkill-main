# Reviews R07-R08 动态 Issue 描述与首错规则人工修复验证准备报告

2026-12-05 · 北京时间

**R07-R08 的可验证缺陷是动态 Issue 描述规范丢失。** 原文规定 Issue 应说明具体问题，并提供缺列及大小写错误示例。首错选择和多错优先级由公开任务指令明确规定。源文档没有给出冲突时的选择规则，七个正式用例也没有多错竞争。已修正研究队列的分类，并将这部分优先级单列为不可从本轮实验验证。单变量修复与零模型验收已完成，阶段状态为待人工审核。 [原文详细证据](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/evidence/source_evidence.json>) · [最新缺陷验证队列](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/knowledge_defect_validation_queue.json>)

## 1. 恢复 R07-R07 结果与共同基线

复核了上一轮报告、正式合同、A/B Skill、逐请求日志、两组 Agent 轨迹、候选代码、绑定 Oracle 分数及独立诊断，也核对了最新检查点登记的 Monitoring、Referee 和 Capacity 有效证据的 Hash。上一轮 A 为 1/7，B 为 2/7。case2、case3 固定模板及 Issue 插槽均从 0/2 改善到 2/2，动态 Issue 与正式期望逐字匹配仍为 0/2。case6 新增通过。case2 的整表行数从 0 变为 20。五次真实请求均确认完整送达对应 Skill，已结束的历史合同继续独立归档。 [R07-R07 真实结果报告](<D:/AS/analyize/2026-12-05_Reviews_R07-R07精确错误模板人工修复真实AB实验结果报告.md>) · [R07-R07 结构化证据](<D:/ASdoc/2026-12-05_Reviews_R07-R07精确错误模板人工修复真实AB实验结果/data/reviews_r07r07_live_evidence.json>) · [R07-R07 最终检查点](<D:/ASdoc/2026-12-05_Reviews_R07-R07精确错误模板人工修复真实AB实验结果/data/research_checkpoint_after_reviews_r07r07_live_ab.json>) · [上一轮正式合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/skill_use_contract.json>)

B 的真实首轮请求 `cs-1205-r07r07-b/request/1` 完整送达模板修复版，其响应写入的代码定义了 `ERROR_TEMPLATE`，第 30 行调用 `format(issue=issue)`。第 59 行用通用缺列短语拼接列名，第 67 行用通用枚举提示拼接实际值。动态 Issue 的措辞来自 Agent 的实现选择。它能指出缺列与大小写问题，但原始 Skill 及模板修复版都没有给出上面两个源文示例。这样可以解释模板已恢复、消息仍不逐字匹配的现象，同时保留本轮需要检验的因果假设。 [上一轮 B 真实请求响应日志](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/trials/cs-1205-r07r07-b/p1-observer/p1-skill-use.jsonl:10>) · [B 模板定义](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/outcomes/B/oracle/score/agent_output.py:19>) · [B 缺列措辞](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/outcomes/B/oracle/score/agent_output.py:59>) · [B 枚举错误措辞](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/outcomes/B/oracle/score/agent_output.py:67>) · [B 官方绑定完整输出](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261205-reviews-r07r07-pair/outcomes/B/oracle/score/envelope.json>)

## 2. 原文支持范围

| 知识 | 依据与范围 | 本轮处理 |
| --- | --- | --- |
| Issue 指出具体问题 | 第 324 行写明 `Specific problem`，其后的 `e.g.` 引入两个示例 | 恢复动态 Issue 的描述职责 |
| 缺列 | 第 313 行要求齐全，第 324 行通过示例给出具体实际列名与 `Missing column '<列名>'` 的表达 | 从源文件逐字提取该示例，说明应使用实际列名 |
| 非法分类值 | 第 314–317 行给出三个字段的合法小写值。第 324 行示例表达原始值 `Yes`、列名 `is_sportswear` 和期望小写 `yes` | 恢复原始值、实际列和小写说明。其他列可沿用这种描述方式，逐字形式按各例独立观察 |
| 首错与优先级 | 第 312–318 行是编号检查清单。第 324 行没有说明在并发错误中选谁。全文及后续任务情景要求说明阻塞问题，均未指定竞争错误的选取顺序 | 作为源知识标记为未获支持，排除出治疗变量 |
| 公开任务实现 | `instruction.md` 第 26–28 行明确首个问题以及缺列、枚举、行数的优先级。`runtime-note.md` 第 6 行规定 `details.invalid_values` 只保留首个异常记录并按 SOP 列顺序检查 | 两组共同获得相同指令，作为公开任务契约保留 |
| 整表行数 | 公开输出接口包含 `details.row_count`，源码流程中已经有至少 20 行的校验要求 | 观测全表行数的实现变化，保持本轮 Skill 补丁仅涉及 Issue |

源文件共 1,296 行，已核对后续情景、验证条款及内嵌对话。将示例归纳为适用于实际字段及值的描述方式有原文支持。把举例中的顺序解释为错误优先级，或把同一逐字格式强制推广到每个枚举列，超出了源证据。 [CSV 验证及 Issue 原文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/a7c35d46270a607f/context.md:304>) · [公开首错契约](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/instruction.md:26>) · [公开运行补充](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/runtime-note.md:6>)

## 3. 生成链路与首次损失

| 阶段 | 观测 | 实际文件和位置 |
| --- | --- | --- |
| Source | 两个完整 Issue 示例都在第 324 行。源文件与 b1r07g02 生成输入的 SHA256 一致 | [原文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/a7c35d46270a607f/context.md:324>) |
| Ingest | `text_units.text`、文档 `raw_text` 和对应 section 均包含两个示例。与源文本只差文末换行 | [导入全文记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/ingest/result.json:61>) |
| Window | 全部 50 个实际 Window 及其元数据检索均无两个完整示例。相关窗口 `3fe5ea0e-b518-5810-9e7a-347c5ce7676e` 留下列、合法值和 20 行要求，截在 “If invalid, respond to orchestrator” | [实际窗口](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/ingest/result.json:1645>) |
| Support | `86db8088-91b5-5300-8813-184cdfdf54b9` 的证据摘录等于该 Window。136 条 Support 中无两个目标示例 | [支持证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/extract/documents/58b50bb6-8f3b-5ba8-869c-6cdf73a2a167.json:3597>) |
| Draft | `16c5794e-e5bd-529b-af4b-42a615bc5042` 将输出概括为明确错误反馈。其另有“other”为非法值的通用例子，未保留缺列及 Yes 大小写示例 | [专项 Draft](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/extract/documents/58b50bb6-8f3b-5ba8-869c-6cdf73a2a167.json:15661>) |
| SkillSpec | 目标 UUID 关联上述 Support 与 Draft，保留校验知识与泛化错误输出 | [编译产物](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/compile/documents/58b50bb6-8f3b-5ba8-869c-6cdf73a2a167.json:31395>) |
| Registration | 目标记录执行 `create`，注册前后 `skill_body` 相同。此次缺陷在注册前已存在 | [注册变更记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/b1r07g02/SkillBank/.runtime/intermediate_runs/20261029T203916_0bf41462/register/documents/58b50bb6-8f3b-5ba8-869c-6cdf73a2a167.json:10840>) |
| 最终 Skill | 第 78 行仍要求清晰反馈。六列、枚举和最低行数要求存在，50 份冻结 Skill 中均未检出两项动态示例 | [冻结原始专项 Skill](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/_snapshots/b1r07g02/skills/d8e1a2f1-96fe-58b6-8835-436bbfd6874e/SKILL.md:78>) |
| Agent | 真实送达的是缺少动态示例的 Skill 版本。模板恢复后模型生成了实际字段和值，但采用自己的表达 | [真实执行证据](<D:/ASdoc/2026-12-05_Reviews_R07-R07精确错误模板人工修复真实AB实验结果/data/reviews_r07r07_live_evidence.json>) |

**首次可定位的损失发生在 Ingest → Window。** 相关 Window 的字符跨度为 13,142–13,693，原文的 Issue 行从导入文本偏移 13,797 开始。严格模式代码包含候选分组、区间截短及覆盖过稀时回退。现有记录能确定该行未进入产出的 Window，无法把这一次缺口细分归咎于分组或长度截短中的某一步。Draft 泛化是后续放大环节。完整 Hash、偏移及产物定位均已登记。 [生成链完整 Hash 与归因](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/evidence/generation_chain_audit.json>) · [严格窗口构建代码](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/document/windowing.py:678>)

## 4. 单变量补丁和验证边界

A 直接复制上一轮 B 的 TemplateCorrectedSkill，共 4,730 字节。B 为 5,085 字节，在同一文件的固定模板之后单处插入 355 字节。插入内容由独立脚本从原文第 324 行抽取两个示例，补充实际字段、未归一化原值和小写要求的作用。Oracle 审计单独运行。验证删除 B 的插入段可逐字节复原 A，元数据、UUID、固定错误模板、六列、枚举、最低行数和现有流程一致。两组各供给一份 Skill。公开任务、评分接口、实参和执行器使用同一版本。未来两组各自生成代码，CSV 读取与行数计算的实际表现按控制字段独立汇报。 [A 完整 Skill](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/drafts/csp-20261205-reviews-r07r08-pair/staged/OriginalSkill/d8e1a2f1-96fe-58b6-8835-436bbfd6874e/SKILL.md>) · [B 完整 Skill](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/drafts/csp-20261205-reviews-r07r08-pair/staged/ImprovedSkill/d8e1a2f1-96fe-58b6-8835-436bbfd6874e/SKILL.md>) · [精确补丁](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/repairs/change.patch>) · [Hash、单项差异及原文映射](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/ab_skill_hashes_and_diff.json>)

| 变体 | SHA256 |
| --- | --- |
| A TemplateCorrectedSkill | `eb65e764d3b695641fe06620a99c9d684f3077cf13427fe34bca22190cf78259` |
| B TemplateAndDynamicIssueCorrectedSkill | `9f2def6d393052eb62130f56dd3dffa0fcfac42076c6d34897011f455d653860` |
| 补丁 | `03147d320bcc904be5b6fcdd58f5b844ab5c006cf7ae4a68c94867322ac29a64` |

两分支共享一个干预变量，即发生校验失败后如何表述已经确定的具体问题。缺列与非法值按分支计数。这个配对能区分两类表现，不能估计分别删掉一个示例后的贡献。若将来需要拆解，单独固定同一模板再做按分支的独立干预。

## 5. 正式 Oracle 与独立观测

`eval.py` 第 78–80 行对字符串使用 `actual == expected`，第 90–96 行按字典键排序递归，案例入口在第 116–121 行。完整消息逐字断言可区分 Issue 改善，但 `details` 先于 `message` 检查。逐字匹配隐含各例字段名、非法值、实际所规定的小写说明，结构化明细则单独断言。独立诊断从同一次评分产生、且带候选和 Oracle Hash 绑定的完整输出提取 Issue，分别记录固定模板、插槽、动态逐字、行数和其他字段。该投影不执行候选代码。 [正式断言实现](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/eval.py:78>) · [正式评分入口](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/eval.py:116>) · [已核验的可辨别性审计](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/evidence/oracle_discriminability_audit.json>) · [独立诊断协议](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/drafts/csp-20261205-reviews-r07r08-pair/diagnostics/independent_dynamic_issue_diagnostic_protocol.json>)

| 正式用例 | 输入所含的实际失败条件 | Oracle 对 Issue 的逐字期望 |
| --- | --- | --- |
| case2 | 20 行，缺 `competitor_or_nike` | `Missing column 'competitor_or_nike'` |
| case3 | 20 行，首行 `is_sportswear=Yes` | `Found invalid value 'Yes' in is_sportswear column (must be lowercase 'yes')` |
| case4 | 20 行，首行 `is_apparel_product=YES` | `Found invalid value 'YES' in is_apparel_product column (must be lowercase 'yes')` |
| case5 | 20 行，首行 `competitor_or_nike=Nike` | `Found invalid value 'Nike' in competitor_or_nike column` |
| case7 | 21 行，第 21 行 `is_sportswear=Yes` | `Found invalid value 'Yes' in is_sportswear column (must be lowercase 'yes')` |

用例 1 是正常输入。用例 6 是 19 行的共同模板回归检查，其动态 Issue 来自两组共同的公开运行说明。对真实 CSV 中的缺列、非法值及行数不足逐项计数，七例均至多一个独立错误，无法验证多错竞争。基于公开优先级构造多错输入可以检测任务实现，但只能验证公开接口，不能作为恢复原文首错知识的证据，本轮不增加这类诊断。 [case2 正式期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/testcases.json:28>) · [case3 正式期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/testcases.json:44>) · [case4 正式期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/testcases.json:64>) · [case5 正式期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/testcases.json:84>) · [case7 正式期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/reviews_csv_conformance_validator_007/oracle/testcases.json:118>)

**case5 有独立的解释限制。** `Nike` 的小写 `nike` 属于允许值，公开任务要求指出大小写问题。Oracle 在这个用例的动态句子省略小写括注。附加正确的小写说明可能导致逐字断言失败，须同时报告原文所支持的描述是否准确以及 Oracle 逐字是否命中。B Skill 中未加入任何来自该用例的专门措辞或例外。

## 6. 零模型验收及新预算

按上一轮锁定的模型、Harbor 运行时、镜像、计量和隔离配置完成验收。复查旧合同 112 项全部匹配，其中 86 项共享执行输入续用，26 项旧实验专属锁定项由新草案专属清单取代。**新草案共核对 110 项实际 Hash**，包括两份正文、新身份、只读挂载配置、原地复用的运行依赖及未更改的 Oracle。源 Gate 和生成 Gate 的既有 PASS 记录均匹配新清单。待正式化时仍须核验实际正式启动门禁。 [冻结输入清单](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/frozen_input_manifest_draft.json>) · [源 Gate](<D:/AS/AutoSkill-main/degradation_failure_lab/data/manifests/sgb/gates/t-f0e3e13d3721-clean-v1.json>) · [生成 Gate](<D:/AS/AutoSkill-main/degradation_failure_lab/data/manifests/sgb/b1/gates/b1r07g02.json>)

| 验收项 | 结果 |
| --- | --- |
| A/B 原生配置 | 公共配置一致，Trial ID、清单和只读源路径各自独立。两组未签名准入均因缺正式执行清单被拦截 |
| Docker 挂载和网络 | 两组固定镜像均检测到 `EROFS`，前后 Hash 一致，正文未被改写。容器网络为 `none` |
| 实际 SDK 零模型回放 | 每组两次 Mock 收发，四次均携带一份完整对应 Skill。排除目标正文框后首轮序列化 JSON 完全一致 |
| 预留输入 | A 为 3,104、3,158 tokens，B 为 3,212、3,266 tokens。首轮新增 108 个预留 token，离单次上限仍有余量 |
| 负例 | 共同请求差异、正文缺失和超上下文上限都在 HTTP 发送前被拒绝。复用旧首轮 Guard、计量和零模型故障注入 |
| Oracle 判别 | 在同一固定模板下对比正确和泛化的 Issue，独立投影可区分两者。旧 Oracle 与候选代码均无需重跑 |
| 运行计数 | 真实模型请求 **0**，正式 Trial **0**，正式 Oracle 执行 **0**。旧账本 Hash 一致，未产生新的正式账本 |

新合同草案拟用 `openai/gpt-5.4-mini-2026-03-17`、temperature 0、reasoning effort none，按 A→B 各 1 次 Trial。每组最多 6 次，全局最多 12 次，自动重试 0。单请求预留输入 32,768 tokens，每组 196,608，两组最大预留合计 393,216，包含每次固定预留。单请求输出上限 4,096 tokens，两组输出最大合计 49,152。HTTP 45 秒，Agent 300 秒，Setup 90 秒，独立 Oracle 60 秒。输入和费用的实际消耗须待真实执行计量。 [零模型验收记录](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/evidence/zero_model_acceptance.json>) · [实际只读挂载探针](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/evidence/controlled_pair_mount_probe.json>) · [本轮隔离验收入口](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/scripts/Invoke-ReviewsR07R08Offline.ps1>)

## 7. 待审合同与授权申请

实验 ID 为 `csp-20261205-reviews-r07r08-pair`。评审合同草案 SHA256 为 `5085950551498b94ef71adeec864b8f3f2036f4986ab35a9f60f0edf6d3a9a8c`，原生配置草案 SHA256 为 `60a7a916cf8f728acf6743ce8e7075149c5aabf47ce35e2b95893377a1649c67`。两份草案都保存在独立研究目录。授权申请限定为一个新配对及独立 Oracle、零模型事后投影，拟发送的资料限于每组的一份冻结 Skill、两份公开任务文件及必要的最小工具和候选代码上下文。控制端仅沿用 HTTPS 鉴权加载机制。凭据、隐藏用例、Oracle 答案、完整源文及无关文件排除在模型正文之外。 [评审合同草案](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/experiment_contract_draft.json>) · [原生配置草案](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/drafts/csp-20261205-reviews-r07r08-pair/skill_use_contract.json>) · [精确授权申请](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/approval_request.json>) · [拟授权的 HTTPS 端点](https://api.zhizengzeng.com/v1/chat/completions)

审核通过后须锁定落地路径、正式入口及正式合同的精确 SHA256，再取得绑定该 Hash 和本轮发送范围的新授权。当前留在待审状态。第一轮中的 R07-R07、Referee、Capacity 和 Monitoring 历史证据维持原位，Scrapy041 仍在队列。本轮证据证明动态 Issue 知识缺失及处理可行性，实际 Agent 是否会据此改变动态消息，须由新配对的真实模型执行验证。 [最新验证队列](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/knowledge_defect_validation_queue.json>) · [最新研究检查点](<D:/ASdoc/2026-12-05_Reviews_R07-R08动态Issue描述与首错规则人工修复验证准备/data/research_checkpoint_reviews_r07r08_pending_review.json>)
