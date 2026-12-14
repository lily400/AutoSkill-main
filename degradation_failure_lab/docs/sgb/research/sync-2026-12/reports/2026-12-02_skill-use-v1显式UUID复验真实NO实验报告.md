# skill-use-v1 显式 UUID 复验真实 N/O 实验报告

日期 2026-12-02（北京时间）  
实验 `suv1-20261202-uuid-live-smoke`。Monitoring 任务，`b1m01g04` 的 7 份原始 Skill。

## 1. 执行和 Oracle

**N 组完成，Oracle 为 1/10。O 组完成正确 UUID 选择并完整读取 3 份 Skill。后续请求的正文被 Harbor 的长度限制截断，Guard 在发送前止停。O 未进入评分。** [批次结果](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/batch_results.json>) · [止停记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/batch_stop.json>)

| 组别 | Trial 状态 | 实际模型请求 | Oracle |
| --- | --- | --- | --- |
| N · NoSkill | `DONE`，任务用例未全通过 | 2 | `SCORED`，1/10。case9 通过，case0–case8 失败。 |
| O · OriginalSkill | `STOPPED`，发送前正文核验失败 | 1 | `UNSCORED`，无 JUnit。 |

N 的空库提示被正常处理。代码和由原 Oracle 生成的 JUnit 逐项查验并与记录的代码 SHA256 绑定。 [N 真实轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-n/p1-observer/p1-skill-use.jsonl>) · [N 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/outcomes/N/oracle/score/agent_output.py>) · [N 的 JUnit](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/outcomes/N/oracle/score/verdict/junit.xml>)

## 2. Skill 发现、选择、读取及应用

O 的真实容器安装 7/7，7 份文件写打开均返回 `EROFS`，网络隔离通过。首笔请求中出现含七项 `<skill_id>` 的完整索引。模型使用精确 UUID 选择首要的「监测现状分类盘点」，并说明它与监测分类和缺口识别直接相关。另两项作为任务要求中标准化和伙伴关系行动的辅助参考被选中。 [O 真实选择与读取](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [首轮实际索引](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-skill-index.xml>) · [只读验证](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-readonly-skills.jsonl>) · [网络隔离](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-network-isolation.jsonl>)

| 选中的 Skill | 真实 UUID | `FULL_READ` | 本地第二笔请求草稿内的完整观察框 | `FULL_DELIVERED` |
| --- | --- | --- | --- | --- |
| 监测现状分类盘点 | `e06899c5-8a22-534b-824e-521cbd791fd0` | 是 | 完整 | 未成立 |
| 标准化监测协议开发流程 | `63e9dc24-8ebf-599c-967d-ea48f95f3bed` | 是 | 正文中段缺失 | 未成立 |
| 监测优先级与伙伴协作扩展规划 | `2e20b098-1522-5524-adee-7cb1a319ee2e` | 是 | 完整 | 未成立 |

三份 `FULL_READ` 均有经逐文件、整篇 UTF-8 正文和绑定 Hash 核对的观察记录。观察工具返回含全部三份正文，合计 **13,181 字节**。随后 Harbor 的 `_run_agent_loop()` 将该返回交给原生 `_limit_output_length()`，上限参数为 10,000 字节。终端观察日志记录中间 **3,182 字节**被省略，含截断标记的输出为 10,069 字节。该输出逐字出现在 O/2 的本地待发载荷中。标准化 Skill 的开始和结束标记仍在，完整帧和完整正文均无法匹配。 [真实读取工具轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-tool-actions.jsonl>) · [原生长度限制](<D:/AS/AutoSkill-main/degradation_failure_lab/.external/harbor-full/src/harbor/agents/terminus_2/terminus_2.py:736>) · [Agent 循环中的限制调用](<D:/AS/AutoSkill-main/degradation_failure_lab/.external/harbor-full/src/harbor/agents/terminus_2/terminus_2.py:1629>) · [终端观察记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-terminal-frames.jsonl>) · [逐帧核验](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/uuid_delivery_forensics.json>)

Guard 以 `FULL_BODY_ABSENT_FROM_WIRE_CONTEXT` 拒绝 O/2，诊断阶段为 `wire_precheck`，HTTP 状态和预留号为空。两份完整观察框也留在未发送的草稿，故本次实际确认的 `FULL_DELIVERED` 为 **0**。O 只有读取前的选择理由，没有读取后的模型决策或候选代码，规则应用状态为 `UNKNOWN`。N 为 NoSkill，Skill 应用不适用。 [O Guard 失败记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-model-errors.jsonl>) · [SDK 请求及预留](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-model-http.jsonl>) · [O 最终协议状态](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-skill-use-outcome.jsonl>)

## 3. 请求、Token 和成本

| 组别 | 模型 HTTP 200 | 输入 Token | 缓存输入 | 输出 Token | 总 Token | LiteLLM 参考成本（USD） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N | 2 | 6,707 | 1,792 | 1,557 | 8,264 | 0.01082715 |
| O | 1 | 3,477 | 0 | 325 | 3,802 | 0.00407025 |
| 合计 | **3/12** | **10,184** | **1,792** | **1,882** | **12,066** | **0.01489740** |

缓存输入已包含在输入总数。表中的 Token 从三条原始响应的 Provider usage 逐条核对，与 SQLite 一致。O/2 没有提交为 HTTP 请求。成本为 LiteLLM 模型价格表的参考值，合同无已核费率或 Provider 账单，实际收费为 `UNKNOWN`。 [逐请求原始 usage 与账本核对](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/live_smoke_evidence.json>) · [N 的 SDK 用量](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-n/p1-observer/p1-model-responses.jsonl>) · [O 的 SDK 用量](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-model-responses.jsonl>) · [独立账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/budget.sqlite3>)

## 4. 授权及保全

两份获批哈希与落盘文件匹配。冻结回执、精确合同授权、正式 execution manifest 与独立账本通过原 `activate` 创建与校验，初始预留为零。检查了固定运行时、任务资源、两组配置、只读挂载定义、DNS 和 TLS。结束时复核 96 项执行清单输入。 [合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/skill_use_contract.json>) · [冻结回执](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/data/skill-use-v1_freeze_review_receipt.json>) · [批准证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/HUMAN_APPROVED.json>) · [正式授权](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/authorization.json>) · [最终启动检查](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/logs/live-final-preflight.txt>) · [激活日志](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/logs/live-activation.txt>) · [执行清单](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/execution_manifest.json>)

本批次和专用控制容器均已停止。历史 91、49、47 项实验文件及 38 项上游和设计材料通过 SHA256 复核。两个正式 Trial 各启动一次，自动重试为零。此次证据确认 UUID 选择和真实完整读取已通过，留待后续验证的是完整正文能否抵达模型、规则应用和 O 组评分。 [结束与保全证据](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/live_closure_verification.json>)
