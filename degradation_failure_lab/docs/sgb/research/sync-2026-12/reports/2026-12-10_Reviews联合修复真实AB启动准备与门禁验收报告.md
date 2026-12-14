# Reviews 联合修复真实 A/B 启动准备与门禁验收

北京时间 2026 年 12 月 10 日。实验 `csp-20261210-reviews-joint-pilot`。

**本轮尚不具备真实启动条件。** Reviews 的历史来源、A/B 冻结资产、断网 Docker 原生链路和两个运行顺序已验收。账户实际费率、可执行的货币上限、固定快照路由及跨 Trial 缓存隔离待核实。解决后须重封合同并取得绑定新 SHA256 的人工授权。真实模型请求、付费 Trial、付费账本均为 0。

## 归档和研究对象

已复核 12 月 9 日归档检查点与两份正式归档报告、知识缺陷总表、任务映射、A/B 完整 SkillBank、SHA256 发布清单、冲突和 Oracle 泄漏审计、配对设计、预算、合同和授权草案。Reviews 两臂各 50 个文件，49 个非目标文件一致。两组仅从冻结版本读取单一目标 UUID 的各自完整 Skill，原版任务和 Oracle 七例在两组共用。[完整 SkillBank SHA256 核验](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/Reviews_AB完整SkillHash核验.md>) [归档与参考文件逐项哈希](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/data/reviews_ab_hash_verification.json>)

R07-R07 恢复原文四段错误模板，R07-R08 恢复动态缺列、非法原值和大小写的 Issue 描述。公开任务独立维持首错优先级。case5 的大小写源语义要求与 Oracle 逐字文本存在差异，后续分别报告语义和正式分数。两处补丁均与历史审阅字节一致，原版 Oracle 资产已重哈希。[源文、传播轨迹及 case5 审计](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/R07-R08源知识与Oracle差异审计.md>)

## 原生门禁与数据范围

| 问题 | 结论 |
| --- | --- |
| 已通过 Docker 原生零模型验收？ | 通过。冻结控制器、Agent、评分器与 SDK，6 个独立 Trial、18 个实际 Mock 请求、两组各一次原版七例评分绑定。 |
| 两种配对顺序一致？ | A→B、B→A、B→A 的六个首请求，移除各臂唯一目标全文 frame 后相同。复核容器隔离和各自独立的后续会话。 |
| 本次实际发送符合最小化？ | 18 个原生 SDK 正文仅含本组专项 Skill、公开任务和必要的本 Trial 上下文。没有真实网关出站。 |
| 合同绑定哪些冻结资产？ | SHA256 逐项绑定 123 个已物化输入，覆盖指定 Skill、全部任务和 Oracle、模型配置、执行器、OCI、数据范围、预算和评价。账户级发布证据待补。 |
| 预算有无上限？ | 3 对、6 Trial，每 Trial 至多 6 次、全实验 36 次，自动重试 0 次。公开公式参考上界为人民币 11.71 元。账户适用的货币硬上限待确认。 |

冻结合同 SHA256 为 `8adbd87e4a238d4ac8f89200879a32107af6ae63586dcb19db9af5d6afd92410`。冻结输入清单 SHA256 为 `42f9639d84dfdd61a5a515cf6a1d3bf3a3f91a636106fa1fa848440df1a1ab8e`。申请已绑定该合同，只供审阅。真实账户事项关闭后，应对变化重新计算 SHA256 并重新签发申请。[原生 Docker 验收](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/Reviews原生Docker零模型验收报告.md>) [实际请求体审计](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/实际HTTP请求数据范围审计.md>) [正式 native 合同](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/native/csp-20261210-reviews-joint-pilot/skill_use_contract.json>) [冻结输入及证据清单](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/frozen_inputs_manifest.json>) [机器可读授权申请](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/joint_ab_authorization_request_reviews_native.json>)

## 评价与停止条件

先导配对锁定顺序 A→B、B→A、B→A。每臂三个独立 Trial，模型参数和预算成对相同。主要指标为可评分 Trial 中严格七例全过的比例、用例通过率、B−A 配对差和可评分性。缺失单列，保留任务和用例比例上下界。知识恢复和送达、静态代码实现、实际分支与行为、正式 Oracle 得分分别复核。辅助指标包含非目标回退、运行时间、Token、缓存命中、失败及截断。三对只用于观察方向和运行波动。[冻结评价口径](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/native/csp-20261210-reviews-joint-pilot/policies/measurement_protocol.json>) [配对与请求等价证据](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/data/pair_order_and_wire_equivalence.json>)

越界输入、正文偏差、重复、预算超限和未验证授权均拒绝分发。HTTP 失败、输出截断、未知扣费、错模型、缓存证据偏离或不可评分触发停止，保留账本与原始状态。后续 Trial 标为未运行。无自动重试或追加预算。[冻结预算配置](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/native/csp-20261210-reviews-joint-pilot/policies/budget_ledger_configuration.json>) [原生次数与拒绝](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/evidence/native03/native_global_budget_boundary.json>) [失败和截断回执](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/evidence/native03/native_acceptance.json>)

## 剩余启动条件

1. 核实该账户实际输入、缓存输入和输出价，包括适用汇率、计费规则和可执行的支出上限。
2. 核实该账户对指定模型快照的实际路由、无回退和有效上下文限制。
3. 取得网关缓存禁用或 Trial 级隔离的证据，核实方式须保留成对请求正文等价。
4. 将上述结果绑定进新的最终合同及清单，由人工按最终 SHA256 单独授权。

来源核验用现有冻结函数和历史产物，只读核验；Docker 独立复核选定原包与来源门禁的哈希。合成候选的两个 0/7 只表明七例均被正式评分流程读到，本轮没有真实先导得分。启动准备在人工审核处暂停。[公开模型、网关费率和缓存核验](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/模型版本与费用核验.md>) [正式评分时限回执](<D:/ASdoc/2026-12-10_Reviews联合修复真实AB启动准备与门禁验收/evidence/native04/formal_scorer_deadline_acceptance.json>)
