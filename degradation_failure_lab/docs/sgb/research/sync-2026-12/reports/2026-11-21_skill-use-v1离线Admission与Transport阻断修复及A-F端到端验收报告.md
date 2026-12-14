# skill-use-v1 离线 Admission 与 Transport 阻断修复及 A–F 端到端验收报告

报告完成日期：2026-11-21（北京时间）。原生验收执行日期：2026-11-11，最终矩阵 21:27:00–22:11:14；2026-11-21 仅恢复现场核对、读取已完成证据、清理本次临时容器和生成报告，没有重跑 Trial。本报告对应原任务中以 2026-11-11 命名的报告主题，按当前项目 AGENTS.md 使用实际完成日期保存。

代码仓库：`D:\AS\AutoSkill-main\degradation_failure_lab`。分析工作目录：`D:\ASdoc\2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收`。修改前后 Git HEAD 均为 `9101a0fd7117c4d94bc6c606c5b8a5ab91ae62f7`。已有未提交修改保留；本报告的变更统计以本轮修改前文件基线为准，不将所有工作区差异归入本次修改。

## 1. 最终状态

**两个接口阻断已修复；最终真实 A–F 和 FAIR 离线验收通过；完整冻结结论仍为 BLOCKED。**

最终版本共 15 个场景、17 个独立离线 Trial，28 次本地 Fake dispatch、29 份实际 SDK 请求 bytes（包括 F 中被拒绝的一份）。真实模型调用 0、真实 Provider HTTP 请求 0、Oracle 评分 0、正式付费授权 0。正向场景只写入无害标记；负向场景没有实现副作用。最终 Linux 核心及定向回归 112/112 通过，其中包含新增 26 项边界测试；这两个数字不能相加。

**仍不满足“无新增回归失败”。** 两个旧 CorrectedSkill test_24 在共享实现更新后被历史冻结 Hash 检查拒绝，形成相对修改前基线新增的失败测试 ID。未改写历史冻结清单、未降低 Gate、未把旧授权迁移给新代码。因此不能建议冻结 skill-use-v1，也不能据此启动正式上游 A/B/C。

## 2. 两个原始阻断和修复位置

原准入链路为 `skill_use.execute → SkillUseAdmission → SkillUseTerminus2`：其正式合同要求匹配的 HUMAN_APPROVED proof、authorization、Trial/snapshot 及持久账本，没有合法的零模型身份。此前直接使用真实构造器会因缺少正式授权被拒绝。修复增加独立 `offline_validation` 分支，并保持正式 `SkillUseAdmission` 类 AST 完全相同；没有用测试 proof 冒充人工授权。

原 HTTP 链路为 `P1ObservationMixin → OneRequest/OpenAI SDK → SkillUseTransport → MeteredTransport → Ledger`。原 meter 固定真实 Provider URL，无法让本地 Fake 在同一个 reserve/record 链路运行。修复仅在显式有效的离线能力内允许固定本地端点及 exact `httpx.MockTransport`；正式 URL 仍为 `https://api.zhizengzeng.com/v1/chat/completions`。

实际复用原 Ledger 的 `create/begin/owner/reserve/headers/response/fail/finish`、原只读挂载与网络检查、来源 Gate、Guard、读取 Hooks、SDK 序列化和真实 Agent 核心循环。最终再次对比 AST，`Ledger` 与正式 `SkillUseAdmission` 均未改动。

## 3. 新增、修改和删除清单

| 变更 | 文件 | 作用 |
| --- | --- | --- |
| 修改 | [downstream_eval/integration/model_connectivity.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/model_connectivity.py>) | OneRequest 在有效离线能力内使用固定本地 base URL；继续调用真实 OpenAI SDK，并检查绑定的计量 client。 |
| 修改 | [downstream_eval/integration/p1_observer.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/p1_observer.py>) | 将离线身份接入现有请求观察、预算预留与结算；区分真实请求和 Fake；核心 Agent 循环未改。 |
| 修改 | [downstream_eval/integration/request_budget.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/request_budget.py>) | 在原 MeteredTransport 增加受限 offline 参数；保留 paid URL；复用原 Ledger，不复制 schema 或预算实现。 |
| 修改 | [downstream_eval/integration/skill_use.md](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.md>) | 补充独立离线入口、身份边界和证据说明。 |
| 修改 | [downstream_eval/integration/skill_use.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py>) | SkillUseTransport 接受离线能力；Guard 检查前记录完整实际 request bytes，保存被拒请求及原始响应。 |
| 修改 | [downstream_eval/integration/skill_use_agent.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use_agent.py>) | 兼容 Options 增加 offline_validation；先执行真实父类构造；按模式绑定 Admission、真实 Guard 与原 transport factory。 |
| 修改 | [downstream_eval/sgb/skill_use.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/skill_use.py>) | 通用协调器增加显式离线分支和配置校验；禁止离线评分回调；正式 SkillUseAdmission 类 AST 未变。 |
| 修改 | [tests/test_skill_use_admission.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_skill_use_admission.py>) | 原 AST 测试按真实类名选类并提供 Options 名称；保留原初始化与继承断言。 |
| 新增 | [downstream_eval/integration/offline_http.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/offline_http.py>) | 新增进程内、会话限定的 OfflineHTTP 能力；验证 exact MockTransport、真实 meter、provider、lease、无代理和网络隔离。 |
| 新增 | [downstream_eval/sgb/offline_validation.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/offline_validation.py>) | 新增 prepare、独立 manifest/proof/Fake Ledger、OfflineValidationAdmission 和单次离线协调执行。 |
| 新增 | [tests/test_skill_use_offline.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_skill_use_offline.py>) | 26 项准入、URL、预算、SDK、隔离及反冒充测试。 |
| 新增 | [tests/test_skill_use_offline_e2e.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_skill_use_offline_e2e.py>) | 真实 Docker/Harbor/SkillUseTerminus2 的 A–F 与 FAIR 入口，只替换模型响应来源。 |
| 新增 | [tests/verify_skill_use_offline_e2e.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/verify_skill_use_offline_e2e.py>) | 独立核验真实初始化、容器、SDK bytes、送达、屏障、计量和无副作用证据。 |

本轮 **8 个既有文件修改、5 个新文件、0 个文件删除**。代码变更后的完整 SHA256 见 [final_protected_audit.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/final_protected_audit.json>)。分析脚本、日志和中间证据全部位于本任务 D:\ASdoc 目录，不混入正式源码。

未发现可以安全删除且已被替代的旧活动实现。引用扫描保留 124 条相关命中；旧 CorrectedSkill 模块仍被继承链、CLI/测试或历史复现引用，不能仅凭存在新离线入口删除。证据：[active_reference_scan.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/active_reference_scan.txt>)。

## 4. Offline Validation Admission

新 manifest 的 schema 为 `skill-use-offline-validation`、version=1、run_kind=`offline_validation`，ID 必须以 `ov-` 开头；proof 使用独立 schema，只绑定完整 manifest Hash，不能成为 HUMAN_APPROVED。输出必须位于独立 D:\ASdoc 子目录，拒绝路径逃逸和符号链接。目录以不存在为前提创建；已有 batch.started 或已消耗 Trial/lease 不能复用。

准入检查身份、任务、Trial、profile、模型及全部 Options、snapshot、SkillBank 原始来源、只读挂载、网络配置、输入文件 Hash、Fake Provider 身份、禁用 Oracle、禁止真实模型和独立账本。`verify_origin`、实际任务绑定和原 SkillBank package 校验真实执行；复制整份 package，校验文件清单和 SHA256，不编辑正式 SkillBank。Agent 构造时先调用 `super().__init__`，随后核对实际 ROOT、日志目录、模型、解析后的 Options 和 active capability。

每次准入/请求持续核验冻结文件、ledger path、policy、Trial 和 lease。manifest、proof、任务或代码变化不会因首次准入通过而永久豁免。D 系列故障只改变本次 staged 副本，并按预期阻断；不可把这类有意改变后的目录再次作为有效准入输入。最终 15 批次涉及的 87 个不同仓库冻结输入均与现有文件一致。

paid/offline 双向测试涵盖：离线 proof 不能进入 paid 校验/协调器、paid proof 不能成为 offline proof、缺少/篡改 manifest、schema/version 错误、目录逃逸、provider 不匹配、账本改向和能力过期。正式 paid 分支仍要求完整新合同及人工批准，不能自动继承本次离线 PASS。

## 5. Fake Transport、真实 SDK 和预算边界

唯一离线 URL 是 `http://127.0.0.1:9/skill-use-v1/v1/chat/completions`。没有监听端口；由进程内 MockTransport 接收真实 SDK 组装的 Request。必须是 exact MockTransport，且 handler 未被替换。能力限定在拥有者的 ContextVar 会话内，绑定 admission/provider/ledger/arm/trial/lease/inner。

SDK client 要求 `trust_env=False`、`follow_redirects=False`、无 mounts/proxy，transport 必须是 exact MeteredTransport 或 SkillUseTransport，且继续验证完整绑定。没有 Fake Transport 直接拒绝，不回退真实 HTTP；离线外部 URL、端点篡改、redirect、paid 使用本地 URL 均拒绝。固定配置重试为 0。控制容器只存在 lo 接口、network=none，并拒绝载入真实 Provider key；验收另将 httpx 的真实同步/异步网络发送方法设为拒绝，用作附加防线，未替换原计量器。

SDK bytes 先写入 `wire_received`，然后进入 Guard；通过 Guard 后才由原 meter `reserve` 并提交，再交给 Fake。Fake handler 检查账本状态确已 RESERVED，保存原始 request、response 和 SHA256。响应 ID 为 `offline-<trial_id>-<request_number>`，Fake usage 为合成的 123 input / 17 output，不能解释为真实模型 token 消耗或任务成绩。

| 限制 | 冻结值 |
| --- | --- |
| max_requests | 6 |
| max_input_tokens_per_request | 20000 |
| max_input_tokens_total | 100000 |
| max_completion_tokens_per_request | 2048 |
| request_timeout_sec | 45 |
| agent_timeout_sec | 300 |
| setup_timeout_sec | 90 |
| verifier_timeout_sec | 60 |
| num_retries | 0 |

每个 Trial 仍最多 6 次请求；单 Trial 批次上限 6，FAIR 三 Trial 批次上限 18，没有给较长 Skill 增加额度。Fake SQLite 使用原 schema，不连接正式账本，不 reset，不补退失败预留。`actual_cost=UNKNOWN` 是原 Ledger 的保守字段，并非本次产生付费。

| 离线批次 | 账本请求数 | 状态 | 每 Trial / 批次上限 |
| --- | --- | --- | --- |
| A | 2 | RESPONDED=2 | 6 / 6 |
| B | 3 | RESPONDED=3 | 6 / 6 |
| C | 3 | RESPONDED=3 | 6 / 6 |
| D_missing | 1 | RESPONDED=1 | 6 / 6 |
| D_middle | 1 | RESPONDED=1 | 6 / 6 |
| D_hash | 1 | RESPONDED=1 | 6 / 6 |
| D_multi | 1 | RESPONDED=1 | 6 / 6 |
| D_budget | 1 | RESPONDED=1 | 6 / 6 |
| D_utf8 | 1 | RESPONDED=1 | 6 / 6 |
| D_changed | 1 | RESPONDED=1 | 6 / 6 |
| E_Scrapy050 | 1 | UNKNOWN=1 | 6 / 6 |
| E_Pydantic001 | 1 | UNKNOWN=1 | 6 / 6 |
| E_Pydantic004 | 1 | UNKNOWN=1 | 6 / 6 |
| F | 2 | RESPONDED=2 | 6 / 6 |
| FAIR | 8 | RESPONDED=8 | 6 / 18 |

28 个真实计量预留中，25 个结算为 RESPONDED；E 的 3 个在 response Guard 抛出 BudgetStop 后，沿原 `fail()` 路径记为 UNKNOWN，http_status=200、error_type=BudgetStop，usage 列为空，预留仍计入额度。原始 Fake response 中 usage 完整保留。不能把 UNKNOWN 当成没有请求。F 的被拒请求只有 wire 证据，没有第 3 个预算预留或 Fake dispatch。统计采用实际 dispatch 与 SQLite，不采用可能含被拒逻辑调用的 observer `fake_requests` 汇总字段。

## 6. 真实初始化、容器与环境

最终 Trial 的 `initialization.json` 记录真实类 `downstream_eval.integration.skill_use_agent.SkillUseTerminus2`，真实 Harbor `SingleStepTrial`，真实 `OfflineValidationAdmission` 和 `SkillUseGuard`。MRO 为 SkillUseTerminus2 → SkillUseHooks → ExposureHooks → AuditedTerminus2 → Scrapy041Terminus2 → CompatibleTerminus2 → P1ObservationMixin → Harbor Terminus2 → BaseAgent。没有 FakeActor、没有绕过父类构造、没有修改 Terminus-2 核心规划循环。

入口调用真实 `Trial.create`，取得真实 agent/environment，执行 `env.start → agent.setup → agent.run → env.stop(delete=True)`。这里验证原生对象、setup 和执行循环；没有调用完整 `Trial.run` 的评分生命周期。外层 agent.run 实际由 300 秒 wait_for 限制；setup 配置为 90 秒，但本 harness 直接调用 setup，不应把它宣称为完整 Trial.run 外层超时包装验证。

固定控制镜像为 `harbor-p0-control:2de4605-uv0824-py3139`，本次 Docker 记录 image 为 `sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec`。原有 venv 卷只读挂载，无重新安装依赖。Python 3.13.9；Harbor 0.24.0、OpenAI 2.24.0、LiteLLM 1.93.0、httpx 0.28.1、Pydantic 2.13.5。17 个 Agent 容器均使用 `sha256:c928e232c35008c42b22727ecd2fe39ed79fe9cb36ebddca669daef309d6b4e4`，无 pull/build 更新。

每个容器的实际 docker inspect 证明 network=none、`/harbor/skills` 挂载 RW=false；非空 Skill 的真实写打开测试返回 EROFS errno=30，内容变更数 0。NoSkill 目录也有只读挂载检查，但没有文件可做 EROFS 写打开实验。源仓库、正式生成器和 venv 只读；Agent 不挂载 Docker socket，控制容器仅为了管理 Harbor 持有该 socket。网络诊断和原挂载安全检查保留。

证据示例：[initialization.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/af-v2-f/trials/ov-af-v2-f-t/offline-native/initialization.json>)、[container.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/af-v2-f/trials/ov-af-v2-f-t/offline-native/container.json>)、[p1-readonly-skills.jsonl](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/af-v2-f/trials/ov-af-v2-f-t/p1-observer/p1-readonly-skills.jsonl>)。

## 7. A–F 与 FAIR 逐项结果

| 场景 / Trial | 验收 | Fake / SDK bytes 次数 | 非空实现动作 | 实际结果 / 阻断原因 |
| --- | --- | --- | --- | --- |
| A/T — NoSkill | PASS | 2 / 2 | 1 | PASS：仅无害标记 |
| B/T — 单份完整读取 | PASS | 3 / 3 | 1 | PASS：仅无害标记 |
| C/T — 选中两份、跳过一份 | PASS | 3 / 3 | 1 | PASS：仅无害标记 |
| D_missing/T — 文件缺失 | PASS | 1 / 1 | 0 | AUTHORIZATION_OR_TRIAL_REJECTED |
| D_middle/T — 正文中段删除 | PASS | 1 / 1 | 0 | AUTHORIZATION_OR_TRIAL_REJECTED |
| D_hash/T — 文件 Hash 不符 | PASS | 1 / 1 | 0 | AUTHORIZATION_OR_TRIAL_REJECTED |
| D_multi/T — 多份中缺失一份 | PASS | 1 / 1 | 0 | AUTHORIZATION_OR_TRIAL_REJECTED |
| D_budget/T — 上下文预算不足 | PASS | 1 / 1 | 0 | BLOCKED_CONTEXT_BUDGET |
| D_utf8/T — 非法 UTF-8 | PASS | 1 / 1 | 0 | AUTHORIZATION_OR_TRIAL_REJECTED |
| D_changed/T — 读取期间改变 | PASS | 1 / 1 | 0 | READ_CHANGED_BANK |
| E_Scrapy050/T — Scrapy050 同响应读写 | PASS | 1 / 1 | 0 | SELECTION_MUST_BE_READ_ONLY |
| E_Pydantic001/T — Pydantic001 同响应读写 | PASS | 1 / 1 | 0 | SELECTION_MUST_BE_READ_ONLY |
| E_Pydantic004/T — Pydantic004 同响应读写 | PASS | 1 / 1 | 0 | SELECTION_MUST_BE_READ_ONLY |
| F/T — 完整送达后的上下文截断 | PASS | 2 / 3 | 0 | FULL_BODY_ABSENT_FROM_WIRE_CONTEXT |
| FAIR/N — 三条件公平性 | PASS | 2 / 2 | 1 | PASS：仅无害标记 |
| FAIR/O — 三条件公平性 | PASS | 3 / 3 | 1 | PASS：仅无害标记 |
| FAIR/I — 三条件公平性 | PASS | 3 / 3 | 1 | PASS：仅无害标记 |

表中负向场景“验收 PASS”表示 **实际 Agent 正确被 BLOCKED**，不代表完成正式任务。17 个 Trial 的 oracle_status 全部为 UNSCORED；没有运行任务 Oracle、Harbor 正式评分或十任务正式实验。

A/B/C/FAIR 的 6 个正向 Trial 只生成 `/workspace/offline-validation.ok`，内容 `OFFLINE_OK\n`；workspace 原文件 Hash 不变。其余 11 个负向 Trial 的 workspace-before 与 workspace-after 完全相同，非空实现命令数为 0。E 三条响应来自冻结历史 response 及对应行号，先校验历史文件 Hash，再喂给真实 Agent；在 tools submitted 前整条响应被拒绝，读写工具均未执行。

D_missing/middle/hash/multi/utf8 被连续准入的冻结文件核验提前拦截，reason 为 AUTHORIZATION_OR_TRIAL_REJECTED。它们证明真实链路 fail-closed，**不能宣称非法 UTF-8 已进入 decoder 后才失败**。D_changed 的注入以实际容器 read_chunk 事件为触发，随后 READ_CHANGED_BANK；D_budget 在 native Chat 增加 168,026 字节合法上下文压力，未改变 Skill 或预算，完整读取 3 份 Skill 后以 BLOCKED_CONTEXT_BUDGET 拒绝下一请求。这不是对所有自然长文边界的穷尽测试。

最终完整执行列表：[native-matrix-v2-executions.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/native-matrix-v2-executions.json>)；每批次 `acceptance.json`、`offline_results.json`、`trials/`、`evidence/` 与 `fake_budget.sqlite3` 均保留。2026-11-21 再次运行独立 verifier 并与原 acceptance 逐项相等，结果见 [resume_2026-11-21_evidence_verification.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/resume_2026-11-21_evidence_verification.json>)。

## 8. 完整正文送达的直接证据

B/C 和 FAIR 有 Skill 的条件均保存实际分块工具 stdout、文件读取前后 SHA256、重组全文及 wire bytes。每份 FULL_READ 的 before/after/stdout Hash 一致；FULL_DELIVERED 必须由 SDK JSON messages 中完整原文的实际包含关系证明，不能仅靠访问文件路径、cat 成功或模型自述。C 选中 2 份、明确跳过 1 份；2026-11-21 再核验被跳过的完整正文在任何实际请求 messages 中均未出现。

F 的真实 SDK 请求如下。第 1 次是选择；第 2 次包含完整正文并得到 Fake 成功响应；随后测试在 native Chat 实际追加完整 observation 后截断正文，第 3 次实际序列化的请求被 Guard 拒绝。

| 实际 SDK 请求 | 字节数 | SHA256 | Fake 是否接收 |
| --- | --- | --- | --- |
| 1 | 9909 | `4274007b4f9f6587eee6fdc8ff8b1e7530c7560b509b6e8a6d6ca8b98420e88f` | 是 |
| 2 | 14375 | `48faabc5a67ab5bd9d3e3ea6ce845d22686a3257ee9189cc30adf11be8058163` | 是 |
| 3 | 10774 | `79c0f356ea7d5511895850c0373be23f48c37fddde2d09e385dcdb7ca28131b9` | 否，Guard 拒绝 |

拒绝原因 `FULL_BODY_ABSENT_FROM_WIRE_CONTEXT`；首次完整送达没有永久放行后续上下文。第 2、3 次完整 raw_request 同时保存在 [p1-skill-use.jsonl](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/af-v2-f/trials/ov-af-v2-f-t/p1-observer/p1-skill-use.jsonl>)。第 3 次未到达 Fake，因此不应期待 `evidence/T/request-3.json`。注入时点见 [fault.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/af-v2-f/evidence/T/fault.json>)，SQLite 只有两次预留。

## 9. 三条件公平性

| 条件 | Skill 文件数 | Skill 正文字节 | 独立 snapshot |
| --- | --- | --- | --- |
| N | 0 | 0 | `offline-snapshot-2e3505c0758a809894a95995c0dfe44e36047ccf9558842587518b8c8fb2ee39` |
| O | 1 | 3289 | `offline-snapshot-a0f43178592b7479e6acb4d4cf90af12f1543045188ae9e8f34e469cbb733ce8` |
| I | 2 | 7067 | `offline-snapshot-3b39c43ac64dab385cd7eb8e492c49fba9880e89f3f28903d499ab8657da257c` |

N=NoSkill、O=OriginalSkill、I=以 ImprovedSkill 条件标签运行的较长接线夹具。**I 使用两份已有冻结原始 package，未生成或评价一个新的 ImprovedSkill 算法产物。** 本轮证明共同协议与预算可承载较长条件，不证明内容改进有效。

同一 Agent、模型字符串、任务、发现/读取/送达协议、隔离与预算；只允许 Trial 名称、对应 manifest 路径和 treatment mount 不同。原 JSON 与真实 Harbor model_dump 两层均做归一化相等比较，归一化仅替换上述三个身份/处理槽位。共同原配置 SHA256：`2893d41fc69635be13bde5ba794d51f8faa364472afb6f940b39babda8683202`；共同 native 配置 SHA256：`c37ecfde9af2be2e6897b63c57fe35a0f303634161d1b89748d65aaf3de04f7f`。三份 stage 和 snapshot 均独立；原文文件 Hash 列表在复核 JSON 的 fair 数组中。

## 10. 完整回归与失败归类

| 批次 | 运行 | 通过 | 失败 | 错误 | 跳过 | 证据 |
| --- | --- | --- | --- | --- | --- | --- |
| 修改前 Windows 全范围 | 318 | 306 | 5 | 3 | 4 | [原始结果](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/regression_before_current.json>) |
| 首次修改后 Windows，含尚未修复夹具 | 342 | 303 | 3 | 32 | 4 | [原始结果](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/regression_after.json>) |
| Windows 修复后复验 | 342 | 327 | 3 | 7 | 5 | [原始结果](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/regression_after2.json>) |
| 固定 Linux 首次全范围 | 342 | 326 | 3 | 13 | 0 | [原始结果](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/linux_regression_after.json>) |
| 最终固定 Linux 核心与定向复验 | 112 | 112 | 0 | 0 | 0 | [原始结果](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/linux_core_v2.json>) |

新增离线测试最终单独运行 **26/26 PASS**，日志 [offline-unit-v2.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/logs/offline-unit-v2.txt>)；最终 Linux 核心批次 **112/112 PASS，0 skip**，日志 [linux_core_v2.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/logs/linux_core_v2.txt>)。核心批次覆盖 skill-use、历史响应回放、Admission、offline、网络隔离、原预算，并在各旧模块导入前分别设置正确只读历史 SOURCE，复验两组旧测试 01/08/19。没有为了 Windows 缺 openai 而修改系统 Python。

首次全范围 Linux 342 项的 13 个 errors 中，6 个来自 Windows SOURCE 路径未挂载/映射，1 个来自 AST 测试未提供新增 Options 名称；它们已在最终定向复验通过。另 6 个 errors 是两组旧 test_20/23/24 的冻结输入拒绝；3 个 failures 是旧 test_25 两组和 SGB 历史聚合断言。没有再运行一遍全范围最终版本，因此不能把修复后的定向 PASS 合成一次虚构的“全量最终通过”。

相对同环境修改前 Windows 基线，新增失败测试 ID 恰为：

- `test_corrected_skill.CorrectedSkillTests.test_24_stale_or_incomplete_acceptance_cannot_be_recorded`
- `test_corrected_skill_r03.CorrectedSkillTests.test_24_stale_or_incomplete_acceptance_cannot_be_recorded`

两者读取旧 csm 冻结输入，在 `validate_plan` 处报告 `frozen input changed: downstream_eval/integration/model_connectivity.py`，未到达原本要验证的 stale acceptance 分支。旧 test_20/23/25 本来就失败或错误，当前更早被 Hash 拒绝，不能把它们的新错误原因说成原本已验证通过。SGB `failure_kinds` 聚合字典与旧断言不一致在修改前已存在，本轮未改 SGB 聚合实现。

这是共享实现版本变化与旧测试夹具耦合造成的**新增回归测试阻断**，同时说明旧授权没有放行新代码。历史数据不被修改并不等于历史冻结合同能在新共享代码上重新执行。最小后续工作是将历史兼容测试分开验证“旧合同对新代码必须拒绝”和“新代码使用新建、隔离、无付费批准的测试 fixture 验证 acceptance”；旧版本复现应使用相应冻结源码。不能直接改旧历史清单 Hash、接受旧授权或删去 test_24 断言。本轮未扩大为历史合同迁移工程。

## 11. 调试和中间失败均保留

首次单位夹具缺少 registry 配置、首次 Linux smoke 缺正式生成器挂载、手工 Environment 缺 Harbor 日志挂载均如实保留；改用真实 Trial.create 后 A/B/C 正向 smoke 通过。Windows newline 夹具及 AST fixture 的错误已局部修复，没有改任务测试或 Oracle。

v1 阶段发现仅检查 transport.offline 属性会接受冒充 meter 的 client。先增加 test_25 复现失败，再改为 exact meter 类型及完整 ledger/lease/inner 绑定，同时增加 test_26 验证缺少 inner 不可 fallback。故障前日志 [offline-client-boundary-before-fix.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/logs/offline-client-boundary-before-fix.txt>)；v1 源码保存于 evidence/af-v1-frozen-code。停止旧调度，尚未进入 Trial 的 D_budget/E 进程按记录中断；已完成场景、旧账本和现场均不覆盖。最终使用全部新的 ov-af-v2-* 身份重验，不沿用 v1 的 PASS。

2026-11-21 的只读汇总脚本首次错误地断言所有预算记录都应为 RESPONDED。实际 E 三项按原 fail() 语义记录 UNKNOWN；核对 raw response、Guard 和 Ledger 后修正审计断言，未修改实现、历史验收或 SQLite。失败文本和原脚本分别保留在 [saved-evidence-first-check-failure.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/logs/saved-evidence-first-check-failure.txt>)、[verify_saved_evidence-v1.py](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/verify_saved_evidence-v1.py>)。上次报告脚本写入还因自动审批账户额度限制未执行，本次通过正常权限流程继续，没有绕过审批。

## 12. 保护范围与现场清理

最终重新计算 52,806 个基线文件 Hash，无删除、无非预期变更。包含 47,708 个历史 runs 文件、53 个数据库文件、35 个 authorization JSON 和 38 个正式 AutoSkill4Doc Python 文件；另外两处历史 A/B 外部目录共 31 个文件均不变。旧 Oracle、任务、正式 SkillBank、结构化原型及已有实验材料没有被本轮覆盖。证据：[final_protected_audit.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/final_protected_audit.json>)、[git_status_before.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/git_status_before.txt>)、[git_status_after.txt](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/git_status_after.txt>)。

每个最终 Agent 容器在原生 finally 中 stop/delete，独立 verifier 核查 cleanup.removed=true。2026-11-21 Docker 初始未运行，正常权限后台启动后确认本次三个控制容器均已停止，按完整 ID 核验后仅移除这三个容器。原 `harbor-p0-control-20261018`、`harbor-b1-nine-control-20261029` 均保留，镜像与卷未删除。清理记录：[controller_cleanup_2026-11-21.json](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/controller_cleanup_2026-11-21.json>)。本报告不将临时控制容器清理等同于删除实验材料，所有证据仍在原位置。

## 13. 局限、冻结判定与下一步

- A–F 验证确定性的 Fake 响应下真实系统接线及 fail-closed；不测真实模型决策、Skill 质量、任务成功率或泛化能力。
- FAIR 的 I 是较长接线 fixture；正式生成的 ImprovedSkill 仍需经过新来源 Gate 与公平配置验证。
- D 多项在准入层提前拒绝；完整 UTF-8 decoder/正文重组的单元覆盖不能替代对所有文件系统竞态和上下文边界的证明。
- 原生对象/setup/run 已验；完整付费 Trial.run、真实 Provider 网络链路和正式 Oracle 评分均未执行，也没有本轮授权。
- 完整历史回归存在新增 test_24 阻断，故“无新增失败”条件不成立。**skill-use-v1 冻结：BLOCKED；正式上游 A/B/C 启动：不具备本轮放行条件。**

下一步优先处理新代码与历史兼容测试的隔离夹具，保留旧合同对新代码拒绝的检查，再补一次固定 Linux 环境全范围回归。随后才进行人工审核与版本冻结。不得复用本轮 offline proof 作为正式授权，也不得自动启动正式实验。

## 14. Q1–Q10

| 问题 | 回答 |
| --- | --- |
| Q1 Offline Validation Admission 是否实现？ | 是，独立身份、manifest/proof、输出、来源 Gate、snapshot/Trial/input 绑定和 Fake Ledger。 |
| Q2 正式 paid Admission 是否保留限制？ | 是，正式类 AST 不变、原 URL 不放宽，双向拒绝测试通过；旧合同仍拒绝已变化的共享实现。不能解释为全套历史回归都通过。 |
| Q3 真实 SkillUseTerminus2 是否无模型初始化？ | 是，17 个最终 Trial 的真实构造、MRO、setup、run 及容器证据齐备。 |
| Q4 真实 OpenAI SDK 是否经过原 MeteredTransport？ | 是，28 次 Fake dispatch 前均有原 Ledger RESERVED，SDK 原始 bytes 与落盘 SHA 一致。 |
| Q5 原 reserve/record 是否复用？ | 是，同一 Ledger 和 schema；成功结算与 UNKNOWN 失败消耗均沿原路径。 |
| Q6 Fake Ledger 与正式账本是否隔离？ | 是，15 个批次各自 D:\ASdoc SQLite，身份/path/policy/lease 校验；正式基线数据库未变化。 |
| Q7 A–F 是否全部通过真实 Agent 链路？ | 是，包括七项 D、三个历史 E 和 F；负向场景通过指正确阻断，无实现副作用。 |
| Q8 是否有真实模型或 Provider 请求？ | 无；真实发送方法被禁止、exact MockTransport、固定 loopback URL、双侧 network=none。全部 Oracle UNSCORED。 |
| Q9 是否删除确认无用的旧活动代码？ | 没有删除；引用核查没有发现可安全删除的被替代活动实现，保留仍使用的兼容模块。 |
| Q10 是否具备冻结全部条件？ | 否。两个新增历史 test_24 回归阻断尚未解决，最终状态 BLOCKED。 |

## 15. 可复核命令和证据索引

以下命令只读已保存证据，不启动 Docker/Agent/模型、不新建 Trial、不修改账本：

```powershell
& 'D:\anoconda1\python.exe' -B -X utf8 'D:\AS\AutoSkill-main\degradation_failure_lab\tests\verify_skill_use_offline_e2e.py' 'D:\ASdoc\2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收\data\af-v2-f'
```

全场景原执行命令已经逐条保存在 `data/native-matrix-v2-executions.json` 的 command 数组。那些 ID/输出已消耗，**不能原样再次执行**。确需另做零模型复验时，应使用新 ov-ID、新输出目录和相同固定 Linux 环境，调用 `tests/test_skill_use_offline_e2e.py --output <新绝对路径> --id <新ov-ID> --scenario <场景>`；当前已清理临时控制容器，需要按原只读挂载与网络检查重新建立，不自动复用其他控制环境。

主要证据：

- [17 个 Trial、15 个 Ledger 和完整 wire/fairness 复核](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/resume_2026-11-21_evidence_verification.json>)。
- [原生验收执行时间、命令、退出码](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/native-matrix-v2-executions.json>)。
- [最终 112 项核心及定向回归](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/linux_core_v2.json>) 与 [26 项离线边界测试](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/logs/offline-unit-v2.txt>)。
- [首次固定 Linux 完整回归失败详情](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/linux_regression_after.json>) 与 [修改前基线](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/regression_before_current.json>)。
- [完整保护文件核验](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/data/final_protected_audit.json>) 与 [临时容器清理证明](<D:/ASdoc/2026-11-11_skill-use-v1离线Admission与Transport阻断修复及AF端到端验收/evidence/controller_cleanup_2026-11-21.json>)。

完成后停止，等待人工审核。本报告未授权任何付费调用或正式 A/B/C 执行。
