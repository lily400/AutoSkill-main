# Referee 第一轮联合修复实验最终启动门禁报告

2026-12-10，北京时间

## 启动结论

**BLOCKED。** Referee 的技术离线验收已通过。仍缺账户级模型路由、缓存和实际计费证明，并须就正式用例的观测边界与冻结出站范围取得人工确认。本阶段冻结了技术资产和不可激活的合同候选，等待解决上述事项。真实请求、付费 Trial 和激活均为 0。

## 1. 恢复与冻结核验

重新核验了上次研究检查点指向的正式报告、Referee 合同和授权草案、历史 Mock 原始请求与响应、账本、JUnit、A/B 清单、源文与公开任务。用户给出的 D 盘分析目录位置没有同名正式报告，实际报告位于项目的正式报告目录。其 SHA256 与检查点一致。此前的 6 个 Referee Mock Trial 用作参考和首请求指纹证据。新验收仅运行 Referee。 [上次完整审计报告](<D:/AS/analyize/第一轮剩余三个任务联合修复实验启动审计报告.md>) [上次原生 Mock 证据](<D:/ASdoc/2026-12-10_第一轮剩余三个任务联合修复实验启动审计/offline/native06/native-summary.json>)

本轮完整逻辑 Skill 每臂 15 个，发布布局每臂 66 个文件。3 个逻辑 Skill 有预定改动，12 个逻辑 Skill 逐字一致。两臂各使用固定的 10 个全文，其 SHA256 等于各自原冻结包。四项已纳入规则 R09-R07、R09-R09、R09-R11、R09-R12 均复核了精确源文和原归档证据。R09-R03 的 UUID `3bd965e1-8a71-5a22-b8c6-eb116bd69e29` 继续排除在两臂定向集合之外。正式公开说明、原始 `context.md`、`oracle/eval.py` 和原版 `oracle/testcases.json` 保持原字节。判分分母固定为每 Trial 8 例。 [源文 163 行](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/1ae6bc62f2ff4b06/context.md:163>) [源文 316 行](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/1ae6bc62f2ff4b06/context.md:316>) [冻结与来源核验](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/referee-input-verification.json>)

## 2. 字段可观测性结论

| 规则 | 源文条件 | 正式可见字段与测试 | 可证明的边界 |
|---|---|---|---|
| R09-R09 | 深蹲在 Squat 口令后、Rack 口令前出现横向或前后脚位移动应判失败，Rack 后收步超出此判据。源文第 163 行包含前后时序与现场观察。 | `moved_after_command_cm` 只有移动量，正式 Squat 用例没有 Rack 时点、脚步时点或相对阶段字段。case2 同时深度不足且有移动，case3 深度不足且无移动，case8 深度达标且无移动。 | 可观察深度及非零脚步信号。8 例中没有深度合格但在 Rack 前移动的隔离正例，也没有 Rack 后收步的反例。不能独立据正式分数判断时序分支。 |
| R09-R12 | 2024 技术公报规定 Start 之后触杠使试举无效，只有中心裁判明确出于安全指示才例外。源文第 313–316 行。 | 正式输入仅有 `bar_touched_after_start` 和 `touch_directed_by_center`。case7 覆盖 Start 后触杠且无中心指示，case5 覆盖合法的无触杠情形。 | 8 例能观察未获指示触杠的失格结果，不能确认安全例外、普通指示应否豁免、或中心指示意图缺失的处理。不能以中心指示为真推导安全意图。 |

按正式字段投影，Rack 前移动和 Rack 后收步可以具有完全相同的输入；普通中心指示和明确安全指示也能形成同一输入。两对反例均由独立夹具验证了投影 SHA256 相同。因此观察边界在任务层面不可区分，不能靠保留现有输入和 Oracle 同时验证这些对立情形。正式输出继续按原有任务契约判定，源事实的分支覆盖另行记录。 [正式八例字段矩阵](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/referee-input-verification.json>) [原版八例，仅供内审](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/oracle/testcases.json>)

## 3. 独立离线诊断

只执行两项历史单点实验中已哈希绑定并审阅过的四份代码。执行环境为无网、非 root、只读 Docker，挂载仅有诊断脚本与已复制的历史候选。分支证据来自真实 Python 行跟踪。诊断输入是独立合成夹具，不来自 8 个正式用例，不调用正式 Oracle。未生成新的联合 A/B Agent 代码。 [历史代码哈希与合成执行轨迹](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/independent-synthetic-diagnostics.json>)

| 目标 | 实际历史代码与分支证据 |
|---|---|
| R09-R07 脚位 | R07-A 第 38 行只对大于 1 cm 的横向滑动触发，0.8 cm 测试为 White。R07-B 第 45–46 行对确认的 0.8 cm 非零位移进入脚位分支并输出 Red。两者静止时均 White。加入较优先的杠铃下压后，两臂判 Red，脚位条件行均未执行。 |
| R09-R09 时序 | 历史 R07-A 第 53 行、R07-B 第 57 行检查了 `moved_after_command_cm`，两者对投影相同的 Rack 前、后场景均进入移动分支并判 Red，未实现 Rack 时间边界。夹具同时深度不足时优先结束，移动条件行未执行。这两份候选是早期单点代码。联合 B 的新时序知识有源文，尚无该联合臂的真实代码可作历史推断。 |
| R09-R12 安全例外 | 历史 R12-B 存在第 57 行触杠判断，正常姿势下却被第 53–54 行的前置判断遮挡；触杠和无触杠都输出身体位姿错误。仅为定位旧分支，使用可越过该反向姿势检查的合成控制。无中心指示时第 58 行实际执行。普通中心指示与明确安全指示投影相同，旧实现对两者都跳过失格分支，证实它把中心指示当作了例外。该控制含非合规姿势，仅用于行跟踪。 |

这些结果区分了「规则出现在代码里」「目标分支实际执行」和「正式测试通过」。合成诊断无正式得分。历史单点 A/B 均 0/8 的记录保持原样，正式联合 A/B 的完成率和用例通过率仍待真实实验观察。

## 4. Referee 专属门禁与原生验收

- **每次发送前绑定身份和文件。** 依据具体 Trial 配置、A/B 条件、快照和冻结 scope 核验 10 个 Skill。对候选容器的实际挂载逐请求重算 SHA256。首请求只掩去已核对的 Skill 正文，与已冻结 Referee 指纹比较。用户消息角色、型号、reasoning、温度和输出上限采用精确字段清单。
- **同 Trial 历史和工具回显。** 只允许该 Trial 已接受的原始 assistant 正文和当前隔离终端确实返回的回显。Harbor 输出模板、预算、工具权限和共享任务输入保持冻结。工具结果与 Trial 及回显 SHA256 绑定。拒绝替换历史、追加未绑定内容、凭据与私有文件标记。私有证据不拼入模型可见正文。启动不加载额外 Skill 或 MCP 工具。
- **每个响应查原始 model。** 必须等于 `gpt-5.4-mini-2026-03-17`，缺失或不匹配即拒绝。检查完成原因、响应协议、输出 Token 报告、输入及缓存用量。工具在原始响应获准后执行。超限、工具超时、截断、哈希变化和请求异常进入停批状态。既有持久账本继续按请求计量和封停。
- **正式接入约束。** Referee 专属 native callback 对合同 SHA256、Scope、6 臂顺序、守卫源码和冻结配置做检查。既有授权和账本验证仍须运行。该接入没有独立启动入口。Release-only 检查以不可激活的合同候选做拒绝测试。 [生产入口拒绝收据](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/release-refusal.json>)

A/B 配对保持 `P01 B→A`、`P02 A→B`、`P03 B→A`。双方每 Trial 最多 6 次，总计 **36 次**，自动重试 **0 次**。独立冻结超时为 **90 秒**，选择与已完成 Reviews 的真实运行保持同一请求超时。仓库基线为 20,000 单次输入、100,000 Trial 累计、2,048 输出、45 秒超时。Referee 在只读研究 Overlay 上验证 **32,768 单次输入、196,608 Trial 累计、4,096 输出、90 秒**，并锁定 300 秒 Agent 超时、90 秒准备、60 秒评分。Overlay 明确区分 Referee 现有预算修订与复用的通用响应协议兼容实现。没有引入 Reviews 专属出站守卫或授权。

| 验收项 | 实证 |
|---|---|
| 正向原生 Harbor、SDK、挂载与分支回显 | 6 个新建 Mock Trial、18 个经门禁的 SDK Mock 请求、18 次原始模型字段检查和 18 条同 Trial 工具回显绑定。Mock 控制器与候选均无外网。 |
| 首请求公平性 | A→B 与 B→A 两种顺序均通过。冻结指纹 `3cade289bd75be06a2d6613a6d4ea5feb2a83561bd65683b2eb6da972aed1ab4`。实测输入估计峰值 19773 Token。 |
| 输出、上下文和失败停批 | 16 项负向情形在原生计量传输层拒绝，后续 Trial 全部被拒绝。超输入例的估计为 54544 Token，超限的请求没有到达 Fake HTTP。 |
| 原版 Oracle 隔离评分 | 候选导出内容与 scorer 由 SHA256 绑定。6 份夹具各获 8 条正式 Oracle 格式判定，合计 48 条。没有正式联合模型成绩。 |

负向验收使用独立的 Fake 账本。首轮负向入口在来源核验初始化阶段欠缺归档来源回调，保留记录并只继续了未完成的负向检查。六个正向结果在 Guard、Scope、Budget 字节一致的前提下复用。启动被核对为 `network none`、无真实凭据、只有 MockTransport 地址且禁止真实请求。 [Referee 专属 Mock 客户端证据](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/offline/native02/referee-offline-acceptance.json>)

| 负向情形 | 到达 Fake HTTP | 拦截与停批 |
|---|---:|---|
| `missing_model` | 1 | `skill-use-v1: REFEREE_RAW_MODEL_MISSING_OR_MISMATCH`，拒绝后续 Trial |
| `wrong_model` | 1 | `skill-use-v1: REFEREE_RAW_MODEL_MISSING_OR_MISMATCH`，拒绝后续 Trial |
| `bad_protocol` | 1 | `skill-use-v1: INVALID_RESPONSE_CONTRACT`，拒绝后续 Trial |
| `truncated_response` | 1 | `skill-use-v1: REFEREE_TRUNCATED_RESPONSE`，拒绝后续 Trial |
| `reported_output_4097` | 1 | `skill-use-v1: REFEREE_REPORTED_TOKEN_LIMIT_OR_USAGE`，拒绝后续 Trial |
| `transport_timeout` | 1 | `skill-use-v1: TRANSPORT_OR_BUDGET_REJECTED`，拒绝后续 Trial |
| `extra_skill` | 0 | `skill-use-v1: REFEREE_FIRST_REQUEST_SCOPE_DRIFT`，拒绝后续 Trial |
| `private_first` | 0 | `skill-use-v1: REFEREE_FIRST_REQUEST_SCOPE_DRIFT`，拒绝后续 Trial |
| `ledger_first` | 0 | `skill-use-v1: REFEREE_FIRST_REQUEST_SCOPE_DRIFT`，拒绝后续 Trial |
| `credential_first` | 0 | `skill-use-v1: REFEREE_FIRST_REQUEST_SCOPE_DRIFT`，拒绝后续 Trial |
| `wrong_arm_skill` | 0 | `skill-use-v1: REFEREE_MISSING_OR_DUPLICATE_FULL_SKILL`，拒绝后续 Trial |
| `mount_hash_drift` | 0 | `skill-use-v1: REFEREE_MOUNT_HASH_OR_SCOPE_CHANGED`，拒绝后续 Trial |
| `altered_endpoint` | 0 | `skill-use-v1: REFEREE_ENDPOINT_OR_TRIAL_TRANSPORT`，拒绝后续 Trial |
| `foreign_tool_output` | 1 | `skill-use-v1: REFEREE_TOOL_OR_HISTORY_NOT_OWNED_BY_TRIAL`，拒绝后续 Trial |
| `foreign_assistant_history` | 1 | `skill-use-v1: REFEREE_TOOL_OR_HISTORY_NOT_OWNED_BY_TRIAL`，拒绝后续 Trial |
| `input_over_32768` | 1 | `skill-use-v1: BLOCKED_CONTEXT_BUDGET`，拒绝后续 Trial |

## 5. 费用、模型与真实数据范围

候选端点是 `https://api.zhizengzeng.com/v1/chat/completions`。公开目录列出快照 `gpt-5.4-mini-2026-03-17`。本机已验证只发送这个模型 ID，并按原始响应字段逐次拒绝错模型。当前没有本账户固定路由、供应商回退、账户实际上下文上限、缓存隔离与费率证明。客户端已隔离每个 Trial 的会话、运行目录、工具 history 和状态，冻结请求不附加新的缓存字段。代理返回 Cached Tokens 时记录数值，字段缺失时记录未知。 [OpenAI 公开快照](https://developers.openai.com/api/docs/models/gpt-5.4-mini) [智增增公开目录](https://doc.zhizengzeng.com/doc-3979947) [公开缓存说明](https://developers.openai.com/api/docs/guides/prompt-caching)

按公开价每百万 Token 输入 USD 0.75、缓存输入 USD 0.075、输出 USD 4.50，采用全额输入、全额输出且无缓存的公式，36 次约 **USD 1.548288**。按公开示例 `7.2 × 1.05` 折算 **CNY 11.70505728**。候选审核上限为 **CNY 12.00**，须明确供应商账单口径、汇率、舍入、额外费用和失败请求，再有可实测的账户级硬上限才可写进正式合同。当前金额硬上限为空，¥12 预算未获批准或执行。 [公开费用计算示例](https://doc.zhizengzeng.com/doc-4445433) [账户未知风险核验](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/gateway_and_budget_review.json>)

真实出站范围待审的内容只有当前 Trial 的指定 A 或 B 全文、两个冻结公开任务文件、与 Harbor 相同的执行提示、工具配置及必要的同 Trial 回显和候选代码片段。源码全集、历史实验、原 context.md、未选 Skill、账本、其他 Trial、Oracle 标准答案、隐藏测试与凭据禁止进入模型正文。生产 API Key 仅作为控制器 HTTP Authorization 头使用。原 Oracle 的输入数据仅在隔离评分阶段逐例用于候选执行器。 [网关 Chat Completions 说明](https://doc.zhizengzeng.com/doc-4039097) [冻结数据发送范围](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/request_data_scope.json>)

## 6. 需要人工确认的事项

1. 同意把 R09-R09 与 R09-R12 的不可观测部分作为探索性研究限制。原版 8 例仍作主指标，独立诊断单列，不修改输入或 Oracle。
2. 对 Referee 账户确认固定快照、回退、上下文与缓存政策，并确认实际计费口径与金额限制。若拿不到独立路由证据，应另行明示探索性风险接受。费用须确认建议的 CNY 12.00 硬上限如何执行，或者批准另一项可执行上限。
3. 审核 Referee 专属最小出站范围和最终运行配置。等这些门禁关闭，生成可授权正式合同与独立授权申请，取得同时绑定两者 SHA256 的新授权后才进入 Activate。历史 Reviews 批准无效。

主要结果预登记为正式 8 例的 Test-case Pass Rate、全过 8/8 的 Task Completion Rate 和三对配对差值。每 Trial 逐例真值、是否可评分、规则实现与分支证据、失败和缺失分别记录。任一请求失败、截断、超限、身份异常、跨 Trial 污染或评分链路异常，停整个批次，保留已用额度，不补跑。三对先导只能报告方向与波动。

## 7. 合同、授权材料及哈希

正式可授权合同尚不可生成。以下是已经冻结技术输入的合同候选与审阅用授权申请。申请中的合同 SHA256 与这里实际合同候选一致，状态为 BLOCKED。待账户和人工门禁通过后另行生成正式材料。当前程序不会接受候选进入付费分支。

| 冻结资产 | 文件 | SHA256 |
|---|---|---|
| 上次正式报告 | [D:/AS/analyize/第一轮剩余三个任务联合修复实验启动审计报告.md](<D:/AS/analyize/第一轮剩余三个任务联合修复实验启动审计报告.md>) | `cde1edd42bdf8b6045f2b87122f61b1c0136eea78f29283e4cc81982715af4d4` |
| Referee A/B 完整包清单 | [D:/ASdoc/2026-12-09_第一轮归档与多缺陷联合修复/task_skillbanks/referee_attempt_decision_router_009/ab_sha256_manifest.json](<D:/ASdoc/2026-12-09_第一轮归档与多缺陷联合修复/task_skillbanks/referee_attempt_decision_router_009/ab_sha256_manifest.json>) | `33974473d68be57101530dafb3c2495c21ed2aba8edefa82e05cffe3f15f2517` |
| Referee 定向供给清单 | [D:/ASdoc/2026-12-09_第一轮归档与多缺陷联合修复/controlled_staging/referee_attempt_decision_router_009/staging_manifest.json](<D:/ASdoc/2026-12-09_第一轮归档与多缺陷联合修复/controlled_staging/referee_attempt_decision_router_009/staging_manifest.json>) | `b77cd929dc7661d79b8eaa726d938bde53bf96a565eb81cdda3ee20d18a8c352` |
| 原始 context.md | [D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/1ae6bc62f2ff4b06/context.md](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/1ae6bc62f2ff4b06/context.md>) | `1ae6bc62f2ff4b06ed5c007f918e32e6efd99a1216411a41b8a431d9e29b4a4b` |
| 正式 instruction.md | [D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/instruction.md](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/instruction.md>) | `45a6ccac4dd4b7b846b2f38ec0a7c2173a0b260593f22d545c47edce01750c88` |
| 正式 runtime-note.md | [D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/runtime-note.md](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/runtime-note.md>) | `62d3ae25335de9f0f9e9922744fe90f75185b024f93519f163893f1583f23005` |
| 原版 Oracle 执行代码 | [D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/oracle/eval.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/oracle/eval.py>) | `57eb8902f1d0a5601bef71f1affaa944c2b946427c0e2e40e9a58c5d48f437eb` |
| 原始 Oracle 八例 | [D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/oracle/testcases.json](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/referee_attempt_decision_router_009/oracle/testcases.json>) | `7db94ff2d726ee20f2fe56275f7cce90f36fc28d68e004e0b03fb1b60301b68e` |
| 本轮冻结核验与观测边界数据 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/referee-input-verification.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/referee-input-verification.json>) | `cf11d5e0dbab6282a9883005e03eff8297ecc5c307b8119ae30a7627a5490142` |
| 专属请求与响应守卫 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/scripts/referee_guard.py](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/scripts/referee_guard.py>) | `4b07b4cc43ea827870599bd137c80730900bc3e95df88604d454f27116ed3317` |
| 专属生产接入 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/scripts/referee_native_binding.py](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/scripts/referee_native_binding.py>) | `93d7c7463e5e6517be04c7591bfdc7d0982e29b012bd8586973850f70bee6a7d` |
| 原生 Mock 完整验收 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/offline/native02/referee-offline-acceptance.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/offline/native02/referee-offline-acceptance.json>) | `5e3ff2f2b91690d6597ef3cf9c7f85c272ac044d3d2b930dee32e81a51ec4685` |
| 拒绝进入生产证据 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/release-refusal.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/release-refusal.json>) | `a9da52e5b6b3176e1f3604fd9aecb05aae0795afcc1bdccf50f2583b3de94b86` |
| 独立诊断 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/independent-synthetic-diagnostics.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/evidence/independent-synthetic-diagnostics.json>) | `f2a221ebda90017d09c756b6aad755aa0f6e755db1c9337cb0c3f8893320a11d` |
| 网关及报价审阅 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/gateway_and_budget_review.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/gateway_and_budget_review.json>) | `e0f1e4f5435d0792847c485666deb1d06caab942785b078cb769a1edb4f03acd` |
| 预算账本配置 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/budget_ledger_configuration.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/budget_ledger_configuration.json>) | `866e492332f0756b2b887cace9a115cf5f604d1244ee012cac829661d4ea2e00` |
| 冻结输入清单 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/frozen_input_manifest.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/frozen_input_manifest.json>) | `620365ff2ea6ffae532288b7247fee085fa267b77a71c09b21f620e2fdc6eb97` |
| 不可激活的合同候选 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/skill_use_contract.candidate.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/skill_use_contract.candidate.json>) | `9515560b4dd93954f4a62037e2dabcb05cdbe2973f30a18fe63a0ab70a37b109` |
| 待审授权申请 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/authorization_request.review.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/package/authorization_request.review.json>) | `520168d12d8c7f63c8677396a82af15dbe1ab2654fd69b72a035d27858e06cd5` |
| 最新研究检查点 | [D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/research_checkpoint_referee_final_gate.json](<D:/ASdoc/2026-12-10_Referee第一轮联合修复实验最终启动门禁/research_checkpoint_referee_final_gate.json>) | `4c37e812f9a40a841aaebde91ce0a4c8aca5fdca2c63a39c000df51c5e9fc04a` |

### 两臂实际挂载的 10 份全文 SHA256

| UUID | A SHA256 | B SHA256 |
|---|---|---|
| `288c9e21-631f-5e69-bfdc-1b3336873a58` | `c4373d6bceabcdfcee4e87ba1a2773d3c2c86a9b38fdcf2337a1e267106da163` | `c4373d6bceabcdfcee4e87ba1a2773d3c2c86a9b38fdcf2337a1e267106da163` |
| `2af59dea-a509-56f3-8e74-fa3af99161b2` | `70bfd716b1b31b6d66265a2eb1f00f46d286f136b1efee9969ead34f8b8c6d32` | `e3ce0cac597a69b4903205bf04091cbea8f956c04862a1f2b54abbd1715c802f` |
| `5e45a7ca-37ed-59d4-8f4c-5235af744e9c` | `5c515b8a6a8582514f5ce319a77a31ac88e573ebcea480200d7b5f4378e2a123` | `5c515b8a6a8582514f5ce319a77a31ac88e573ebcea480200d7b5f4378e2a123` |
| `677b22f2-2394-5411-8394-99989ff48070` | `84cc39c3d320c83af9ea5d2663344b77d7f5d60764c9956026874ff013274ade` | `84cc39c3d320c83af9ea5d2663344b77d7f5d60764c9956026874ff013274ade` |
| `68399895-223b-5414-909f-7f3684a28ee8` | `77e5ca838126b5fe0174a1c606ab18f293257240bd555592c4cd130a4bf99d0a` | `77e5ca838126b5fe0174a1c606ab18f293257240bd555592c4cd130a4bf99d0a` |
| `7a55cc0d-20be-59c9-8dff-805379de2627` | `79ecf48fd2d8ebef174d5497f6f8e4a75bb33e07bc10d5f05ee237e29fe28e97` | `99f57556bfdd4c9af08bb85b41df724aa476eeeccc9e989a805b18a437193c84` |
| `82251f73-70d5-5bd9-af95-f12e96af1e75` | `92d7443124c9b53f7e0851d780d50e806c91189efc4f59ff52b5cc575d429c75` | `92d7443124c9b53f7e0851d780d50e806c91189efc4f59ff52b5cc575d429c75` |
| `84accdac-c30b-5010-b86c-4dee2a150ede` | `669db3869f883983747ed1e09e81601972408752941a7279fed28c963d053cdc` | `669db3869f883983747ed1e09e81601972408752941a7279fed28c963d053cdc` |
| `8e94dd9e-f927-50c2-867f-89fc48122a28` | `613f3a94b0b9ba63b02ee85e9171617573a0f3995134c10646b2fece79b46d4a` | `20ee219e443abf59e73c9f4a5ea1f1b87d37239a46015b48af758dc3aa25ac80` |
| `aefe862e-c5a1-5bdb-b5f1-856a191d5dbe` | `076a57b27be96c778488115465480ea48c8475fa271aead50bfd3f97bb4de644` | `076a57b27be96c778488115465480ea48c8475fa271aead50bfd3f97bb4de644` |

下一步由人工确认规则观测边界、真实数据范围、网关证据及费用上限。本报告所记录的真实实验仍为 **BLOCKED**。