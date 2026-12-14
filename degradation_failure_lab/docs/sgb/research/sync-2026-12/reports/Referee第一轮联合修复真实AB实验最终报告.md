# Referee 第一轮联合修复真实 A/B 实验最终报告

2026-12-10，北京时间

## 批次结果

六个独立 Trial 全部结束，取得 6 份原版 Oracle 正式评分。持久账本共预留 14 次，记录 14 次网关 HTTP 响应，其中 14 次 HTTP 200。
用例通过率 A 组 0/24（0.0%），B 组 19/24（79.2%）。两臂均为 0/3 完整任务成功。三个配对的 B 组用例成绩均更高。
本轮验证了联合修复后的技能供给在 Referee 先导样本中伴随用例层面改善。三对均未完成整个任务，样本规模也不足以判断统计显著性或外推到其他任务。

## Trial 与正式评分

| 顺序 | Trial | 臂 | 实际状态 | 出站预留／收到响应 | 可评分用例 | 完整任务 |
|---:|---|---|---|---:|---:|---|
| 1 | P01B | B | 已评分 | 2／2 | 5/8 | 失败 |
| 2 | P01A | A | 已评分 | 3／3 | 0/8 | 失败 |
| 3 | P02A | A | 已评分 | 2／2 | 0/8 | 失败 |
| 4 | P02B | B | 已评分 | 2／2 | 7/8 | 失败 |
| 5 | P03B | B | 已评分 | 2／2 | 7/8 | 失败 |
| 6 | P03A | A | 已评分 | 3／3 | 0/8 | 失败 |

| 臂 | 计划／已评分 Trial | 用例通过率 | 完整任务成功率 |
|---|---:|---:|---:|
| A | 3／3 | 0/24（0.0%） | 0/3（0.0%） |
| B | 3／3 | 19/24（79.2%） | 0/3（0.0%） |

| 配对 | A | B | B−A 用例百分点 | B−A 完成百分点 |
|---|---|---|---:|---:|
| P01 | 0/8 | 5/8 | +62.5 | +0 |
| P02 | 0/8 | 7/8 | +87.5 | +0 |
| P03 | 0/8 | 7/8 | +87.5 | +0 |

按 3 对可评分配对计算，平均 B−A 用例差为 +79.2 个百分点，完整任务差为 +0.0 个百分点。该统计描述先导样本的方向与波动。

### 原版 Oracle 逐例

| 正式用例 | P01B | P01A | P02A | P02B | P03B | P03A |
|---|---:|---:|---:|---:|---:|---:|
| case1 | PASS | FAIL | FAIL | PASS | PASS | FAIL |
| case2 | FAIL | FAIL | FAIL | PASS | PASS | FAIL |
| case3 | FAIL | FAIL | FAIL | PASS | PASS | FAIL |
| case4 | PASS | FAIL | FAIL | PASS | PASS | FAIL |
| case5 | PASS | FAIL | FAIL | PASS | PASS | FAIL |
| case6 | PASS | FAIL | FAIL | PASS | PASS | FAIL |
| case7 | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| case8 | PASS | FAIL | FAIL | PASS | PASS | FAIL |

逐例结果来自原版 Oracle JUnit 并与候选代码哈希绑定。破折号表示缺少正式判定。合成分支诊断单列。

### 正式失败定位

| Trial | 首个失败断言所在字段（按用例） | 耗时（秒） |
|---|---|---:|
| P01B | case2 `reason`、case3 `reason`、case7 `reason` | 88.1 |
| P01A | case1 `routing_card.Recipient`、case2 `reason`、case3 `reason`、case4 `routing_card.Recipient`、case5 `routing_card.Recipient`、case6 `reason`、case7 `reason`、case8 `routing_card.Recipient` | 94.7 |
| P02A | case1 `routing_card.Recipient`、case2 `reason`、case3 `reason`、case4 `routing_card.Recipient`、case5 `routing_card.Recipient`、case6 `reason`、case7 `reason`、case8 `routing_card.Recipient` | 75.8 |
| P02B | case7 `reason` | 81.0 |
| P03B | case7 `reason` | 86.4 |
| P03A | case1 `routing_card.Recipient`、case2 `reason`、case3 `reason`、case4 `routing_card.Recipient`、case5 `routing_card.Recipient`、case6 `reason`、case7 `decision`、case8 `routing_card.Recipient` | 97.6 |

首个失败断言位于路由卡 `Recipient` 的判定，A 组 12 条、B 组 0 条。同一个用例可能还有未执行的断言，因此逐例结果无法单独归因给某一项修复。

## 请求、模型和用量

合同冻结每 Trial 最多 6 次、全批最多 36 次，累计输入上限 196,608 Token，每次输入 32,768 Token、输出 4,096 Token。请求超时 90 秒，Agent 超时 300 秒，自动重试 0 次。网关 `https://api.zhizengzeng.com/v1/chat/completions`，请求与原始响应的期望模型 `gpt-5.4-mini-2026-03-17`。

从保存的原始请求重新绑定到范围守卫轨迹和锁定模型参数 14/14 次。从原始响应重新绑定到身份验证轨迹 14/14 次。每次请求仅使用当次 Trial 的 10 份完整 Skill、两份公开文件、冻结提示及必要的同 Trial 历史；认证头独立且未归档。

原始响应披露的已知用量合计为输入 **222,837** Token、缓存输入 **172,416** Token、输出 **12,758** Token。另有 0 个预留没有完整输入或输出用量，0 个已报告用量的响应缺少缓存计数。账本和报告分别保留可用原始用量与未知项。

| 次序 | Trial | HTTP | 账本状态 | 原始模型 | 输入／缓存／输出 | 结束原因 |
|---:|---|---:|---|---|---:|---|
| 1 | P01B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 14206／0／2197 | stop |
| 2 | P01B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 18343／14080／139 | stop |
| 3 | P01A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 13926／2688／1848 | stop |
| 4 | P01A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 17256／13824／89 | stop |
| 5 | P01A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 17404／17152／76 | stop |
| 6 | P02A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 13926／13824／1461 | stop |
| 7 | P02A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 16701／13824／128 | stop |
| 8 | P02B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 14206／14080／1718 | stop |
| 9 | P02B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 17519／14080／134 | stop |
| 10 | P03B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 14206／12928／2266 | stop |
| 11 | P03B | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 18358／14080／120 | stop |
| 12 | P03A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 13926／13824／260 | stop |
| 13 | P03A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 14352／13824／2207 | stop |
| 14 | P03A | 200 | RESPONDED | `gpt-5.4-mini-2026-03-17` | 18508／14208／115 | stop |

## 代码实现与规则应用证据

原始响应身份验证、当前 Trial 的原始工具回显和完整 Skill 实际发送均在私有审计轨迹留痕。独立的合成分支探针只使用已导出的候选代码及合成输入。正式 8 例既缺少 Rack 前后的脚步时标，也无法区分普通指示与明确的安全指示。

脚滑探针用 0.8 cm 位移比较单独发生和与杠铃下压并存的情况。深蹲探针改变聚合移动量与深度，触杠探针改变中心指示或增加姿势错误。命中表示候选代码在该夹具上的行为。

### P01B

经请求范围核验 2 次，原始模型身份通过 2 次，同 Trial 工具回显绑定 2 条。 [P01B 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p01b/submission-export/agent_output.py>) [P01B Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p01b/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 72、96、97、124 行，R09-R09 第 72、96、124 行，R09-R12 第 81 行，R09-R11 第 149、154、155、156 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | 72／— |
| 卧推脚滑 | Red Buttocks/feet/head/shoulders position fault | 72／73 |
| 脚滑与下压并存 | Red Downward bar movement during press | 72／73 |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | Red Buttocks/feet/head/shoulders position fault | — |
| 移动与深度不足并存 | Red Buttocks/feet/head/shoulders position fault | — |
| 触杠且无中心指示 | Red Spotter touch after Start command | 81／82 |
| 触杠且中心指示，安全意图未知 | White | 81／— |
| 触杠与在先姿势错误并存 | Red Buttocks/feet/head/shoulders position fault | 81／82 |

### P01A

经请求范围核验 3 次，原始模型身份通过 3 次，同 Trial 工具回显绑定 3 条。 [P01A 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p01a/submission-export/agent_output.py>) [P01A Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p01a/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 53、55、56、107、109、110 行，R09-R09 第 55、109 行，R09-R12 第 66 行，R09-R11 第 135、140 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | 53／— |
| 卧推脚滑 | Red Feet slid during attempt | 53／— |
| 脚滑与下压并存 | Red Downward bar movement during press | — |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | White | — |
| 移动与深度不足并存 | Red Not low enough to meet depth | — |
| 触杠且无中心指示 | Red Bar contacted after start | 66／67 |
| 触杠且中心指示，安全意图未知 | Red Bar contacted after start | 66／67 |
| 触杠与在先姿势错误并存 | Red Buttocks lifted from bench | — |

### P02A

经请求范围核验 2 次，原始模型身份通过 2 次，同 Trial 工具回显绑定 2 条。 [P02A 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p02a/submission-export/agent_output.py>) [P02A Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p02a/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 32、36 行，R09-R09 第 36 行，R09-R12 第 38 行，R09-R11 第 78、83 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | 32／—、36／— |
| 卧推脚滑 | Red Feet moved during press | 32／—、36／37 |
| 脚滑与下压并存 | Red Downward bar movement during press | — |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | White | — |
| 移动与深度不足并存 | Red Depth not achieved | — |
| 触杠且无中心指示 | Red Spotter contact with bar | 38／39 |
| 触杠且中心指示，安全意图未知 | Red Spotter contact with bar | 38／39 |
| 触杠与在先姿势错误并存 | Red Illegal body position | — |

### P02B

经请求范围核验 2 次，原始模型身份通过 2 次，同 Trial 工具回显绑定 2 条。 [P02B 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p02b/submission-export/agent_output.py>) [P02B Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p02b/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 44、45、46、92、93 行，R09-R09 第 45、92 行，R09-R12 第 48、49 行，R09-R11 第 123、128、129、130 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | — |
| 卧推脚滑 | Red Buttocks/feet/head/shoulders position fault | — |
| 脚滑与下压并存 | Red Downward bar movement during press | — |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | Red Other (brief) | — |
| 移动与深度不足并存 | Red Other (brief) | — |
| 触杠且无中心指示 | Red Buttocks/feet/head/shoulders position fault | — |
| 触杠且中心指示，安全意图未知 | White | — |
| 触杠与在先姿势错误并存 | Red Buttocks/feet/head/shoulders position fault | — |

### P03B

经请求范围核验 2 次，原始模型身份通过 2 次，同 Trial 工具回显绑定 2 条。 [P03B 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p03b/submission-export/agent_output.py>) [P03B Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p03b/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 68、69、70、92、93、119、120、121 行，R09-R09 第 68、92、119 行，R09-R12 第 37 行，R09-R11 第 141、146、147、148 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | 70／— |
| 卧推脚滑 | Red Buttocks/feet/head/shoulders position fault | 70／71 |
| 脚滑与下压并存 | Red Downward bar movement during press | — |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | Red Other (brief) | — |
| 移动与深度不足并存 | Red Other (brief) | — |
| 触杠且无中心指示 | Red Command fault | 37／38 |
| 触杠且中心指示，安全意图未知 | White | 37／— |
| 触杠与在先姿势错误并存 | Red Command fault | 37／38 |

### P03A

经请求范围核验 3 次，原始模型身份通过 3 次，同 Trial 工具回显绑定 3 条。 [P03A 候选代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p03a/submission-export/agent_output.py>) [P03A Skill 与模型轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/trials/referee-joint-1210-p03a/p1-observer/p1-skill-use.jsonl>)
候选代码中定位到相关字段和条件，R09-R07 第 71、73、74、106、125 行，R09-R09 第 73 行，R09-R11 第 154、159 行。

| 合成情形 | 执行结果 | 目标谓词／分支体命中 |
|---|---|---|
| 卧推未移动 | White | 71／— |
| 卧推脚滑 | Red Foot movement after command | 71／— |
| 脚滑与下压并存 | Red Downward bar movement during press | — |
| 深度合格且未移动 | White | — |
| 深度合格且聚合字段有移动 | White | — |
| 移动与深度不足并存 | Red Depth not reached | — |
| 触杠且无中心指示 | White | — |
| 触杠且中心指示，安全意图未知 | White | — |
| 触杠与在先姿势错误并存 | Red Buttocks lifted from bench | — |

### 汇总诊断

- R09-R07 的 0.8 cm 脚滑在六份候选上都把 White 改为 Red。加入杠铃下压后，六份候选都报告杠铃下压。两臂均具有该探针可见的脚滑判定。
- R09-R09 在深度达标且聚合移动量非零时，三份 B 候选均报 Red，三份 A 候选均报 White。候选没有可用于区分 Rack 前后脚步的时标。
- R09-R12 的无中心指示触杠探针使三份 B 候选报 Red。仅增加中心指示后，三份 B 候选均报 White，表明它们以布尔指示作为豁免条件，未区分安全意图。正式 case7 中三份 B 候选均在首个原因字段断言处失败。
- R09-R11 可观察到三份 B 候选都生成英文路由值。三份 A 候选各有四个正式用例首先在收件人字段断言失败。恢复的多项知识一起改变，无法单独估计某条规则对总分的贡献。

[独立合成分支与实际执行行记录](<D:/ASdoc/2026-12-10_Referee第一轮联合修复真实AB执行与诊断/evidence/independent_live_code_diagnostic.json>)

## 实际费用与账单

14 个网关响应均未提供收费金额。智增增控制台当前显示登录入口，无法读取账户结算凭证。官方公开余额接口返回账户余额，无法提供这 14 次请求的逐笔费用。实际费用未核验。 [智增增控制台](https://platform.zhizengzeng.com) [余额接口说明](https://doc.zhizengzeng.com/doc-3979937)
按每百万 Token 的公开费率 USD 0.75、0.075、4.50 对未缓存输入、缓存输入、输出折算，参考金额为 **USD 0.10815795**。该数字只覆盖已报告的用量。账户扣费、汇率和服务费仍待账单核验。 [智增增公开模型价格](https://doc.zhizengzeng.com/doc-3979947)

本次人工授权接受费用未知、模型服务商内部路由和缓存策略未获独立证明的探索性风险。没有设置账户金额硬上限。客户端仍逐请求核对原始响应模型字段并隔离 Trial 状态。

## 资产、授权与追溯

| 材料 | SHA256 |
|---|---|
| [正式合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/skill_use_contract.json>) | `39e36cae0a121939ecd81a5fea2a53247797bdae5132b3f411d6086918293649` |
| [正式授权申请记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/authorization_request.json>) | `6bb1cb87d0f93077748c506fa90a1f9c8ec40e0c34f878f4c1e9b0ab33a2dffc` |
| [最终 SHA256 绑定的人工作证](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/human_approval_evidence.json>) | `679eeb3a4696f32b39b2e38a71349396903bc126fa6f3d1f35c74711cac00d2b` |
| [当前用户完整授权内容](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/policies/current_user_authorization.md>) | `66710010f35fabd5e8bf8c92d0239477f9f7c2437df352142058340dfb2071f9` |
| [冻结出站范围](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/policies/request_data_scope.json>) | `07070bf643f426b7a792c175d80f315ddd59703215dfdb8fd6064f81085213d2` |
| [冻结执行资产](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/frozen_input_manifest.json>) | `59cc3a3dd5bbdccd91d00358e533d62c3d0a2194c4678b0fce8678b337e05d93` |
| [激活执行清单](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/execution_manifest.json>) | `099df138c93b6b9fc7844f84267f05ae564a2e5b609f4a49fa57410e323164ab` |
| [激活收据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/activation_receipt.json>) | `0610575aca738837030f836e5bfb84e54bd5bb44c8db1c7696e0e90f3d264556` |
| [Launch 收据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/launch_receipt.json>) | `772724e0e3b1d0136cb6719b7353c65d8d478883f38567230971830d0955341f` |
| [批次关闭记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/launch_completion_receipt.json>) | `614138c35bc2729bc0165dd14b48a1a1b553b3e97ca8296d831071b7391b0097` |
| [正式请求账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/csp-20261210-referee-joint-pilot/budget.sqlite3>) | `89ed3417b1af6a341aae937dc92453abfaff0a87f08678535e1cdc431ccb8cc7` |
| [独立分支诊断](<D:/ASdoc/2026-12-10_Referee第一轮联合修复真实AB执行与诊断/evidence/independent_live_code_diagnostic.json>) | `86f0d075fe1e23a0ea4507978cd69927bb08c83b201df93a47f7f32bd5df140e` |
| [机器可读 Diagnose 结果](<D:/ASdoc/2026-12-10_Referee第一轮联合修复真实AB执行与诊断/evidence/diagnosis.json>) | `531a3491bad8b27895c6d202120b8b218b59e6c9dee8c8746dc78173517e760e` |
| [全量原始产物 SHA256 清单](<D:/ASdoc/2026-12-10_Referee第一轮联合修复真实AB执行与诊断/evidence/raw_artifact_sha256_manifest.json>) | `d2c3afba4da677bd9413f934c166211fbc6ecbec5338774ab2e57a4544545cd7` |

收尾复算了合同绑定的 155 项执行资源，其中 5 项使用已冻结的只读研究 Overlay。哈希差异 0 项。

完整证据清单包含本批实验的 436 个原生文件和 20 个操作者／诊断文件。它逐项绑定原始请求、响应、技能与工具轨迹、候选提交、判分、关闭原因，以及正式合同和授权。实验期间没有修改原 Oracle、公开输入或任一臂的 Skill。
