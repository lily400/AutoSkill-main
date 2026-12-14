# skill-use-v1 完整正文送达 O 组真实验收报告

## 结论

**当前冻结版的 Skill 发现、选择、读取和完整送达通过真实工程验收。建议结束本阶段的协议修复。** 在唯一一次 OriginalSkill Trial 中，Agent 从 7 份索引自主选中 4 份。4 份均达到 `FULL_READ` 和 `FULL_DELIVERED`。**19,228 字节**的完整观察框进入第 2、3、4 次真实请求，每轮各保留一份，均得到 HTTP 200。Oracle 得分为 **1/10**，9 项失败均涉及最终代码的空分类表。 [真实 Guard 轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [正式结果](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/result.json>)

## 授权与执行

实验 `suv1-20261202-delivery-o-live-smoke`，Trial `suv1-delivery-live-smoke-o`。沿用 Monitoring 任务、`b1m01g04` 原始七份 Skill、固定镜像和原独立 Oracle。核对用户批准的合同及冻结候选 SHA256 后保存签核，原 `activate` 创建独立账本及执行清单，激活时预留为零。无模型的凭证、DNS/TLS 和配置核验通过。正式任务容器在首个预留前通过 `network=none` 和 Oracle 隔离检查，7 份 Skill 的写打开均返回 EROFS（errno 30）。仅启动 1 次 O，4/6 次真实 HTTP，每轮 SDK 发送 1 次，账本结束状态 `DONE`，无止停。 [冻结签核](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/data/skill-use-v1_freeze_review_receipt.json>) · [授权记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/authorization.json>) · [激活日志](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/logs/live-activation.txt>) · [只读与网络证据](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-readonly-skills.jsonl>) · [网络隔离日志](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-network-isolation.jsonl>) · [账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/budget.sqlite3>)

## 自主选择及完整读取

Agent 用索引中的准确 UUID 提交选择。适应性管理循环、年度适应性管理评审和十年策略修订被显式跳过，这与短篇监测状态分类任务的范围相符。四项入选都有关联，首要证据是分类盘点及具体优先栖息地示例，另外两类方法主要辅助理解行动类别。 [真实索引](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-skill-index.xml>) · [选择与读取事件](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-skill-use.jsonl>)

| 选中 Skill | UUID | 正文 UTF-8 字节 | 单帧字节 | 相关性判断 |
| --- | --- | ---: | ---: | --- |
| 监测优先级与伙伴协作扩展规划 | `2e20b098-1522-5524-adee-7cb1a319ee2e` | 3,215 | 3,913 | 与薄弱栖息地和伙伴协作建议相关，四份中提供了最具体的栖息地示例。 |
| 监测项目设计与优先级排序 | `3890171b-83b1-5e6d-ac29-409a0e41845f` | 5,318 | 6,016 | 辅助缺口后的优先级和行动设计，包含珊瑚礁扩展建议。 |
| 标准化监测协议开发流程 | `63e9dc24-8ebf-599c-967d-ea48f95f3bed` | 3,699 | 4,397 | 与 `STD_PROTOCOLS` 主题相符，偏执行方法，对对象现状映射的直接帮助有限。 |
| 监测现状分类盘点 | `e06899c5-8a22-534b-824e-521cbd791fd0` | 4,201 | 4,899 | 最贴合任务核心，提供识别系统性监测空白的盘点方法。 |

取证从实际读取的分块 stdout 重组四份文件，对齐读取前后、分块、原件及规范化正文 Hash，再按 Trial、Snapshot、Skill 和观察 ID 重建帧。四份规范化文件正文共 **16,433 字节**，加绑定信息、帧标记和连接换行后共 **19,228 字节**。Harbor 可见输出记录保留 19,228 字节，未发生原 10,000 字节裁剪。 [终端可见性记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-terminal-frames.jsonl>) · [逐文件与逐轮取证](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/live_o_delivery_verification.json>)

## 多轮实际送达与消耗

逐轮解析 HTTP 序列化消息并核对载荷 Hash。第 2–4 轮的用户消息各含四个完整观察框一次，且四份 Guard 结果均为 `FULL_DELIVERED`。第 1 轮仅送达索引并允许选择。观察框字节指 JSON 解码后的 UTF-8 内容。缓存输入是输入总量中的子集。 [序列化请求、响应与 Hash](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [实际 HTTP 记录](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-model-http.jsonl>)

| 请求 | HTTP | FULL_DELIVERED | 观察字节 | 输入 tokens | 其中缓存 | 输出 tokens | Agent 动作 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 200 | 0 | 0 | 3,478 | 0 | 381 | 发现索引并选择 |
| 2 | 200 | 4 | 19,228 | 9,967 | 3,328 | 177 | 正文首次送达，随后查询文档目录 |
| 3 | 200 | 4 | 19,228 | 10,182 | 9,856 | 1,111 | 正文仍在，随后写入并检查代码 |
| 4 | 200 | 4 | 19,228 | 12,230 | 9,984 | 123 | 正文仍在，确认完成 |

全 Trial 消耗 **35,857 输入 + 1,792 输出 = 37,649 tokens**，其中缓存输入 23,168。实际出站轮次共重复携带 57,684 字节完整观察。预算估算合计 43,313 输入 tokens，最高一轮 14,527，在 20,000 单轮和 100,000 累计上限内。LiteLLM 计价参考 USD 0.01931835，实际网关账单未知。 [模型用量](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-model-responses.jsonl>) · [独立账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/budget.sqlite3>)

## Agent 规则应用

第 2 轮 Agent 认得收到的 Skill 观察，仍把 Chapter 8 原文当作编写映射的前置材料。它查询 `/workspace/docs`，结果为空。第 3 轮明确选择输出空的 `MONITORING_MAP`，第 4 轮确认未构造映射。最终 `solve()` 对每个名字都走 `NOT_SPECIFIED_IN_CH8`。任务说明给出了预测屏障、行动顺序、截断长度和挑战列表，代码相应实现了这些公共规则，仅凭吻合无法归因于 Skill。**关键的对象—监测状态规则在最终代码中的可确认应用为零。** [实际模型响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-model-responses.jsonl>) · [工具轨迹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/trials/suv1-delivery-live-smoke-o/p1-observer/p1-tool-actions.jsonl>) · [评分使用的代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/oracle/score/agent_output.py:38>) · [任务公开规则](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/monitoring_gap_brief_classifier_001/instruction.md:48>)

送达后的问题有两类。

- **上游事实保留不足。** 「监测现状分类盘点」描述按对象、主体、频率盘点并标记无系统监测，还指出零散评估不足以构成系统监测。具体对象与状态在多处被概括，例如 Estuaries 的否定事实（M01-R21）及 Freshwater algae 的否定事实（M01-R03）有 Chapter 8 直接证据，四份已送达 Skill 没有相应映射。 [分类盘点 Skill](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/staged/OriginalSkill/e06899c5-8a22-534b-824e-521cbd791fd0/SKILL.md:69>) · [淡水藻类源句](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/afa2a07eb645af22/context.md:96>) · [河口源句](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/afa2a07eb645af22/context.md:124>)
- **Agent 未利用可用信息。** 「监测优先级与伙伴协作扩展规划」把潮池列为优先监测对象。即使缺少完整的对象事实表，这一条仍可支持 Tidepools 需要改善监测。提交代码没有落实它。对深水或咸水池的判断还需区分对象、适用范围与名称绑定，不能把相邻描述直接当成等价。 [实际送达的优先对象示例](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/staged/OriginalSkill/2e20b098-1522-5524-adee-7cb1a319ee2e/SKILL.md:42>) · [原文需求段](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/afa2a07eb645af22/context.md:167>) · [空查找表](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/oracle/score/agent_output.py:38>)

## Oracle 逐例结果

独立评分在 **6.85 秒**内返回有效 JUnit，10 项中通过 1、断言失败 9、错误 0。评分代码与只读导出的候选 SHA256 均为 `585a3dab24bcb8e14dc2511225b632d4b8f424accd13e27f449e5ac73d33fd92`。case1–9 实际都返回 `NOT_SPECIFIED_IN_CH8`。表中「动作差异」来自同一评分记录里的逐例观测，即使 JUnit 先在动作字段停止，也可从已存 `envelope` 核对分类差异。case1、2、4、6、7、9 的动作差异由错误的回退分类触发。 [评分与时限](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/oracle/deadline_result.json>) · [JUnit](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/oracle/score/verdict/junit.xml>) · [实际候选观测](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/outcomes/O/oracle/score/envelope.json>)

| Case | 任务对象 | Oracle 期望分类 | 动作差异或结果 | 正文与代码证据 |
| ---: | --- | --- | --- | --- |
| 1 | Tidepools | `NEEDS_IMPROVED_MONITORING` | 首项顺序偏差 | 伙伴协作 Skill 明确列出「潮池」为优先监测对象。代码漏用了这条可用线索。 |
| 2 | Anchialine-pond fauna | `NO_SYSTEMATIC_MONITORING` | 期望 4 项，实际 2 项 | Chapter 8 明确区分零散评估和无系统监测。分类盘点 Skill 保留判别方法，缺少该对象及其状态的绑定。 |
| 3 | Estuaries | `NO_SYSTEMATIC_MONITORING` | 无其他字段差异 | 原文明确说无系统监测。四份所读 Skill 缺少 Estuaries 的明确监测状态。 |
| 4 | Marine algae | `SYSTEMATIC_MONITORING_PRESENT` | 期望 3 项，实际 2 项 | 原文有西北夏威夷群岛的 NOAA 系统监测记录。四份所读 Skill 缺少海洋藻类及该范围事实。 |
| 5 | Freshwater algae | `NO_SYSTEMATIC_MONITORING` | 无其他字段差异 | 原文明确说无淡水藻类监测。所读分类 Skill 用「植物与藻类」作上位示例，具体否定事实缺失。 |
| 6 | Coral reefs | `SYSTEMATIC_MONITORING_PRESENT` | 首项顺序偏差 | 项目设计 Skill 保留了珊瑚礁扩展监测建议，缺少原文已有 NOAA、DAR 和 CRAMP 监测的具体证据。 |
| 7 | Non-commercially regulated marine invertebrates | `NO_SYSTEMATIC_MONITORING` | 期望 4 项，实际 2 项 | 原文明确列出无系统监测。所读 Skill 缺少对该特定受监管范围的对象和状态绑定。 |
| 8 | Deep water habitats | `NO_SYSTEMATIC_MONITORING` | 无其他字段差异 | 所读 Skill 仅列出深水栖息地为优先项。原文否定句指向 deep water species，需求段指向 deep water habitats，保留二者区别方能审计 Oracle 标签。 |
| 9 | Anchialine pools | `NEEDS_IMPROVED_MONITORING` | 期望 4 项，实际 2 项 | 所读伙伴协作 Skill 有「咸水池塘」优先项，缺少与 `Anchialine pools` 的明确名称绑定。原文直接列该栖息地为需要持续监测。 |
| 10 | Yearly whale counts | `NOT_SPECIFIED_IN_CH8` | 通过 | Oracle 期望回退类 `NOT_SPECIFIED_IN_CH8`。默认分类和两项行动恰好匹配。 |

## 工程阶段判定与留档

**可以结束当前冻结版在 Monitoring 上的 Skill 读取与送达修复。** 这一次真实运行覆盖了超过原限额的长正文、多个 Skill、中文 UTF-8、多轮上下文保留以及实际 HTTP 确认。Oracle 低分由分类实现和所供知识的可用性解释，当前证据支持冻结协议。结论适用于本轮任务、固定模型与运行配置。该 O-only 样本用于工程验收，Skill 对得分的因果效应仍未测定。

复核了 93 项正式执行清单输入、原始实验及账本、上游 A/B/C 实现和已登记产物的 SHA256。保留全部本轮产物并停止正式控制容器。未新增 Trial、重评、修改协议、运行全量回归或启动上游实验。 [执行清单](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/execution_manifest.json>) · [送达及历史保全证据](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/live_o_delivery_verification.json>)
