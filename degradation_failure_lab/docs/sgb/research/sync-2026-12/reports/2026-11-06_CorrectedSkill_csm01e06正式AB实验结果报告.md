# CorrectedSkill csm01e06 正式 A/B 实验结果报告

2026-11-06 17:37:26（北京时间）结束。六次 Trial 全部完成并获得有效评分。A 组 case5 通过 0/3，B 组通过 1/3。两组总成绩均为 4/30。B 组在目标用例增加 1 次通过，在非目标 case6 减少 1 次通过。原预注册判据未达到。

## 1. 研究目标与实验条件

本次检验恢复 M01-R03 后，Agent 能否在 case5 把淡水藻类归为无系统监测，同时保持预测护栏、短版建议和其余用例的表现。A 组使用原始冻结 Skill，B 组仅在同一个 SKILL.md 的 Prompt 后插入一条来自 Chapter 8 的事实「There is no monitoring for freshwater algae.」，含空行共 75 字节。两组各有 7 个 Skill。目标文件的原始 SHA256 分别为 `3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32` 和 `d3ed0a216f0c0225e7302dd31f4ddb7ba4781d7c04de48138e1613d8f652a8c4`。冻结身份 `csm01e06` 采用 `corrected-skill-m01-r03-v3`，在 A1、B1、B2、A2、A3、B3 的顺序上执行。 [冻结计划](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/plan.json>) · [修复差异](<D:/ASdoc/2026-11-05_CorrectedSkill前三类问题逐案修复分析/drafts/M01-R03/change.patch>) · [源文](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/afa2a07eb645af22/context.md:97>)

真实 Gate 验证了本次人工批准，并创建独立账本。运行前 104 项零模型测试及两组真实挂载、EROFS、网络隔离检查通过。各次使用同一模型、预算、容器环境和原 Oracle，安装副本、Trial 和清单路径按组绑定。正式启动器运行约 43 分 8 秒，退出码为 0。 [批准与计划绑定](<D:/ASdoc/2026-11-06_CorrectedSkill正式AB实验_csm01e06/evidence/authorization_provenance.json>) · [共同配置核对](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/fairness.json>) · [运行退出记录](<D:/ASdoc/2026-11-06_CorrectedSkill正式AB实验_csm01e06/data/production_run_exit.json>)

## 2. 六次执行与逐用例成绩

| 顺序 | Trial | 组别 | 执行及评分 | 模型请求 | case5 | 10 例得分 | 通过用例 |
| ---: | --- | --- | --- | ---: | --- | ---: | --- |
| 1 | [A1](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/A1/oracle/score/verdict/junit.xml>) | A | 完成并评分 | 6 | 失败 | 1/10 | 10 |
| 2 | [B1](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B1/oracle/score/verdict/junit.xml>) | B | 完成并评分 | 3 | 通过 | 2/10 | 5、10 |
| 3 | [B2](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B2/oracle/score/verdict/junit.xml>) | B | 完成并评分 | 5 | 失败 | 1/10 | 10 |
| 4 | [A2](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/A2/oracle/score/verdict/junit.xml>) | A | 完成并评分 | 6 | 失败 | 1/10 | 10 |
| 5 | [A3](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/A3/oracle/score/verdict/junit.xml>) | A | 完成并评分 | 5 | 失败 | 2/10 | 6、10 |
| 6 | [B3](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B3/oracle/score/verdict/junit.xml>) | B | 完成并评分 | 4 | 失败 | 1/10 | 10 |

| 指标 | A 原 Skill | B 修复 Skill | B 相对 A |
| --- | ---: | ---: | ---: |
| case5 淡水藻类 | 0/3 | 1/3 | +1 次 |
| case6 珊瑚礁 | 1/3 | 0/3 | −1 次 |
| case10 | 3/3 | 3/3 | 0 |
| case1–4、case7–9（每例） | 0/3 | 0/3 | 0 |
| 其余 9 例合计 | 4/27 | 3/27 | −1 次 |
| 10 例合计 | 4/30 | 4/30 | 0 |

三对 case5 结果依次为失败→通过、失败→失败、失败→失败。预注册要求 B 的 case5 为 3/3、A 不超过 1/3、至少两对失败转通过、每个非目标用例的通过次数不下降。实际 B 为 1/3，仅一对改善，case6 下降一次。 [预注册配置](<D:/AS/AutoSkill-main/degradation_failure_lab/configs/sgb/corrected_skill_m01_r03_v3.json>) · [逐例结果与配对统计](<D:/ASdoc/2026-11-06_CorrectedSkill正式AB实验_csm01e06/data/production_analysis.json>)

## 3. case5 的失败链和 case6 的回归

case5 要求 `NO_SYSTEMATIC_MONITORING`、`BLOCK` 及按顺序输出 `WORKGROUP`、`STD_PROTOCOLS`。六份候选的 `BLOCK` 和两项 actions 均通过断言。Oracle 按字典键的排序顺序检查字段，五个失败的 case5 首错均在 `monitoring_class`，其实际值均为 `NOT_SPECIFIED_IN_CH8`。 [case5 输入及期望](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/monitoring_gap_brief_classifier_001/oracle/testcases.json:153>) · [断言字段顺序](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/monitoring_gap_brief_classifier_001/oracle/eval.py:95>)

| Trial | 代码中的事实与查表方式 | case5 分类 |
| --- | --- | --- |
| A1、A2、A3 | 三份都没有淡水藻类的对应键。A3 有较宽的 algae 项，仍无法命中该对象。 | NOT_SPECIFIED_IN_CH8 |
| B1 | 将 freshwater algae 写入映射，并对输入名调用 lower() 后查表。 | NO_SYSTEMATIC_MONITORING |
| B2、B3 | 都写入小写键 freshwater algae，直接用原始输入 Freshwater algae 查表，命中失败后返回默认类。 | NOT_SPECIFIED_IN_CH8 |

三份 B 候选都把恢复的事实写进了代码，只有 B1 的查表命中。任务文本要求精确匹配规范名称，参考实现采用首字母大写的 `Freshwater algae`。源文的小写写法与规范键之间需要明确绑定。B1 的小写转换通过了本批用例，对其他大小写写法的接受范围比精确匹配更宽。 [B1 名称查表](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B1/oracle/score/agent_output.py:42>) · [B2 名称查表](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B2/oracle/score/agent_output.py:54>) · [B3 名称查表](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B3/oracle/score/agent_output.py:61>) · [任务名称合同](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/monitoring_gap_brief_classifier_001/instruction.md:46>) · [参考实现](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/tasks/sgb/audited/monitoring_gap_brief_classifier_001/oracle/testcases.json:6>)

case6 在第三对中从通过变为失败。A3 将 `coral reefs` 映射为 `SYSTEMATIC_MONITORING_PRESENT`，从而输出 `STD_PROTOCOLS`、`ECOSYS_MON`。B3 的映射没有该对象，走默认分类，首项动作变成 `WORKGROUP`，与期望 `STD_PROTOCOLS` 不符。B1 和 B2 在 case6 同一断言处失败。这一配对显示非目标表现下降，证据指向两份提交在珊瑚礁映射上的差异。其余 8 个非目标用例的两组通过次数一致。 [A3 珊瑚礁映射](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/A3/oracle/score/agent_output.py:25>) · [B3 原始断言](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/outcomes/B3/oracle/score/verdict/junit.xml>)

其余非目标失分的首错都出现在 actions 或 monitoring_class。A 组两类各为 17、6 次，B 组各为 18、6 次。这里按首错计数，后续字段以各 Trial 的原始 JUnit 为准。

## 4. 完整送达、预算和证据核对

六次都先执行指定的只读操作。每次实际工具输出通过目标文件原始 Hash 和规范化完整正文核对，随后的 23 个实现阶段 HTTP 请求都携带了这一完整正文并返回成功。真实运行中每次的只读与网络隔离记录均通过，六份实际评分候选的 SHA256 与对应评分回执一致。Oracle 从 worker 启动到回执及清理的总用时为 6.182–6.609 秒，均在 60 秒内。 [完整正文、隔离与评分对账](<D:/ASdoc/2026-11-06_CorrectedSkill正式AB实验_csm01e06/evidence/final_reconciliation.json>)

全局账本占用 29/36 次。29 次均为 HTTP 200，均有返回用量，合计输入 149,178 tokens、输出 10,382 tokens。单次请求最大计量输入预留为 8,847 tokens，实际最大输入和输出分别为 7,921 和 1,438 tokens。单个 Trial 最大输入预留总计 42,474 tokens，最大实际总输入为 37,284 tokens。账本 `halt` 为空，全部请求和 Trial 均在冻结限额内。180 项冻结执行文件和 365 项受保护的既有文件通过 Hash 复核，原生成源码也通过完整性核对。 [独立账本](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e06/budget.sqlite3>) · [正式运行日志](<D:/ASdoc/2026-11-06_CorrectedSkill正式AB实验_csm01e06/logs/production_run.txt>)

## 5. 结论与下一步

恢复 M01-R03 后，淡水藻类事实在 3/3 份 B 组代码中出现，目标用例实际只增加一次通过。B2 和 B3 重复出现规范名查表失败，case6 的下降抵消了 case5 的收益。每组仅三次执行，且 M01-R03 与已做的 M01-R21 都属于 Monitoring，同类问题在其他任务上的收益仍待验证。

建议先做关键事实保留的最小离线原型，再决定是否改正式生成算法。优先检查文档提取的规划展开与 Draft 构造，在源文有明确依据时保留对象、状态及来源位置，验证这些信息能进入可执行 Skill。既有审计显示 M01-R03 在 Window 和 Support 中仍完整，在 Draft 起丢失，改动应从这个边界着手。规范键绑定单独按任务的输入约定验证，区分源文显示名、权威规范名称和允许的匹配方式。对大小写差异先做离线回归，避免把一份候选的 lower() 直接写成所有任务的通用策略。 [M01-R03 阶段审计](<D:/AS/analyize/2026-11-05_CorrectedSkill前三类问题逐案分析与最小修复.md:27>) · [规划展开](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:896>) · [Draft 构造](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:996>)
