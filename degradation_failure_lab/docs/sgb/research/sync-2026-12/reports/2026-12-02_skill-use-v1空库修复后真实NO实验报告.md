# skill-use-v1 空库修复后真实 N/O 实验结果报告

日期 2026-12-02（北京时间）  
实验 `suv1-20261202-e1-live-smoke`，任务 `monitoring_gap_brief_classifier_001`，O 组固定 `b1m01g04` 原始 SkillBank。

## 1. 执行结果

**N 组已真实启动，并通过 E1 首轮检查。第二次模型请求在计量 transport 中失败，批次按原协议止停。O 组未启动。两组均无 Oracle 得分。** [批次结果](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/batch_results.json) · [正式止停记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/batch_stop.json)

| 组别 | Trial | 执行状态 | 预算占用 | Oracle |
| --- | --- | --- | --- | --- |
| N · NoSkill | `suv1-e1-live-smoke-n` | `STOPPED`。首轮成功，第二次请求止停 | 2/6 | `UNSCORED`。评分未启动 |
| O · OriginalSkill | `suv1-e1-live-smoke-o` | `NEW`。未创建 Trial | 0/6 | 未执行 |

## 2. 人工授权与真实启动检查

两份获批 SHA256 与落盘文件一致。人工冻结审核回执、精确合同批准证据及正式授权均已落盘。既有 `activate` 完成两组准入验证，建立了新的执行清单和独立 SQLite 账本，启动时请求数为 0。结束后重新验算了执行清单的 96 项 SHA256。 [冻结回执](D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/data/skill-use-v1_freeze_review_receipt.json) · [执行合同](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/skill_use_contract.json) · [批准证据](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/HUMAN_APPROVED.json) · [授权记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/authorization.json) · [执行清单](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/execution_manifest.json) · [激活日志](D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/logs/downstream-smoke-live-activation.txt)

| 启动检查 | N | O |
| --- | --- | --- |
| 固定镜像、配置、任务和来源 Gate | 通过 | 通过 |
| 真实只读挂载 | 空目录为只读 | 7 份 Skill 的哈希匹配，全部写打开返回 `EROFS (30)` |
| 容器网络和 Oracle 隔离 | 通过 | 通过 |
| 正式 Harbor Trial 的运行时检查 | 网络、挂载、安装均再次通过 | 未进入正式 Trial |

两组启动检查使用专用无模型探针容器。正式 O 组的 Agent 日志仍为空缺。 [启动检查日志](D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/logs/downstream-smoke-live-preflight.txt) · [N 运行时安装](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-installation.jsonl) · [N 运行时网络](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-network-isolation.jsonl)

## 3. Skill 发现、选择、读取和规则应用

| 观测 | N · NoSkill | O · OriginalSkill |
| --- | --- | --- |
| 发现 | `NOT_AVAILABLE`，空索引，0 个候选 | 启动检查验证 7 个安装项。真实 Agent 未收到索引 |
| 选择 | 不适用。真实首轮没有选择命令，Guard 接受了任务命令 | 未观测 |
| `FULL_READ` | 不适用。没有 Skill 文件读取 | 未观测 |
| `FULL_DELIVERED` | 不适用。没有 Skill 正文传送 | 未观测 |
| 规则应用 | 无可用 Skill。协议输出保留 `UNKNOWN` | 无 Agent 行为或生成代码可评议 |

N 的首个实际请求含“当前没有可用 Skill”的指令，未出现选择占位符。真实 HTTP 200 响应调用任务目录检查、写入 `/workspace/agent_output.py` 草稿并运行 `py_compile`。终端回到了提示符且无编译错误输出。轨迹保留了草稿命令及终端结果。该批次没有生成绑定 Oracle 的候选工件或 JUnit。 [N 原始请求、响应及 Guard 轨迹](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-skill-use.jsonl) · [工具轨迹](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-tool-actions.jsonl) · [正式 Agent 结果](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/result.json)

## 4. 第二次请求失败与预算

| N 请求 | 计量状态 | HTTP 状态 | 输入估算（含保留） | 已确认输入 / 缓存 / 输出 tokens |
| --- | --- | --- | --- | --- |
| 1 | `RESPONDED` | 200 | 2204 | 1959 / 0 / 1116 |
| 2 | `UNKNOWN` | 无记录 | 4217 | 未知 |

第二次请求通过了 wire 检查和预算预留，随后在记录 HTTP 状态之前失败，Guard 记为 `TRANSPORT_OR_BUDGET_REJECTED`。两次输入估算合计 6,421 tokens，低于每 Trial 100,000 的上限。单次估算均低于 20,000，请求数也未达到 6 次或全局 12 次上限。批次将该失败归类为 `infrastructure_failure`。 [请求分派](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-model-dispatch.jsonl) · [HTTP 记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/trials/suv1-e1-live-smoke-n/p1-observer/p1-model-http.jsonl) · [独立账本](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-e1-live-smoke/budget.sqlite3)

现有处理会把底层 transport 异常收敛为 `BudgetStop`，并由外层再次写入账本。日志只能定位失败边界，无法确认第二个请求是否到达服务端、是否计费、或具体在哪个连接阶段失败。已确认第一个请求共 3,075 tokens，第二次实际用量和总费用未知。实际占用 2/12，账本保留第二次预留。协调器结果为 `2`，以批次状态和账本为准。 [异常封装与预算记账](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/request_budget.py:243>) · [Guard 对传输异常的记录](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:378>) · [观察器错误记录](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/p1_observer.py:143>) · [启动器日志](D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/logs/downstream-smoke-live.txt)

## 5. 结论与保全

本次真实 N 首轮没有重现旧批次的 `KNOWLEDGE_SET_ALREADY_FROZEN`，并推进到了任务工具执行。这验证了 E1 修复后的首轮行为。由于第二次传输失败，O 的相关 Skill 选择、读取、正文送达及规则应用仍无真实试验数据，两组得分无法比较。 [旧批次分析](D:/AS/analyize/2026-12-01_skill-use-v1真实实验结果与整体研究设计审查报告.md) · [独立轨迹与账本核验](D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/evidence/live_smoke_evidence.json)

新批次已止停，专用控制容器和两组启动检查容器均为退出状态。旧批次 47 项文件及原设计和上游 38 项产物的 SHA256 均匹配。本轮只运行获批的新批次，沿用冻结预算、无重试和正式 Oracle 入口。 [保全与关闭核验](<D:/ASdoc/2026-12-02_skill-use-v1空库提示E1修复与复验准备/evidence/live_preservation_and_closure.json>)
