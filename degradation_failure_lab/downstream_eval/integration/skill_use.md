# skill-use-v1 通用使用协议

这是新实验的显式 opt-in 入口。历史 Clean pair 和 CorrectedSkill 的文件、授权、账本及运行记录保持原样。正式 execute 入口没有 prepare、authorize 或预算重置副作用，不会自动启动实验。独立离线 prepare 仅创建分析目录中的 Fake 验收材料，见下文。

## 唯一通用入口与复用

- 原生 Agent：`downstream_eval.integration.skill_use_agent:SkillUseTerminus2`。
- 协调入口：`downstream_eval.sgb.skill_use.execute(...)`。它调用原 `runner.execute_batch`，仅在这次调用中将协议检查分派至 `validate_configs`；不会将 skill-use-v1 冒充成 clean-pair-v1。
- `SkillUseHooks` 保留 `AuditedTerminus2 → Scrapy041Terminus2 → CompatibleTerminus2 → P1ObservationMixin` 的 setup、网络隔离、只读挂载/EROFS、终端执行及结束哈希校验；不替换 Terminus-2 循环。
- 复用原持久化 `Ledger`、`MeteredTransport`、`remote_hashes`、readonly overlay、`ExposureHooks._capture_controller_reads`，以及历史 guard 的 SHA256 和仅换行规范化函数。
- 历史 `corrected_skill`/`corrected_skill_r03` 入口只用于原冻结实验，不作为多 Skill 通用入口。`skill_usage.py` 的宽松历史统计继续由旧 runner 输出，不能作为本协议的送达证明；权威记录为 `p1-skill-use.jsonl` 和 `skill_use_v1.json`。

## 执行屏障

首次成功 HTTP 响应必须采用原生 JSON 响应结构，且有且仅有一个专用选择/读取动作。示例中的 ID 和理由来自公开任务与索引：

```json
{"analysis":"选择相关规则","plan":"独立读取","commands":[{"keystrokes":"skill-use-v1 {\"trial_id\":\"NEW-TRIAL\",\"select\":{\"SKILL-ID\":\"公开任务相关性理由\"},\"skip_remaining\":null}\n","duration":0.2}],"task_complete":false}
```

这不是 shell 命令。控制器解析严格 JSON（拒绝重复键、附加动作、额外字段和非有限数），再通过 environment.exec 执行固定的只读 Python 读取器。模型提供的 keystrokes 不送入 shell。不得在此响应附带代码写入命令；整批动作验证通过前没有工具副作用。

选择集合冻结到 Trial 结束。`skip_remaining` 为非空理由时才将未选项标为 `SKIPPED_IRRELEVANT`；null 只表示没有对剩余项作出相关性判断。空选择必须说明全部不相关。空 SkillBank 首次正常响应可直接求解。预算失败后不能改称无关继续运行。

每份选中 Skill 的全部 UTF-8 包内文件（包括 references）和 manifest 显式 `dependencies` 的闭包都必须读取；未知依赖、二进制文件、异常路径或符号链接拒绝执行。此版本不按自然语言链接猜测跨包依赖。

按 4096 bytes 分块读取真实容器 stdout，检查文件路径、offset、总长度、base64 和逐块哈希，检查全 Bank 读取前后哈希。SKILL.md 必须具有 frontmatter。只规范化 CRLF/CR 为 LF，不删除任何语义空格、缩进或终端控制字符。正文一旦匹配才生成随机 observation ID，并绑定实验、Trial、快照、Skill、路径、byte SHA256 和 normalized-body SHA256。

在 `SkillUseTransport.handle_async_request` 检查真正序列化的 HTTP request bytes：每份完整 observation frame 必须恰好一次出现在 user/tool 消息，assistant 回显不算证据。初次及每次后续实现请求都检查；全文不可用摘要替代。成功 HTTP 响应且原生解析响应一致后，才发放一次性的工具动作许可。许可绑定完整动作列表，不能篡改或重放。任何缺失、HTTP 失败或预算拒绝均永久停止该 Trial。

屏障的范围是 **Skill 选择/读取阶段与实现阶段的分离**。实现阶段仍执行原生通用终端命令；本协议不是任意 shell/Python 程序的读写静态分析器。其保证是：所选知识全部验证送达前，没有实现动作；显式后续 Skill 读取动作被拒绝。对已完整送达内容的任意终端再读取不构成新的送达证据。需要动态扩展知识集合的实验应另行修订协议，不能绕过此限制。

## 新实验所需冻结合同

所有路径按既有固定 Linux 控制容器解析。不得直接修改或重用历史实验目录。

`skill_use_contract.json` 包含：

- `protocol_id: skill-use-v1`、独立 `experiment_id`、已有 registry 中的 `task_id`。
- `conditions`：Trial 标签映射到 `NoSkill`、`OriginalSkill`、`ImprovedSkill`，`order` 与 `trials` 顺序相同。
- `budget`：原限制，6 请求/Trial、20000 input/request、100000 input/Trial、2048 completion/request、45 秒/request、300 秒 Agent、90 秒 setup、60 秒 verifier、0 重试。
- `global_http_limit`：明确授权且不大于 `6 × Trial 数`。
- 每个 `trials[label]`：`trial_id`、`snapshot_id`、`manifest_path`、`config_path`、`readonly_overlay`、`origin`。origin 含真实 `binding_id`、`snapshot_id`、`generator_run_id`。

每份 manifest 含 `arm`、`snapshot_id`、`generator_run_id`、`staged_root`、`files`（包内相对路径到 byte SHA256）、`metadata`（Skill ID 到 name/description）和可选 `dependencies`。NoSkill 的 files/metadata 必须为空；其他组使用各自的内容副本。

`approval_request(contract_path)` **仅返回批准证据必须匹配的字段，不授予批准**。人工证据为该字段集合加 `status: HUMAN_APPROVED`；`authorization.json` 为同一集合加 `status: AUTHORIZED` 与 `approval_evidence: {path, sha256}`。旧 CorrectedSkill 合同、不同 experiment、不同合同 hash 均拒绝。正式证据只能来自真实明确授权；测试里的 OFFLINE_FAKE_APPROVAL 仅位于临时测试目录。

`execution_manifest.json` 必须冻结合同、profile、manifest、配置、批准证据、网络与只读 overlay、所有 staged 文件、任务文件、真实 Gate 以及实现依赖。现有真实 generation/source Gate 和 SkillBank binding 仍验证。现有账本 policy 必须精确匹配：scope 为 `skill-use-v1/<task>/<experiment>`，trials/order/budget/files/limits 与合同一致；缺少账本即失败，不创建替代账本。

`validate_configs` 比较所有条件：只允许 Trial 身份、manifest 路径和经验证的只读 treatment mount 路径不同。模型、任务、指令、环境、超时、网络、权限、采样及预算均相同。仍保留当前 MeteredTransport 的固定模型/服务限制，不宣称可运行任意 provider。

新的运行封装调用 `execute(root, output, execution_config, run_trial=原native_trial, grade=原grade, exposure=原exposure, task_success=原task_success)`；保留可信 submission export 和原独立 Oracle。正式接入需先准备新的合同、运行时验收、人工批准和独立账本。离线验收不创建这些生产授权；真实运行回调只能在独立 offline_validation 身份和 Fake Transport 下用于无模型验收。

## 日志与评分

`p1-skill-use.jsonl` 保存统一身份、发现/读取/送达状态、实际 wire payload hash、请求与响应 ID、完整 stdout 与 observation 绑定；它位于 Agent 不可写的控制器 sibling observer 目录。

- INDEX_EXPOSED 仅表示成功请求含索引；安装器 discovered_ids 不作为模型选择。
- DISCOVERED 表示模型显式选择；FULL_READ 表示完整容器正文已验证。
- FULL_DELIVERED 仅在包含完整正文的真实 HTTP 请求得到成功响应后记录。
- BLOCKED_CONTEXT_BUDGET 不会退化成部分正文求解。
- application_status 默认 UNKNOWN，评分通过不改变此状态。
- `bind_score` 在 Agent 结束后把原评分 candidate SHA256、唯一 JUnit、测试计数绑定到 `skill_use_v1.json`。超时/无有效评分为 UNSCORED。它只读取评分产物，不执行或修改 Oracle。
- 人工应用注释须绑定 reviewer、source_evidence、code_location、code_sha256，可标注 APPLIED/APPLIED_PARTIAL/NOT_APPLIED/INCORRECT；不是模型自述证据。

## 离线复现

Windows：设置 PYTHONPATH 为 lab、lab/src、lab/tests，CORRECTED_SKILL_TEST_TMP 指向 D:\ASdoc 中独立空测试目录，使用 Python `-B -X utf8 -m unittest -v test_skill_use test_skill_use_history test_skill_use_admission`。

测试只使用 MockTransport、FakeEnvironment 和隔离账本。历史 fixture 只保存原文件相对路径、SHA256 与故障位置；绝不执行历史模型命令。六个截断样例从历史终端差异确定缺失跨度，再在新 observation/wire 上注入相同内容丢失；这是失效机制回归，不是重跑历史 Agent。

上述 Mock 单元测试不代替原生验收。真实 Docker/Harbor/Agent/SDK 的离线接线由下述独立入口验证。本文不构成付费运行许可。

准备正式配置时，应在固定 Harbor 环境内将配置经过 `TrialConfig.model_validate(...).model_dump(mode='json', exclude_none=True)` 规范化后再冻结，保证运行时序列化与冻结文件逐字段相同。仅允许源码已定义的无害环境默认值；额外网络主机、额外挂载、强制重建、不同资源策略，以及扩大有效时限的 timeout multiplier 都会拒绝。不得利用 resume/source_trial 或 load_trajectory 重复使用旧 Trial。

授权合同还必须具有 `inputs`：项目相对路径到 SHA256 的映射，覆盖 profile、各条件 manifest/config/overlay、所有 Skill 文件、任务文件、真实 Gate 与执行代码依赖。先冻结这些输入，再请求人工批准合同哈希。合同、授权文件和证据文件本身由最终 execution_manifest 冻结，避免自引用哈希。仅重新计算 execution_manifest 或账本 policy，不能使旧批准覆盖已更换的 Skill；对应拒绝测试为 test_44。

## 独立 offline_validation 入口

`downstream_eval.sgb.offline_validation.prepare(root, output, validation_id, task_id, trials, provider_id, script)` 只允许创建新的 `D:/ASdoc` 分析子目录（固定 Linux host mount 下的同一目录）。它执行原始任务、来源、生成 Gate 和 SkillBank binding 核验，复制原始冻结包，冻结执行源码、任务、配置、响应脚本及验收脚本。输出 `offline_manifest.json`、`offline_validation.proof.json` 和原 Ledger schema 的 `fake_budget.sqlite3`。不生成 `authorization.json` 或 HUMAN_APPROVED，不修改原账本。

`execute(..., run_kind='offline_validation', run_trial=真实原生回调, provider_factory=显式Fake工厂)` 是同一通用协调入口的独立分支。该分支拒绝正式 config、grade/exposure/task_success 回调及其他模式混用；读取冻结 manifest，执行真实 OfflineValidationAdmission，复用 begin/attach/reserve/headers/response/fail/finish。单次启动锁与原 lease 防止重跑，失败保留预算预留。所有结果为 UNSCORED，不进入 Oracle。

真实 `SkillUseTerminus2` 使用同一 MRO、父类构造器、setup、发现/读取/送达机制和原生循环。新增选项只允许精确的 `offline_validation` 模式。Agent 初始化须处于与 manifest、Trial、独立 ledger 绑定的进程内验证 session；缺少该 session 直接拒绝。paid 仍要求原完整人工批准合同，offline session 不能进入 paid。

`integration.offline_http.session` 只接受精确 `httpx.MockTransport` 和 manifest 中一致的 Fake Provider ID。控制进程必须是只有 lo 的 network=none Linux 容器，不能持有真实 Provider 环境凭据。唯一端点为 `http://127.0.0.1:9/skill-use-v1/v1/chat/completions`，该端点由进程内 Fake transport 消费，不开启端口。原 MeteredTransport 的生产 URL 白名单保持不变。离线能力绑定实际 transport/handler、ledger 对象、Trial 和 lease；无 Fake 不会回退原生网络。SDK Client 必须关闭 trust_env、redirect 和 mounts，SDK/外层重试仍为 0。

原生验收脚本为 `tests/test_skill_use_offline_e2e.py`，必须在固定 Harbor 控制环境中明确传入新的 `--output`、`--id ov-...` 与 `--scenario`。A/B/C、D 的七类故障、E 的三份原响应、F 以及 FAIR 都调用真实 `Trial.create`、真实 Environment 和真实 Agent；只更换响应来源。`tests/verify_skill_use_offline_e2e.py` 独立断言 wire bytes、冻结正文、原预算预留、EROFS、network=none、写入副作用与清理证据，输出 `acceptance.json`。历史 E 响应仅用于应被 Guard 拒绝的工具选择，不允许实际执行。

FAIR 是三条件接线检查：N 使用空 bank，O 使用一份原始冻结包，I 使用更长的两包测试副本；I 是测试标签，不代表改进算法质量。三个条件共享模型、任务、权限和全部预算，不会为较长正文增加 tokens。下游效果与上游生成质量须由另行授权的正式实验评价。
