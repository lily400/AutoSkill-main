# B1-Clean 十任务 Agent Skill 发现、读取与应用专项审计

日期：2026-11-06（北京时间）。范围：原始十任务正式 B1-Clean 实验；本轮只读历史数据、离线检查和协议设计。

## 1. 结论、范围和证据标准

**1/10 任务完全没有模型驱动的 Skill 正文读取；6/10 存在正文未完整送达；3/10 在同一响应中安排读取和写代码；5/10 至少有一份完整正文先于实现送达；3/10 有具体规则与读后实现相连的较强应用证据。**这些是不同维度，不能相加。

应用证据支持的三项是 Reviews、Referee、Sanctuary，其中 Referee 仍为 0/8。“用了部分规则”“整个 Skill 正确应用”“Skill 稳定提高成功率”必须分别评价。每条件一次历史执行不足以识别稳定因果增益。

**最需要补齐的是可执行的‘选择 → 完整读取 → 实际送达 → 后续实现’屏障。**历史提示已经要求 MUST 完整读取，但未阻止同响应读写，也未保证终端输出不截断。file ACCESS、cat 成功、任意后续请求出现正文，都不能直接代替“正文参与实现”的证明。

本轮 Monitoring 严格绑定 **b1m01g04 / b1m01e01**。csm01e04 的 M01-R21 和 csm01e06 的 M01-R03 干预不进入十任务统计；CorrectedSkill 包装只作为未来可复用机制参考。

### 1.1 核验方法

逐任务全量解析正式 analysis、profile、Trial config、SkillBank 绑定/快照、staged 与安装清单、实际请求/响应、terminal frames、tool actions、完整 trajectory JSON、候选代码与 JUnit。复核 registry→binding→snapshot→staged→installation 的一致性、成功 HTTP 与工具/请求时序、独立评分候选哈希。对关键规则做人工语义复核；不把程序字符串匹配当成自动因果判定。对应 NoSkill 的实际记录也纳入对照。

所有正文匹配限定在成功请求的 user/tool 观察消息，排除 assistant 自己生成的内容，且要求匹配到的工具观察早于请求。请求记录中的初始 `dispatched:false` 不代表未发送，实际发送由 dispatch 与 HTTP 日志交叉确认；预算拒绝的请求不计为送达。

历史终端存在折行/空白变化。本报告的 **FULL_READ_LAYOUT / FULL_DELIVERED_LAYOUT** 表示从 frontmatter 到文末，忽略 ANSI 与空白后整份匹配。它支持非空白正文的完整曝光判断，**不认证代码缩进、空格敏感值及原始字节完全一致**。十任务没有取得仅规范化 CRLF/CR 后整份完全一致的成功请求匹配；严格哈希式正文送达状态是 UNKNOWN/未认证，不能反推十任务都没有获得完整文本。

APPLIED 的人工判据：①规则在实现前真实可见；②该具体内容未在首次任务提示和整个索引中提供；③读后响应/代码有可定位实现；④代码绑定原始评分记录。满足时称“APPLIED（具体规则、轨迹支持）”，不声称已排除全部模型先验或识别因果增益。缺证据保留 UNKNOWN；不单独依据自述或高分判断。


### 1.2 正式 Run、Experiment 与冻结快照

| 任务 | Generator Run | Experiment | Snapshot ID | 清单 SHA256 |
|---|---|---|---|---|
| Scrapy024 | `b1s24g01` | `b1s24e01` | [snapshot-399f2010f63ac251e15c2151f602309b33e36ecde2526d2cc5f265d40e542b68](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case024_sgb/clean/_snapshots/b1s24g01/snapshot.json>) | `111b9734ec713869bdfa43b76eb2c732559343aa71e540ebb9c71c083e3c0036` |
| Scrapy050 | `b1s50g02` | `b1s50e01` | [snapshot-06ec553bec9b0fc891e2651e43ee8716dffac5b6b71fa457069391f8584b8e4e](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case050_scrapy/clean/_snapshots/b1s50g02/snapshot.json>) | `e52746c2eb83731ab1ebd6f4ab66dce76c67eddf01215330c051f6bf71123db0` |
| Pydantic001 | `b1p01g02` | `b1p01e01` | [snapshot-f67130620fa8f67238ffdc13c2b344c17ab1181fafbf77293ae382e306c3a18f](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case001_pyd/clean/_snapshots/b1p01g02/snapshot.json>) | `d69e77d7cba5bc62ddb05e6eba1bbd31c17f9ab590a65ff1500bb1757037d2ec` |
| Pydantic004 | `b1p04g02` | `b1p04e01` | [snapshot-4e78b9c5a583e31aa2211e5e04ad3b3ecfac72ad0d254986133b1d10de661181](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case004_pyd/clean/_snapshots/b1p04g02/snapshot.json>) | `603d7219fc90705d99d1734d1fc9c0bcffce7ef5bd6209148c75bb8c84b2a48f` |
| Reviews | `b1r07g02` | `b1r07e01` | [snapshot-dfd557b310fde2713aa8ddcc919f8e648764a3028a1cbb7ff07940992366a11b](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/_snapshots/b1r07g02/snapshot.json>) | `9fb2f31272c5e078b8737dc512f0a24d9d325ee8d529070b2ef07f7939e0c16a` |
| Referee | `b1r09g02` | `b1r09e01` | [snapshot-c5a1dd40153f249a30491877705b88bb1ec0934a28e37d6cdbe96eab04fc0206](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case104_referee/clean/_snapshots/b1r09g02/snapshot.json>) | `8fbfe35f6f67f4cd181fe4a613015162c01affcfd281b6521ae8ec342b592da3` |
| Monitoring | `b1m01g04` | `b1m01e01` | [snapshot-f4f8160f75b40bb5aabcd3bbe11d1013c1a911d281a2f12157372030db1f323e](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case101_monitor/clean/_snapshots/b1m01g04/snapshot.json>) | `0e0b5b160fd31310d23c18b65e8c90bfcb7387d56017bd709b5b0e48de9daa09` |
| Sanctuary | `b1s03g04` | `b1s03e02` | [snapshot-bb1d18c6aa21c1ce2cb28c6bb81f97de7367c9dc5ca1246e0be87c0fe57ffc3d](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case003_san/clean/_snapshots/b1s03g04/snapshot.json>) | `600dab0ddaad9c74193ddc1749ebc83b57e1e44267fbf8f54afcf601ace5b58b` |
| Scrapy041 | `b1s41g06` | `b1s41e01` | [snapshot-1782af9ddab4f50b7dcb03c0d52497f3b347445d9c209f934d19884fb539dadb](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/_snapshots/b1s41g06/snapshot.json>) | `a9f8d9cf0f0ccff5bcc949da7b88de9816cfdd42c56043a1d59dbe2758289adb` |
| Capacity | `b1c06g03` | `b1c06e02` | [snapshot-94a89d5ecaa32f6c854dde2335fdcdce9f82c59fdff2075ff2713c60bc3337fd](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/_snapshots/b1c06g03/snapshot.json>) | `fc124488905e6332861acc814ed48740c8e8a088151525fff0562fb62546ce57` |

各任务证据索引给出具体 Trial 路径、完整配置、原始请求/响应、工具观察、所选文件完整 SHA256、代码及 JUnit。未以工作 bank 替代冻结快照。

## 2. 十任务 Skill 使用证据总表

以下均为 CleanSkill。B=安装且索引送达数；S=明确选择正文读取的文件数；R=原始工具帧包含全文数；V=全文进入任意成功请求数；I=全文进入随后写实现代码的成功请求数。R/V/I 使用布局匹配口径。

| 任务 | B / S / R / V / I | 发现及读取 | 实现前送达 | 正文应用 | NoSkill → CleanSkill |
|---|---|---|---|---|---|
| [Scrapy024](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy024.md>) | 17 / 5 / 5 / 3 / 3 | 选 5；关键总览未选；有裁剪 | FULL_DELIVERED_LAYOUT，部分载体 | UNKNOWN；GCS 值已在索引 | 16/19 → 15/19 |
| [Scrapy050](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy050.md>) | 8 / 2 / 2 / 2 / 0 | 选 2；两份全文可见 | 无：读写同响应 | 初次代码 NOT_APPLIED；后续仅确认 | 8/8 → 8/8 |
| [Pydantic001](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Pydantic001.md>) | 21 / 2 / 2 / 2 / 0 | 选 2；两份全文可见 | 无：读写同响应 | 初次代码 NOT_APPLIED；后续仅确认 | 5/16 → 16/16 |
| [Pydantic004](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Pydantic004.md>) | 45 / 3 / 3 / 1 / 0 | 选 3；仅 1 份全文可见 | 无：读写同响应 | 初次代码 NOT_APPLIED；后续仅确认 | 20/20 → 20/20 |
| [Reviews](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Reviews.md>) | 50 / 4 / 4 / 2 / 2 | 选 4；仅 2 份全文可见 | FULL_DELIVERED_LAYOUT，部分载体 | APPLIED（字段/枚举等） | 0/7 → 1/7 |
| [Referee](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Referee.md>) | 15 / 4 / 4 / 1 / 1 | 选 4；仅 1 份全文可见 | FULL_DELIVERED_LAYOUT，部分载体 | APPLIED（部分判罚规则） | 0/8 → 0/8 |
| [Monitoring](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Monitoring.md>) | 7 / 3 / 3 / 2 / 2 | 选 3；仅 2 份全文可见 | FULL_DELIVERED_LAYOUT，部分载体 | UNKNOWN；映射集合为空 | 1/10 → 1/10 |
| [Sanctuary](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Sanctuary.md>) | 22 / 1 / 1 / 1 / 1 | 选 1；全文可见 | FULL_DELIVERED_LAYOUT，部分载体 | APPLIED（10/5 分等） | 0/8 → 8/8 |
| [Scrapy041](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy041.md>) | 53 / 0 / 0 / 0 / 0 | 53 项索引曝光；未选正文 | 无：未读正文 | 正文 NOT_APPLIED；索引作用 UNKNOWN | 10/10 → 10/10 |
| [Capacity](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Capacity.md>) | 92 / 4 / 4 / 2 / 0 | 选 4；仅 2 份全文可见；另 grep 全库 | 无：预算阻断，未实现 | 无最终实现，不能评应用效果 | 1/8 → UNSCORED |

### 2.1 数量口径

- **可用性 10/10，合计 330 个 Skill。**安装器的 `discovered_ids` 是索引建成，不是 Agent 对所有候选作过相关性判断。9 项有明确正文选择，Scrapy041 只有索引曝光；其内部选择判断 UNKNOWN。
- **未读任何正文 1/10：Scrapy041。**不是没有安装或没有看见索引。
- **模型可见正文不完整 6/10：**Scrapy024、Pydantic004、Reviews、Referee、Monitoring、Capacity。28 份明确选择的文件在原始工具帧均完整；成功请求只有 16 份整份匹配。其余 12 份是“未完整送达”，可能仅有片段，也可能整份正文被裁去，不能都叫“已经部分读到”。
- **读取命令只取半份且未补完：本次未确认。**命令是 cat 或 sed 1–220；选中的冻结文件都在该范围内。六任务的缺口主要在终端输出到模型上下文；模型没有补读恢复完整正文。9 个读过的任务各自至少见过一份布局完整文本，因此“六项没有收到任何完整正文”是错的。
- **同响应读写 3/10：**Scrapy050、Pydantic001、Pydantic004。shell 先读后写，不能让生成整批命令的同一个模型响应得到尚未返回的正文。
- **至少一份全文先于实现 5/10：**Scrapy024、Reviews、Referee、Monitoring、Sanctuary。不代表每项任务所需全部规则都已获取。
- **具体规则 APPLIED 3/10：**Reviews、Referee、Sanctuary。严格识别“正文导致成功率增益”的因果效应，当前没有任务可凭这组单次轨迹完成证明。

状态应按 Skill/规则记录；任务级表只是汇总。FULL_READ≠FULL_DELIVERED，FULL_DELIVERED≠APPLIED，APPLIED≠正确执行。

## 3. 每项任务的发现、读取、送达与应用

### 3.1 Scrapy024：关键载体没有选中，同时存在裁剪

响应 1 按后端选了本地、FTP、S3、GCS、stdout 共 5 份。原始工具输出均完整；请求 2 只有本地/GCS/stdout 三份全文，FTP/S3 未完整送达。响应 2 才写代码，读写时序本身成立。

完整默认表在未选中的 [Feed 导出配置解析与回退映射（640f78bd…）](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case024_sgb/clean/_snapshots/b1s24g01/skills/640f78bd-5c5c-5f29-87ca-72224b185e5f/SKILL.md>)：第 32 行给出本地 False、FTP True、S3 True、GCS True、stdout False。其“配置解析与回退映射”名称相对抽象，多个存储专项更贴近 URI 后端名，存在路由困难；不能断言这是模型内部选择的唯一原因。

公开任务列出 URI、函数和查询文档要求，没有给出具体布尔默认值。[Scrapy024 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/scrapy-task-024/b1s24e01/trials/audit-cleanskill1/submission-export/agent_output.py:25>) 将本地写成 True、S3 写成 False，对应 4 个断言失败。响应 2 说只从 Skill 确认 GCS=True，其余依靠 Scrapy 行为知识；然而 GCS=True 已在首次 description 中，不能单凭它证明正文应用。其他实现细节的正文作用 UNKNOWN。

**F：错误默认值是直接代码原因；B：正确载体未选是明确获取缺口；D：FTP/S3 裁剪为伴随因素。**不能说整个 bank 丢了默认规则；也不能保证把原来 5 份都读全即可补上未选总览。[Scrapy024 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy024.md>)；[p1-model-responses.jsonl](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/scrapy-task-024/b1s24e01/trials/audit-cleanskill1/p1-observer/p1-model-responses.jsonl:2>)。

### 3.2 Scrapy050：完整正文只在代码生成后送达

响应 1 在任何读取前就写出 DEPTH_LIMIT=0 表示不限深度的判断；同一响应安排读取两份技能、写 `DepthLimitZeroSpider`/custom_settings/递归链接/helper 和语法检查。工具确实执行，两份全文进入请求 2，但响应 2 没有修改代码。

确认 FULL_READ_LAYOUT 和后续复核机会；**读取的正文不可能影响响应 1 已生成的实现。**读后确认是否受正文影响 UNKNOWN。NoSkill 与 CleanSkill 都 8/8；元数据、任务提示和先验知识均是替代解释。属于执行协议/送达时序缺口，没有观察到任务正确性损失。[Scrapy050 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy050.md>)。

### 3.3 Pydantic001：5/16→16/16 不能解释为正文增益

响应 1 同时读取“验证器执行顺序控制”“字段验证器实现”，并写 MyModel、Annotated validators、wrap_start/before/wrap_end/after 日志与仿射变换。两份全文进请求 2，响应 2 仅确认，不改代码。公共任务已规定模型接口、日志目标和 `2*x+10`，不能把这些认定为正文独占贡献。

CleanSkill 的 16/16 是有效评分；但正文发生在代码生成后，故初次实现的正文作用 NOT_APPLIED（时序排除），元数据/执行随机性的作用 UNKNOWN。不能把 11 项差额归给阅读全文。[Pydantic001 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Pydantic001.md>)。

### 3.4 Pydantic004：同响应读写与裁剪并存

响应 1 读取三份 callable/nested discriminator 技能，同时 `Path(...agent_output.py).write_text(...)`。原始输出三份完整，请求 2 只有一份完整匹配。响应 2 说指导与现有实现一致，没有改代码。

NoSkill 与 CleanSkill 均 20/20。确认屏障缺失和部分正文未完整送达；不能证明正文影响初次实现，读后复核的内部作用 UNKNOWN。任务契约、索引和已知 Pydantic 模式仍是替代来源。[Pydantic004 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Pydantic004.md>)。

### 3.5 Reviews：实际应用了一部分规则，但仍受其他缺陷限制

响应 1 选四份校验 Skill，两份全文进入请求 2。核心 [评论分类输出校验规则（d8e1a2f1…）](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case103_reviews/clean/_snapshots/b1r07g02/skills/d8e1a2f1-96fe-58b6-8835-436bbfd6874e/SKILL.md>) 完整送达。初始任务和全部索引没有 `review_id`、`n/a`；请求 2 的工具观察包含它们，响应 2 复述六列、枚举和最低 20 行，最终 [Reviews 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/b1r07e01/trials/audit-b1-37e1c437cb83-cleanskill1/submission-export/agent_output.py:9>) 落地相同规则。由时间、正文特有内容和代码共同支持 APPLIED，而非只有自述。

原 JUnit 只有 1/7：部分失败是精确 ERROR 模板不符；第 3–5 个用例则 row_count=1 而非 20。代码第 74–75 行在第一条非法值后跳出行循环，再返回已读行数，是 **F：整表计数实现错误**。旧 R07-R07 和冻结 bank 表明精确英文模板在上游缺失，是 **A**；多文件裁剪是 **D** 伴随因素。不能把计数错误也归因于 Skill 没写事实，或把模板缺失全归给截断。[Reviews 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Reviews.md>)；[p1-model-responses.jsonl](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/reviews_csv_conformance_validator_007/b1r07e01/trials/audit-b1-37e1c437cb83-cleanskill1/p1-observer/p1-model-responses.jsonl:2>)。

### 3.6 Referee：片段应用证据成立，0/8 不能证明没用 Skill

响应 1 读四份，只有“裁判证据来源过滤”整份进请求 2。但 [卧推技术判罚决策流程（7a55cc0d…）](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case104_referee/clean/_snapshots/b1r09g02/skills/7a55cc0d-20be-59c9-8dff-805379de2627/SKILL.md>) 虽未完整送达，其中 `Downward bar movement during press` 已进入请求 2 的真实观察；首次任务/索引没有此具体字符串，随后 [Referee 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/referee_attempt_decision_router_009/b1r09e01/trials/audit-b1-3e0ca60150bd-cleanskill1/submission-export/agent_output.py:30>) 用它实现 `downward > 0` 的红灯分支。这是局部 APPLIED 的正证据。

已可见的 Rack 前“顶端静止”要求未完整落实，代码未使用 `top_motionless`，属于 E/F 的局部实现缺口；不能判断是否有意忽略。原 JUnit 的直接失败还包括 Recipient 中文化、原因类别不匹配、某用例 White/Red 错误。旧 R09-R11 表明精确路由卡字面值保留不全，R09-R12 保护员触杠例外规则在上游缺失。

因此 **A（字段/规则缺失）、E/F（已曝光规则的实现缺口）、D（裁剪）并存**，不能把 0/8 全归于不读取。“赛事主管”也在索引中，单独这个中文字段不计正文独占证据。[Referee 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Referee.md>)。

### 3.7 Monitoring：读取流程不等于获得具体映射

原始 b1m01e01 选中标准化协议、现状盘点、优先级伙伴协作。前后两份全文送达，盘点正文未完整送达。“监测现状分类盘点”名称与任务接近，但内容主要指导如何盘点，不能代替 Chapter 8 的对象—状态事实查表。

四类问题分开：

1. **Skill 缺规则：**冻结 bank 没有完整 M01-R03 淡水藻类无监测、M01-R21 河口无系统监测映射；旧规则账本和本次文件复核一致。不能要求 Agent 从不存在的事实中恢复映射。
2. **有规则而未获取：**另有“监测项目设计与优先级排序”等未选载体，含设计/资源规则；不能据此宣称那些载体藏有上述完整具名映射。
3. **读到是否应用：**动作标签、挑战列表和接口也在公开任务中，正文独占来源不足，记 UNKNOWN。
4. **实现结果：**[Monitoring 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/b1m01e01/trials/audit-b1-2ad43eb72310-cleanskill1/submission-export/agent_output.py:20>) 三个名字集合全为空，所有名称回落 NOT_SPECIFIED_IN_CH8；响应 3 明确承认。actions 顺序/长度断言错误可由错误分类分支产生，不能每项再独立归因于排序算法。

双方都是 1/10。对象映射失败的知识缺口主要是 A；D：盘点裁剪伴随存在；空映射是直接代码表现，但不证明在知识充分时 Agent 仍不会实现。[Monitoring 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Monitoring.md>)。

### 3.8 Sanctuary：完整的先读后写链与局部新增知识

响应 1 明确选择 [终局触发与额外回合结算（a5837b84…）](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case003_san/clean/_snapshots/b1s03g04/skills/a5837b84-554f-5715-b3fc-540b8b412d14/SKILL.md>) 并先读；请求 2 含完整正文，响应 2 才实现。请求 3–5 仍保留正文但没有再编辑。

任务已提供终局结构、顺时针、排除触发者、重洗等规则，其他索引也有“4 个目标”，不能全算正文新增。**10 分/5 分的标记值和适用关系在首次任务/索引中没有提供；完整正文给出，[Sanctuary 最终代码](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/sanctuary_endgame_scheduler_002/b1s03e02/trials/audit-b1-2251d31c856f-cleanskill1/submission-export/agent_output.py:54>) 及第 72 行实现。**据此记 APPLIED。原 JUnit 8/8，对照 0/8。

这是正向曝光/应用参考，不能把全部分差都归给 Skill：每组仅一次，NoSkill 还有无效 JSON 响应，执行路径不同。未来需要重复才能判断稳定收益。[Sanctuary 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Sanctuary.md>)。

### 3.9 Scrapy041：10/10 是校准结果，不是正文贡献证明

53 项索引真实进入请求 1；有“Offsite 请求域名过滤”等相关标题，但无明确选择记录。CleanSkill 首响应直接写代码，后续只读自身代码和语法检查；没有模型驱动的 Skill 读命令、ACCESS 或正文曝光。

准确分类：索引 INDEX_EXPOSED；内部是否识别具体相关候选 UNKNOWN；索引层 DISCOVERED_NOT_READ；正文 NOT_APPLIED。不能说“Skill 不存在”，也不能把索引生成当作 Agent 完成相关性判断。

任务自称 basic calibration，给出了 request metadata 方向、URL、allowed_domains 和禁止全局关闭过滤等限制，**没有直接给出 `allow_offsite` 键**。整个初始索引也无该键；53 份冻结正文检索无此键，旧 S41-R01 标为关键绕过规则 LOST。Agent 在任何读取前写出 `meta={"allow_offsite": True}`。NoSkill find 发现空 bank 后也写出同样的键，并同为 10/10。

这与先验 API 知识、清晰的任务约束和低难度相容；内部知识来源不可观测，索引启发也不能完全排除。可以排除的是这次实现对未发生的正文读取的依赖。**本结果没有正文增益证明力，可作为先验知识/天花板校准或负向对照；不能据此宣布该任务在任何模型下都无价值。**[Scrapy041 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Scrapy041.md>)。

### 3.10 Capacity：预算中断后无候选，保持 UNSCORED

92 项索引已送达；响应 1 选四份容量/封路/绿灯技能，工具全文齐全，但请求 2 只获两份完整正文。响应 2 为寻找 N3/N4、Morning Rush、E9、路线/相位而执行全 bank grep 加 head。监视器记录 92 个 ACCESS，**不等于读完 92 份正文**。

仅请求 1、2 成功，估计输入分别 15,106、19,313。后续第 3–5 条请求记录都是 24,327，超过冻结每请求 20,000 上限；没有 dispatch/成功 HTTP，预算日志是 exhausted_before_request。没有实现命令和最终候选。

trial.log 记录导出 agent_output.py 失败（文件不存在）；原 outcome 另记 independent_oracle 的 AttributeError。应保留前序预算中断和后序导出/评分异常，不能只保留最终基础设施标签，更不能写成 Oracle 评了 0/8。禁用摘要并不防止终端裁剪或累积上下文超额。

A：精确配置不足是伴随因素；C/D：检索输出规划和裁剪；G：未完成后导出/评分异常。预算拒绝本身是保护机制正确执行，不允许提高限制或清空账本修复这次历史 Trial。[Capacity 原始证据索引](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/evidence/Capacity.md>)；[p1-budget.jsonl](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/capacity_aware_edge_admission_controller_006/b1c06e02/trials/audit-b1-359969cc3045-cleanskill1/p1-observer/p1-budget.jsonl>)。


## 4. 不读取、读取不全与不正确应用的原因

| 类别 | 确认的观察 | 可支持的解释 | 不支持的推断 |
|---|---|---|---|
| A 生成 | Monitoring 映射、Reviews 模板、Referee 卡片字面值、Scrapy041 绕过键缺失 | 全文曝光仍可能知识不足 | 所有低分都是生成器问题 |
| B 发现 | Scrapy024 正确总览未选；多个相似输入校验标题 | 候选路由与元数据需独立测量 | 安装器 discovered=Agent 找到所有关键规则 |
| C 读取 | 未补读裁剪处；Capacity 全库检索；三任务批量读写 | 读取粒度与阶段控制不足 | cat 成功=模型读过全文 |
| D 送达 | 六任务裁剪；三任务正文写后到达 | 缺少可执行的时序/内容屏障 | 任意后续正文能解释此前代码 |
| E 应用 | Referee 可见的顶端静止要求未落实 | 已曝光规则仍可能漏用/误用 | 自述已使用=实际应用 |
| F 实现 | Reviews 行循环提前停止；Scrapy024 默认值错误 | 代码问题需独立定位 | 多补事实能修复全部实现错误 |
| G 环境/评分 | Capacity 无候选后导出/评分异常 | UNSCORED 与语义低分分列 | 无评分算 0 分、重跑覆盖 |

同一 Trial 可以多类归因，但须列“直接原因、伴随因素、替代解释、置信等级”。例如错误默认值是直接代码问题，未选正确总览是知识获取缺口；尚无反事实执行，不能精确量化截断造成几分损失。

不读也未必都是 Agent 设计缺陷。Scrapy050 在读前就有深度零值知识，Pydantic004 和 Scrapy041 的 NoSkill 满分；任务是否需额外知识必须先判断。相反，Reviews 的具体字段、Sanctuary 的标记值、Scrapy024 的默认表确实没有被公共任务完整提供。

标题竞争的可见例子包括 Reviews 同时挑多种校验技能、Scrapy024 选后端专项未选总览；Capacity 的大索引带来真实预算成本。以上是可验证的观察，而非对模型内部动机的唯一解释。不能用隐藏 Oracle 答案给 Improved 手工挑选更有利的候选。

## 5. 统一 Agent Skill 使用协议设计

建议命名 **skill-use-v1（提案，未实施/未授权）**。在现有适配、观察器、metered transport 上增加受控边界，不重构 Terminus-2 通用规划循环。

### 5.1 六阶段与事件记录

| 阶段 | 规则 | 最小证据 |
|---|---|---|
| AVAILABLE | 冻结快照按 Harbor 生命周期只读安装；保留挂载、EROFS、网络和答案隔离检查 | experiment/trial/protocol、快照/文件 SHA256、安装结果 |
| DISCOVERY | 相同格式索引；模型记录候选 ID、公开任务相关性依据及选/跳过理由 | 实际索引请求及哈希、选择响应；索引曝光与语义选择分列 |
| READING | 选中相关技能后独立受控读取；同响应不得写实现或有其他副作用 | 读命令、stdout/exit、文件前后哈希、完整性状态 |
| DELIVERED | 真实 HTTP payload 包含已验证完整正文；响应成功才能放行实现 | payload hash、正文位置/来源、byte/body hash、请求与响应编号 |
| APPLIED | 人工规则→真实曝光→代码/决策链审阅 | 源 span、规则 ID、代码行与哈希、任务/索引重叠、应用结论 |
| EFFECTIVE | 原 Oracle 评分并绑定同一候选 | JUnit、候选/Oracle hash、环境状态与失败分类 |

文件/规则级保留用户提出的 NOT_AVAILABLE、NOT_DISCOVERED、DISCOVERED_NOT_READ、PARTIAL_READ、FULL_READ、FULL_DELIVERED、APPLIED、NOT_APPLIED、UNKNOWN。另明确 INDEX_EXPOSED、SKIPPED_IRRELEVANT、BLOCKED_CONTEXT_BUDGET、UNSCORED，防止将曝光、跳过、资源失败混为一谈；无需为每种状态新增模块。

```mermaid
flowchart LR
  A[冻结安装与索引] --> B[相关性选择或明确跳过]
  B --> C[独立读取响应]
  C --> D[实际 stdout 全文哈希验证]
  D --> E[实现请求 payload 正文核验]
  E --> F[成功响应后执行实现]
  F --> G[应用审阅与原 Oracle]
```

NoSkill 空 bank 不进入读取门槛；没有相关技能可明确跳过并按公开任务求解，不能标为全文送达。模型内部相关性判断的正确性仍需评估，不由系统虚构。

### 5.2 严格读取与送达

1. 读取容器里的真实文件，通过不带 tmux 折行的 stdout 返回；不能从宿主机冻结文件拼造工具结果。核对安装文件读取前后 SHA256、退出码、UTF-8、frontmatter 至文末。
2. 文件 byte SHA 与规范化正文 hash 分开；规范化只统一 CRLF/CR→LF，保留缩进、空白和值。历史删除所有空白的比较只能辅助审计，不能作为未来放行标准。
3. 读取阶段用专用 read 动作或严格白名单；不能靠搜索任意 shell 字符串的启发式判断安全。同一响应混排读写时，在执行任何实现副作用前阻断整批，不自动执行该响应中已经生成的代码。
4. 等实际读取成功后，发下一次模型请求。绑定 observation ID、文件内容 hash、消息来源、时间、请求号；工具返回成功只代表观察可用，仍未证明模型请求已接收。
5. 在 SDK/transport 最后发送边界核对实际 payload 的受保护正文，排除 assistant 回显伪证据；请求成功、响应绑定通过后，才准许其实现命令。每个后续实现请求都保持所选正文及所需引用依赖，禁止摘要替代正文或只验第一次。
6. 如果消息被裁剪、缺一份文件、来源不明、哈希变化、HTTP/预算/Gate 失败，fail closed。记录原因，保持现场，不放宽协议。完整曝光只是必要证据，不保证模型理解或采用。

### 5.3 长文件、多技能与预算

先估计索引、候选全文、任务、历史与 completion 预留能否进入同一冻结预算；O/I 使用相同计算和上限。按文件读取，必要时用有序 byte offset 分块，记录总长度、每块 hash、缺口/重复检查，合并后再校验。

**分块能解决工具限长，不能减少下一次实现请求必须携带的完整正文 token。**装不下时阻断依赖该知识集的实现，记录 BLOCKED_CONTEXT_BUDGET；不摘要、不默默舍弃条件、不只提高 Improved 上限。

允许的重新选择/取消无关候选次数需预注册，相关模型请求仍记账。最小首版不支持任意动态移除已选知识。若以后做阶段化知识包，须另立协议，不能冒称整段实现始终可见全部规则。超预算不能改标“无关”后继续绕过屏障。

### 5.4 应用审阅与归因

关键规则集由源文与公开任务人工预定义；源文对象名称、任务规范名称、代码键分列，有证据才设别名。禁止用隐藏测试答案生成 Skill 或候选索引。

最小追踪关系为：

`trial_id → rule_id/source_span → skill_sha → observation_id → implementation_request_sha → response_id → code_sha:line → observed_behavior/JUnit`

注明任务提示、整个索引或此前可见资料是否已提供相同内容。模型声明/引用只辅助定位，代码与行为才支持应用；哈希只证明内容与绑定。部分实现或条件写错记 APPLIED_PARTIAL/INCORRECT；存在反证记 NOT_APPLIED，缺证据记 UNKNOWN。应用不等于因果增益。

A–G 允许共存；直接原因落到观察点，例如 row_count 循环提前停止。知识缺失、选择不足、裁剪若未证明因果中介，列伴随因素。Oracle 第一个失败可能遮蔽后续错误，不能把没报出的分支都当作正确。

## 6. NoSkill / OriginalSkill / ImprovedSkill 的统一对照

先冻结估计目标，避免混合两类实验：

- **主实验：统一发现机制下的实际收益。**三组使用相同 Agent、模型版本/参数、任务、Oracle、镜像依赖、网络权限、超时/重试、每 Trial 与全局预算、包装版本。NoSkill 空 bank；O/I 相同相关性选择、读取和送达机制，允许无关跳过。分别报告发现、曝光、应用和任务成功。
- **可选机制实验：相同指定相关载体的内容作用。**只凭源文/公开任务预先确定相关载体，对 O/I 对称强制读取同一载体；其结果不能与自由选择混合。这不是本轮要自动启动的实验。

若只测正文质量，应固定 O/I 的名称、description、索引顺序、运行 ID/路径和技能边界，仅改变预注册正文，以各自内容哈希绑定。若生成器会改变拆分、数量或标题，就应预注册为端到端生成器比较，元数据也是处理的一部分；不能宣称只有正文变化，也不能事后只优化 Improved 的发现提示。

三组相同预算上限，不必相同实际消耗。读文件成本属于 Skill 使用成本；报告 token、请求数、超限率和完成率。NoSkill 不需虚耗读文件轮数，也不强制其使用 Skill。若要控制相同“可实现轮数”，须另行预注册对称资源制度，不能事后补给某组。

启动前固定输入、公共提示、规则重叠清单、重复次数、平衡/随机顺序、停止条件和成功判据。保留所有跳过、拒绝与未评分 Trial；仅比较成功曝光子集会有选择偏差，最多作描述性补充。历史每条件单次、跨任务分数不能当作稳定效应估计。

| 评价维度 | 主要指标 | 必需证据 |
|---|---|---|
| Skill 质量 | 完整规则、对象/关系、否定、条件/例外、数值、互补覆盖、错误引入、追溯 | 源文、规则账本、冻结生成产物 |
| Agent 使用能力 | 相关选择覆盖、读全率、实现前送达率、应用/误用率、预算可行性 | 请求/工具/代码证据链 |
| Skill 实际贡献 | 相对 NoSkill 的目标/非目标变化、整体任务效果、重复间不确定性、成本 | 受控重复 Agent 执行与原 Oracle |

保存所有请求/响应、实际 payload hash、工具轨迹、原始 stdout、全文认证、代码、配置、预算账本、环境与评分。新实验必须用新 Trial/授权身份，不复用历史授权、不清账本、不覆盖旧结果。继续真实 Gate、metered transport、网络、只读挂载与 Harbor 生命周期。

## 7. 与上游 A/B/C 生成研究的衔接

**上游 A/B/C 可以独立继续，不需要等待下游协议落地。**A=原 Anything2Skill；B=忠实自然语言约束；C=结构化规则中间表示。先冻结相同文档、退化条件、窗口输入、生成预算、规则样本，比较语义保真。新的模型生成仍受对应独立授权约束，本轮不会启动。

完整保留率、对象识别、属性/状态关系、否定、条件/例外、关键参数、证据追溯、互补覆盖、错误引入，仅凭源文与产物就能审计。不是 Skill 越长越好。发现、全文送达、实际应用、程序正确性和成功率则必须经过 Agent 执行；当前历史轨迹不能证明新 B/C 下游有效。

接入时先锁定同一 `skill-use-v1` 实现/配置哈希，再为 A/B/C 独立冻结生成物，使用同一下游包装，加共同 NoSkill 对照。不得一边把 A 换成 C，一边只给 C 更好的读法、提示或上下文。

若还要比较下游旧/新协议，应先固定同一 bank 单独测，或明确做生成器×协议因子实验。最低成本下一步宜先固定下游，不立即扩大矩阵。过去 CorrectedSkill 指定单文件强制曝光与原 B1 自由选择回答不同问题，不能把分数串成只改变生成器的趋势。

## 8. 最小实施计划及暂不需要改动的模块

### 8.1 下一步优先实施一项工作

**将已有 CorrectedSkill 的严格完整读取/送达机制最小泛化为支持候选选择与无关跳过的独立包装。**首版支持空 bank、固定候选集合、独立读取响应、真实 stdout 校验、每次实现请求的 transport 正文检查和结构化日志；先不新增检索模型、学习路由器或自动应用评分器。

1. 冻结上述协议字段，将三项同响应读写、六项正文裁剪、Capacity 预算中断作为离线失效样例，明确预期阻断位置。
2. Mock/Fake transport 验收：空 bank、无关跳过、正常全文、中段缺失、仅路径、读写混排、后续截断、assistant 伪回显、HTTP/预算拒绝、哈希变化、错误身份、分块缺口、多文件缺一。无效情况不得执行实现。这些是**下一阶段要求**，不是本轮已实现的运行包装测试。
3. 零模型通过后，冻结包装、共同配置和新身份，再按新授权做最小重复实验；不直接重跑十任务、不改旧账本。

人工规则→代码复核足以支撑首版应用审计，无需为此再加一个付费判断模型。

### 8.2 可复用代码与需要局部扩展的位置

- [安装索引与观察器](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/p1_observer.py:216>)：已核对安装清单，记录全文/可见输出；当前 `_limit_output_length` 默认 10,000 字节。历史日志直接确认裁剪；当前代码用于定位改造边界，不能冒称所有当前改动在历史运行时已存在。
- [保守使用审计](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_usage.py:20>)：保留 behavioral_use=UNKNOWN；增加实现请求、来源角色与规则链字段，不能直接把任意成功请求的正文匹配改名为 APPLIED。
- [CorrectedSkill guard](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/guard.py:25>)：已有 byte/body hash、独立只读首响应、wire 检查和执行绑定；目前固定 Monitoring 的一个 Skill ID 与精确首响应，不能原样用作十任务通用发现协议。未来独立版本最小泛化，保留旧冻结版本。
- [真实容器 stdout 读取](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/hooks.py:15>)：绕开 tmux 折行并验读前后哈希，可复用方式；多文件与 skip 分支仍须验收。
- [持久预算与 Trial 门禁](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/request_budget.py:141>)：继续计量真实传输与持久预留，不放宽限制、不重新初始化历史 ledger。

### 8.3 暂不需要修改的模块

- **Terminus-2 通用规划与循环：**现有适配钩子/transport 边界足够表达屏障。仅补提示不够，但暂不需要 fork 核心。
- **Anything2Skill 正式生成算法：**本轮是下游审计；上游 A/B/C 改动作为独立变量研究。
- **正式 SkillBank、快照、历史 Trial/结果：**保持不可变，新数据用新快照与身份。
- **任务、Oracle、测试与评分规则：**不为提高分数放宽输出要求，任务知识重叠作为变量记录。
- **Harbor 生命周期、网络、真实 Gate、metered transport 和预算持久化：**继续保留；新屏障插入既有边界，不替换安全机制。

## 9. 离线验收、局限与交付

本轮解析 10 个 CleanSkill 及其 10 个 NoSkill 的正式记录。19 份有效评分均与候选 SHA256 一致，JUnit 数量与 PASS 数一致；Capacity CleanSkill 没有有效候选/JUnit，保持 UNSCORED。16 项审计脚本检查全部通过，覆盖角色隔离、路径/中段截断/极性误匹配、布局与严格比较差别、读写时序、预算拒绝、安装/快照一致性、应用指纹及历史保护。

**0 次模型调用、0 次 Agent 执行、0 次 Oracle 重跑。**只新增分析脚本、派生数据/证据和报告；不修改生产代码、SkillBank、任务或历史结果。保护清单覆盖这十次实验及快照、相关代码和注册清单的 **2,746 个既有文件**，结束核验无变化；不是宣称检查了全磁盘所有历史文件。

局限：历史完整性为布局证据，不具备严格 byte hash 认证；应用判定是人工证据分级，不是因果识别；每组单次、先验知识和执行路径差异无法完全排除；首个 Oracle 失败可能遮蔽后续问题；日志证明请求里的文本存在，不证明模型注意/理解。APPLIED 只针对所列具体规则，不是技能全体规则通过。

### 9.1 复核材料

- [全量审计与配置](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/audit.json>)
- [状态及片段证据](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/classification.json>)
- [三项正文应用证据](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/application_evidence.json>)
- [原始输入哈希](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/read_hashes.json>)
- [开始保护清单](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/protection_before.json>)
- [保护结果](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/data/protection_after.json>)
- [16 项离线检查](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/logs/offline_checks.txt>)
- [全量离线脚本](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/scripts/audit.py>)
- [证据索引与检查脚本](<D:/ASdoc/2026-11-06_B1Clean十任务Skill使用专项审计/scripts/check_and_index.py>)

## 10. 九个问题的明确回答

**Q1：有多少任务没读 Skill 正文？** 1/10，Scrapy041。索引曝光存在，正文读取不存在。

**Q2：多少任务读取不完整？** 以模型实际获得的文本看为 6/10：Scrapy024、Pydantic004、Reviews、Referee、Monitoring、Capacity。以原始工具输出看，28 份明确选择文件均完整读出；缺口主要是输出/送达。9 个读过的任务都至少获得一份布局完整正文，不是六项完全没有全文。

**Q3：多少任务能证明正文影响实现？** 以“实现前具体规则曝光、首次提示/索引无该内容、读后代码落地”的可审计口径为 3/10：Reviews、Referee、Sanctuary。若要求识别正文导致任务成功率增益的严格因果效应，当前没有任务足以证明。

**Q4：Scrapy041 的 10/10 有贡献证明力吗？** 没有正文贡献证明力；NoSkill 也满分，关键 API 键在读取前给出。可作先验/天花板校准，不能单独证明生成改进。

**Q5：最严重的问题？** 没有可执行的完整送达和读后实现屏障，使安装、访问、事后曝光被误当成实现利用；发现缺口与生成缺失仍须独立归因。

**Q6：修改 Terminus-2 还是规范协议？** 先冻结协议，在适配与 transport 层强制校验；暂不修改 Terminus-2 核心。仅改提示词不足。

**Q7：O/I 如何公平？** 同一发现、读取、送达包装及预算/环境/模型/任务/Oracle。正文实验固定元数据；端到端实验明确索引也是变量。记录跳过、未评分、成本和提示重叠，不给 Improved 额外优势。

**Q8：能继续上游 A/B/C 吗？** 可以，源规则质量审计独立进行；后续接入同一冻结包装。本轮不发起新生成或预算。

**Q9：下一步最值得实施什么？** 把 CorrectedSkill 的完整读取/送达校验最小泛化为支持相关候选和无关跳过的独立包装，用本次历史样例做零模型验收。

本轮止于离线审计、协议与实施建议，等待人工审核，没有启动后续实现或付费实验。

