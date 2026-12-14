# skill-use-v1 传输诊断复验真实 N/O 实验结果报告

日期 2026-12-02（北京时间）  
实验 `suv1-20261202-transport-live-smoke`，Monitoring 任务 `monitoring_gap_brief_classifier_001`，O 组使用 `b1m01g04` 的 7 份原始 Skill。

## 1. 执行与 Oracle 结果

**N 组完成执行和评分，通过 1/10。O 组首轮 HTTP 200 后，模型提交了 Skill 名称，Guard 要求目录 UUID，选择被拒绝。批次按原规则停止。** [批次结果](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/batch_results.json>) · [止停记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/batch_stop.json>)

| 组别 | Trial 状态 | 请求预留 | Oracle |
| --- | --- | --- | --- |
| N · NoSkill | `DONE`，任务用例未全通过 | 4/6 | `SCORED`，1/10。case9 通过，case0–case8 失败 |
| O · OriginalSkill | `STOPPED`，首轮选择失败 | 1/6 | `UNSCORED`，评分阶段未进入 |

N 的第一轮接受空库提示并执行任务命令。四次 HTTP 请求均成功返回，第二次未重现此前传输失败。绑定 Oracle 的最终代码保留了空 `CANONICAL_MAPPING`，所有未映射名称回退到 `NOT_SPECIFIED_IN_CH8`。Oracle 工件对代码 SHA256 和 JUnit 均已核对。 [N 真实 wire 轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-n/p1-observer/p1-skill-use.jsonl>) · [N 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/outcomes/N/oracle/score/agent_output.py:27>) · [正式 JUnit](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/outcomes/N/oracle/score/verdict/junit.xml>) · [N 评分](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/outcomes/N/result.json>)

## 2. O 组的发现、选择、读取、送达和规则应用

| 项目 | 实际证据与结论 |
| --- | --- |
| 安装与网络 | 正式 O 容器安装 7/7，文件哈希匹配。七次写打开均返回 `EROFS (30)`。容器网络隔离通过。 |
| 发现 | 七项索引完整出现在第一笔真实请求中。模型明确点名「监测现状分类盘点」，理由与分类任务相关。协议对七项均只记录到 `INDEX_EXPOSED`。 |
| 选择 | 首轮仅发一条选择命令，Trial ID、时长 0.2、结束换行及其余字段均符合要求。 `select` 的键填了「监测现状分类盘点」，清单键为 `e06899c5-8a22-534b-824e-521cbd791fd0`，触发 `INVALID_SELECTION_OR_SKILL_ID`。 |
| `FULL_READ` | 0 份。未发放读取工具许可。 |
| `FULL_DELIVERED` | 0 份。没有第二笔 O 请求，首笔请求中只有 Skill 索引信息，未发现整份正文。 |
| 规则应用 | O 没有产出候选代码或执行任务工具，协议标记 `UNKNOWN`。N 为空库，Skill 规则应用不适用。 |

[O 真实 wire 轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [实际索引](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-skill-index.xml>) · [O 的原始 Skill 清单](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/manifests/O.json>) · [Guard 的精确键检查](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:207>) · [O 正式运行只读证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-readonly-skills.jsonl>) · [O 正式运行网络证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-network-isolation.jsonl>)

新诊断在真实 O 日志中记录 `first_failure.stage=response_guard`、`observed_http_status=200`、最后成功阶段 `receive_response_body`，预留号为 5。外层 `BudgetStop` 保留原止停逻辑。SDK 的响应钩子未走完，`p1-model-http` 因此显示空状态，但 SQLite 的 `http_status` 和原始响应均为 200。这次止停的位置由响应与 Guard 证据共同确认。 [O 首次异常](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-model-errors.jsonl>) · [O SDK 钩子](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-model-http.jsonl>) · [SQLite](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/budget.sqlite3>)

## 3. 真实请求和 Token

| 组别 | 已预留 | HTTP 200 原始响应 | 输入 | 缓存输入 | 输出 | 输入＋输出 |
| --- | --- | --- | --- | --- | --- | --- |
| N | 4 | 4 | 11,810 | 6,528 | 1,707 | 13,517 |
| O | 1 | 1 | 3,179 | 0 | 234 | 3,413 |
| 合计 | **5/12** | **5** | **14,989** | **6,528** | **1,941** | **16,930** |

缓存输入为输入子集。N 的数字与账本逐笔匹配。O 的第 5 笔因 Guard 拒绝保留 `UNKNOWN` 账本状态，表内用量取自经过原始响应哈希核对的 Provider usage。实际收费仍为 `UNKNOWN`。未发生额外 Trial 或自动重试。 [逐请求和 Token 核对](<D:/ASdoc/2026-12-02_skill-use-v1传输诊断修复与复验准备/evidence/live_smoke_evidence.json>) · [独立预算账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/budget.sqlite3>)

## 4. 启动和保全

获批两份哈希与落盘文件匹配。冻结回执和人工批准证据保存后，最终启动检查通过固定依赖、任务资源、N/O 挂载定义、DNS 与 TLS。既有 `activate` 以零请求初始化独立账本和正式执行清单。收尾核对了 96 个冻结输入。 [合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/skill_use_contract.json>) · [冻结回执](<D:/ASdoc/2026-12-02_skill-use-v1传输诊断修复与复验准备/data/skill-use-v1_freeze_review_receipt.json>) · [人工批准](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/HUMAN_APPROVED.json>) · [正式授权](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/authorization.json>) · [最终启动检查](<D:/ASdoc/2026-12-02_skill-use-v1传输诊断修复与复验准备/logs/live-final-preflight.txt>) · [激活日志](<D:/ASdoc/2026-12-02_skill-use-v1传输诊断修复与复验准备/logs/live-activation.txt>) · [执行清单](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/execution_manifest.json>)

本次专用控制容器已停止。历史 E1 止停批次的 49 项文件及再早批次的 47 项文件均通过 SHA256 核对。两个正式 Trial 各启动一次，原 860 项和离线验收沿用既有结果。当前证据确认真实索引送达及选择拒绝，O 组未取得规则应用或 Oracle 得分，因此本次不具备配对得分结论。 [关闭、历史保全和 Token 核验](<D:/ASdoc/2026-12-02_skill-use-v1传输诊断修复与复验准备/evidence/live_closure_verification.json>)
