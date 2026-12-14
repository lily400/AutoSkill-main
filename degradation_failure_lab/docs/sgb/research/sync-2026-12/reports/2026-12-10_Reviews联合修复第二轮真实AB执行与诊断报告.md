# Reviews 联合修复第二轮真实 A/B 执行与诊断

2026-12-10，北京时间。实验 `csp-20261210-reviews-joint-protocolfix-replication`。

**真实批次已停，后续 Trial 保持未运行。** 共获得 0/6 个可评分 Trial、0/3 对完整配对。整项任务完成率、用例通过率和配对差值均不可估计。

## 授权、执行与停止状态

合同 SHA256 为 `bd4dabfb60571314610ee88b341b8c263138384e190fcbf61753255c65ea02a2`，新授权申请 SHA256 为 `79e8e4377d5dcb0a6982be92269a5e9b011fd43e436a85ba7e425cc02d473743`，数据范围 SHA256 为 `694c1345989e12484be7790f73817afe683b8aadf4c6752900e49aa6682c9794`。Activate 于 16:20:39 完成，Launch 于 16:22:05 进入控制器，终态时间为 16:34:03（北京时间）。 全局实际预留 1/36 次，每 Trial 上限为 6。客户端日志确认 1 份请求体已发出，账本登记了 0 个 HTTP 状态，收到的原始响应为 0 份。 自动重试为 0，无补跑或追加预算。停止 Trial 为 P01A。门禁记录为 `TRANSPORT_OR_BUDGET_REJECTED`。保留该 Trial 的原始请求、传输失败日志、轨迹和账本状态。[停机快照](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/batch_stop.json>) `revfix-1210-p01a/request/1` 已发送请求体，读取 HTTP 响应头时触发 `httpx.ReadTimeout`。冻结的读超时为 45 秒，预留到记录失败经过 45.83 秒。未收到 HTTP 状态、模型字段或响应体，模型身份和服务端实际处理或扣费无法核验。该笔预留为 `UNKNOWN`，其后五个 Trial 未启动。[原始传输失败证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/trials/revfix-1210-p01a/p1-observer/p1-model-errors.jsonl>) [Activate 回执](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/activation_receipt.json>) · [Launch 入口回执](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/launch_receipt.json>) · [Launch 完成回执](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/launch_completion_receipt.json>) · [实际预算账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/budget.sqlite3>)

## 正式成绩

未评分的 Trial 保留独立状态。Task Completion Rate 的分子是七例全过的数目，分母是组内可评分 Trial。Case Pass Rate 以可评分 Trial 中的全部用例为分母。三对 A/B 分别减去配对内 A 的结果。缺失值的上下界只表示可能范围。[冻结评价口径](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/policies/measurement_protocol.json>)

| Trial | 独立 Trial ID | 请求预留 | 正式 Oracle | Trial 耗时（秒） | 原始响应 Token（输入 / 缓存输入 / 输出） | 停机原因 |
| --- | --- | ---: | --- | ---: | --- | --- |
| [P01A](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/trials/revfix-1210-p01a/agent/trajectory.json>) | revfix-1210-p01a | 1 | 未评分 | 70.5 | 部分缺失 / 部分缺失 / 部分缺失 | TRANSPORT_OR_BUDGET_REJECTED |
| P01B | revfix-1210-p01b | 0 | 停机后未执行 | — | — / — / — | — |
| P02B | revfix-1210-p02b | 0 | 停机后未执行 | — | — / — / — | — |
| P02A | revfix-1210-p02a | 0 | 停机后未执行 | — | — / — / — | — |
| P03A | revfix-1210-p03a | 0 | 停机后未执行 | — | — / — / — | — |
| P03B | revfix-1210-p03b | 0 | 停机后未执行 | — | — / — / — | — |

| 组 | 可评分 / 计划 | 整项任务完成率 | 用例通过率 | 按计划计的完成率范围 | 按计划计的用例通过率范围 |
| --- | ---: | ---: | ---: | --- | --- |
| A | 0/3 | 不可估计 | 不可估计 | 0.0% 至 100.0% | 0.0% 至 100.0% |
| B | 0/3 | 不可估计 | 不可估计 | 0.0% 至 100.0% | 0.0% 至 100.0% |

| 配对 | 试验顺序 | B−A 整项任务差 | B−A 用例差 | 整例通过转失败 | 详情字段通过转失败 |
| --- | --- | --- | --- | --- | --- |
| P01 | A→B | 不可估计 | 不可估计 | — | — |
| P02 | B→A | 不可估计 | 不可估计 | — | — |
| P03 | A→B | 不可估计 | 不可估计 | — | — |

若对缺失 Trial 的结果取 0 到 1 的可能值，计划三对平均整项任务差范围为 -100.0 个百分点 至 +100.0 个百分点，平均用例通过率差范围为 -100.0 个百分点 至 +100.0 个百分点。三对为探索性样本，以上估计仅作描述。首轮没有合并计分。[机器可读配对结果](<D:/ASdoc/2026-12-10_Reviews联合修复第二轮真实AB执行与诊断/evidence/reviews_replication_real_diagnosis.json>)

## 首轮协议故障复现检查与外发审计

新协议保持原始消息。真实响应中有 0 次省略 `task_complete` 后通过响应门禁，有 0 次省略 `duration` 后通过，记录到 0 次按 1.0 秒默认值匹配工具许可。次数为零表示本次运行未观察到该缺省路径。技术回归及六个 Mock Trial 的覆盖另行保留。

1 条请求核对到本组完整 Skill、公开任务、冻结指纹和范围许可。1 条请求的历史与同一 Trial 的上一回复逐条对应。已核对 1 个 Agent 的断网、只读 Skill 和独立可写挂载。网关为 `https://api.zhizengzeng.com/v1/chat/completions`，返回 `gpt-5.4-mini-2026-03-17` 的原始响应有 0 份，通过响应门禁 0 份，记录到截断 0 次。服务商内部路由与缓存机制未经独立核验。[发送范围](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/policies/request_data_scope.json>) · [逐请求 SHA256、模型身份和原日志行号](<D:/ASdoc/2026-12-10_Reviews联合修复第二轮真实AB执行与诊断/evidence/reviews_replication_real_diagnosis.json>)

原始响应报告的 Token 合计为输入 UNKNOWN，其中缓存输入 UNKNOWN，输出 UNKNOWN。缓存字段非零出现 0 次。账本与原始响应分别保存，未计量字段不作零用量。账户实扣金额未知，合同没有账户级金额硬上限。

## 知识、实现与行为

R07-R07 固定四段模板和 R07-R08 动态 Issue 有原文依据。首错优先级由公开任务约定。冻结 B 的全文交付、候选中的实现、官方执行观测和最终裁决分别列出。固定段统计检查四段结构及三个固定段。Issue 独立逐字核对。每个通过评分的 Trial 有 6 个正式异常用例。[源知识及 Oracle 差异](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/data/r07r08_source_oracle_audit.json>)

| Trial | Skill 交付 | 实现证据 | 六个异常例的执行表现 | 正式第 5 例 |
| --- | --- | --- | --- | --- |
| P01A | 未确认 | — | — | — |
| P01B | 未确认 | — | — | — |
| P02B | 未确认 | — | — | — |
| P02A | 未确认 | — | — | — |
| P03A | 未确认 | — | — | — |
| P03B | 未确认 | — | — | — |

无正式评分记录。

第 5 例单独保全是否拒绝、是否保留原始值及字段、是否明确说明小写拼写以及是否逐字通过 Oracle。Oracle 的精确 Issue 省略显式小写后缀。如本轮没有可评分 Trial，以上语义和逐字差异仅来自冻结依据，无法从本批次判断知识是否进入代码或实际行为。没有额外调用或重跑 Oracle。只根据已有候选与评分侧观测定位失分字段，不对多个错误并存时的实际执行作推断。

## 证据归档

[原始运行文件与 SHA256](<D:/ASdoc/2026-12-10_Reviews联合修复第二轮真实AB执行与诊断/evidence/real_trial_artifact_manifest.json>) · [诊断、逐例裁决与请求计量](<D:/ASdoc/2026-12-10_Reviews联合修复第二轮真实AB执行与诊断/evidence/reviews_replication_real_diagnosis.json>) · [原始请求、响应与 Agent 轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/trials>) · [候选独立评分证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/csp-20261210-reviews-joint-protocolfix-replication/outcomes>) · [本轮人工授权绑定](<D:/ASdoc/2026-12-10_Reviews联合修复第二轮真实AB执行与诊断/evidence/current_chat_approval.json>)。

两次实验的预算、授权和成绩分别保存。此次运行前的沙盒进程映射到隔离的凭据目录，经授权使用项目 DPAPI 加载器核对可用性，未发测试请求。Activate 在断网容器中进行，独立账本零预留起步。此报告从已有运行证据生成。
