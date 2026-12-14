# CorrectedSkill csm01e05正式A/B实验最终报告

完成时间：2026-11-05T21:42:48+08:00（北京时间）。状态：**正式执行后因传输异常提前停止，未完成3+3；没有补跑或扩大预算。**

## 1. 六次计划执行的实际结果

本轮依据用户对csm01e05精确授权请求的“是”，使用已冻结的v3包装执行真实authorize、init-ledger和run。固定顺序为A1、B1、B2、A2、A3、B3。A1、B1成功完成Agent及独立Oracle评分；B2第二次模型请求异常后触发全局停止，后续三次未启动。

| 顺序 | Trial | Skill | 执行状态 | HTTP计数 | Oracle成绩 | case3 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | A1 | OriginalSkill | DONE，成功执行并有效评分 | 6 | 1/10 | 失败 |
| 2 | B1 | CorrectedSkill | DONE，成功执行并有效评分 | 5 | 2/10 | 成功 |
| 3 | B2 | CorrectedSkill | STOPPED，传输异常，运行未完成 | 2，其中1次UNKNOWN | 未评分；原记录NOT_RUN | 不可判定 |
| 4 | A2 | OriginalSkill | NEW，未启动 | 0 | 未评分 | 不可判定 |
| 5 | A3 | OriginalSkill | NEW，未启动 | 0 | 未评分 | 不可判定 |
| 6 | B3 | CorrectedSkill | NEW，未启动 | 0 | 未评分 | 不可判定 |

“成功执行”表示运行和评分有效，不等于10例全部通过。B2及未启动Trial不按任务失败或0分填充，也没有使用历史实验代替本轮A组。

原始证据：[A1结束记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/A1/admission_end.json)、[B1结束记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/B1/admission_end.json)、[B2停止记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/B2/admission_end.json)、[正式入口退出记录](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/data/production_run_exit.json)、[完整结果汇总](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/data/production_analysis.json)。

## 2. case3及10例整体成绩

**仅在有效样本中统计：A组case3为0/1，B组为1/1；整体成绩A为1/10，B为2/10。**每组计划3次，但各仅1次有效评分，不能写成A=0/3、B=1/3，或把未评分样本并入30例总分。

| 用例 | A1 | B1 | 有效配对变化 |
| --- | --- | --- | --- |
| case1 | 失败 | 失败 | 通过状态相同 |
| case2 | 失败 | 失败 | 通过状态相同 |
| case3：M01-R21 | 失败 | 成功 | 失败→成功 |
| case4 | 失败 | 失败 | 通过状态相同 |
| case5 | 失败 | 失败 | 通过状态相同 |
| case6 | 失败 | 失败 | 通过状态相同 |
| case7 | 失败 | 失败 | 通过状态相同 |
| case8 | 失败 | 失败 | 通过状态相同 |
| case9 | 失败 | 失败 | 通过状态相同 |
| case10 | 成功 | 成功 | 通过状态相同 |
| 合计 | 1/10 | 2/10 | 增加1例，10个百分点 |

case3对应原Oracle的`test_cl_case[3-case2]`，不是列表下标误读。其他9例的通过/失败状态完全一致：case10均通过，其余8例均失败。这只支持**当前这一对中未观察到测试通过率退化**，不能证明未完成重复或其他任务没有退化。

证据：[A1原始JUnit](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/A1/oracle/score/verdict/junit.xml)、[B1原始JUnit](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/B1/oracle/score/verdict/junit.xml)。

## 3. Skill是否确实改善了表现

**在已完成的这一对中，修复后的Skill确实改善了目标case3和总分，且有实际代码与完整送达证据支持；尚不能确认3+3意义上的稳定改善。**

A1的三个分类集合均为空，未命中的对象回退为`NOT_SPECIFIED_IN_CH8`。原Oracle对case3给出的实际错误是：

```text
case_3.briefs[0].monitoring_class:
'NOT_SPECIFIED_IN_CH8' != 'NO_SYSTEMATIC_MONITORING'
```

B1则明确将新增事实转化为对象映射：

```python
MONITORING_MAP = {
    "estuaries": NO_SYSTEMATIC,
}
```

B1通过名称规范化后查找该映射；其他未列出的对象仍回退到NOT_SPECIFIED。代码没有把所有栖息地都一律归为无系统监测。case3通过的是原Oracle完整断言，不仅是模型自称理解规则或某个字符串出现。

- [A1候选代码](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/A1/oracle/score/agent_output.py:13)，SHA256：`046992fec0961b85e6fc0fd6fe38ed89e880614774c18e9b70a0a01da79649dd`。
- [B1候选代码](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/outcomes/B1/oracle/score/agent_output.py:25)，SHA256：`ff1b2761c7fcef82e708b4dcc56eb17fa53472bea02887a62257d9e742d18a66`。
- 候选导出Hash与实际评分Hash一致；没有手工替换候选或再次调用Oracle补分。

两组失败的其他用例主要涉及未恢复的文档对象分类及其派生actions。原始失败信息保留在JUnit及[逐例汇总](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/data/production_analysis.json)。本轮只恢复M01-R21，不能把B1仍失败的8例解释成这一条修复无效。

预注册要求包括六次均有效、B的case3为3/3且A≤1/3、至少两对失败→成功、无反向配对和其他9例不退化。本轮仅有一个有效配对，**完整预注册判据无法评估**，不是达标，也不是对内容修复假设的证伪。不作统计显著性、自然检索收益或Anything2Skill自动修复已成功的结论。

## 4. B2为何失败，以及停止是否正确

确认的失败阶段是**模型HTTP传输已持久预留之后、取得HTTP响应状态之前**。

| 证据项 | 记录 |
| --- | --- |
| 全局请求号 | 13，B2的第2次请求 |
| 持久状态 | UNKNOWN |
| HTTP状态 | null，未收到可用状态 |
| 该次输入估算 | 5350 tokens |
| B2累计输入预留 | 8900 tokens |
| 从调度到停止 | 45.946秒 |
| 从持久预留到停止 | 45.330秒 |
| 冻结请求超时 | 45秒 |
| 对外停止原因 | TRANSPORT_OR_BUDGET_REJECTED |
| 最终账本halt / error_type | BudgetStop |
| 重试 | 0 |

**这不是额度耗尽。**当时B2只用了2/6请求，全局13/36，输入预留也远低于上限。耗时与45秒请求超时一致，支持“传输等待超时”的判断；但底层原始异常类型被包装为BudgetStop后覆盖，现有证据不能进一步确定是ReadTimeout、连接问题还是服务端等待异常，不能编造具体HTTP错误码或供应商故障原因。

`MeteredTransport`在底层异常后消费预留并停止；外层`GuardedTransport`和P1记录再次写入BudgetStop，原异常类型没有在最终记录中保留下来。这是诊断信息的限制。本轮没有为获取更细信息而重发请求、改计时或修改包装。

B2已实际读取完整正文，第二次序列化请求也包含完整正文；但第二次请求没有成功响应，故不能按协议声称模型已成功获得该正文并完成实现。B2没有可评分候选，独立Oracle没有运行。其原生result.json中`exception_info=null`也不能代表成功：BudgetStop继承BaseException，必须结合STOPPED账本、HTTP UNKNOWN和缺失评分判断。

证据：[B2失败还原](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/evidence/b2_failure_analysis.json)、[HTTP轨迹](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/trials/cs-csm01e05-b2/p1-observer/p1-model-http.jsonl)、[停止事件](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/trials/cs-csm01e05-b2/p1-observer/p1-exposure-stop.jsonl)、[模型错误](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/trials/cs-csm01e05-b2/p1-observer/p1-model-errors.jsonl)、[第二次请求正文证据](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/trials/cs-csm01e05-b2/p1-observer/p1-exposure-request.jsonl)。

正式入口于**2026-11-05 21:33:19北京时间**退出；账本保留UNKNOWN请求，没有退款、清空或自动重试。剩余23个请求额度不构成解除停止的许可；A2、A3、B3没有被启动。

此外，本轮最初的宿主调度命令误用了旧Windows PowerShell，导致其找不到Get-FileHash；该错误发生在authorize之前，未创建账本或Trial。我随后用原已验收的PowerShell 7调用同一启动脚本，才首次进入正式授权和执行，未改变冻结协议。两次宿主日志均保留：[初次调度错误](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/logs/production.txt)、[正式执行日志](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/logs/production_run.txt)。

## 5. 正文送达、安全控制及预算核对

### 5.1 真实送达与评分

| 项目 | A1 | B1 | B2 |
| --- | --- | --- | --- |
| 首响应只读目标Skill | 通过 | 通过 | 通过 |
| 实际完整工具正文与Hash | 通过 | 通过 | 通过 |
| 成功响应对应的后续完整正文请求数 | 5 | 4 | 0 |
| 逐次完整正文核对 | 有效 | 有效 | 第二次请求正文完整，但无成功响应 |
| 真实EROFS / 只读标志 | 通过 | 通过 | 通过 |
| 网络隔离 / 挂载检查 | 通过 | 通过 | 通过 |
| 原Oracle总时限60秒 | 6.751秒，另清理0.053秒 | 7.004秒，另清理0.055秒 | 未调用 |

A1/B1的每个成功实施请求都包含完整目标文件，从frontmatter到文末；文件Hash及规范化正文Hash均一致，未以摘要代替。正式挂载保留Harbor日志目录，Skill为独立只读bind，写打开返回EROFS=30；Agent没有获得源码、Oracle、答案或API密钥。B2的失败不属于只读挂载失败、上下文截断或Oracle超时。

证据汇总：[最终完整性与送达核对](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/evidence/final_reconciliation.json)。该文件面向全部六次的all_pass为false，原因包括B2未完成和后三次未运行；不能把尚未运行的检查读成发生了网络或评分安全违规。

### 5.2 预算

| Trial | 请求数 | 输入估算预留合计 | 已回报输入tokens | 已回报输出tokens |
| --- | --- | --- | --- | --- |
| A1 | 6 | 40292 | 35174 | 2714 |
| B1 | 5 | 29109 | 24867 | 1835 |
| B2 | 2 | 8900 | 仅首次3023；第二次未知 | 仅首次67；第二次未知 |
| A2/A3/B3 | 各0 | 各0 | 各0 | 各0 |

共13次持久预留：12次成功HTTP 200、1次UNKNOWN。已回报用量合计输入63064、输出4616 tokens，**不含未知请求的实际用量**。未知请求可能已被服务端处理或计费，不能按0成本计入，也不能退还请求额度。当前价格配置为null，不将SDK参考cost当作供应商账单。

始终保持每Trial最多6请求、全局36；每请求输入上限20000、每Trial总输入上限100000、completion上限2048；request45秒、Agent300秒、setup90秒、Oracle60秒及重试0。没有放宽参数、另开未计量HTTP通道或绕过Gate。

### 5.3 冻结与历史隔离

- 本轮172份冻结执行文件在结束后仍全部匹配，Anything2Skill算法、正式SkillBank、任务、Oracle及包装正式代码均未修改。
- A/B各7份Skill，仍仅目标文件的M01-R21一句77字节差异，其余内容和frontmatter保持原样。
- A目标文件SHA256：`3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32`。
- B目标文件SHA256：`90e0b3439273789681f54b227624adefb259c513994b708b782fab2139928c74`。
- A/B共同配置一致性identity：`5a6a01a2952d255203715b5fe23e0998e5de451bd8289b86cffdc7ec4512748d`。
- csm01e04停止后的51份历史文件及169份上游源码仍与之前Hash一致。
- csm01e05最终账本SHA256：`e8826d217d3f83207091ef8842e97bfc4d3503dfd6151525b8f2099ae838347e`。

本轮授权证据与来源：[human_approval.json](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/human_approval.json)、[本轮用户批准来源](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e05/evidence/authorization_provenance.json)。计划Hash为`712a90c23dbcc4cc6d9b8b77b81678e7bc3f6fadb5ee9ad1cf74612c84abda35`；授权ID为`cs-authorization-ffa3d5a398a1ac6d83fcc463824079237575eef7797724fbcdbe32719e800bb7`。没有复用csm01e04或历史b1m01e01授权。

## 6. 下一步是否修改Anything2Skill

**暂不直接修改生成算法。**当前已获得有机制证据的一对正向结果，但尚未达到先前承诺的3+3标准。应先保留原始传输异常、确认45秒边界内的调用稳定性，再为新的完整实验明确授权与冻结；不能在csm01e05中补跑或把这一次成功改写为3+3验证完成。

若后续完整实验支持同一结果，最小优先改动位置仍是：

1. [AutoSkill4Doc/prompts.py:39](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:39)，`build_offline_extract_prompt`：收窄“删除names/IDs、不总结narrative facts”的边界，保留使任务可执行的领域对象—状态—否定—范围关系。
2. [AutoSkill4Doc/prompts.py:169](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:169)，`build_offline_extract_expand_prompt`：要求这些源文命题进入可见Skill正文，而不是只保存为泛化步骤或Support。
3. 先验证[extractor.py:857](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:857)、[896](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:896)、[996](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:996)的规划、展开及Draft传递链，只有发现字段裁剪才修改相应实现。
4. 只有Draft已保留、Spec又丢失时才处理编译阶段；M01-R21没有证据要求改注册、去重、相似度阈值或Oracle。

已有阶段审计显示该命题在Source/Window/Support存在、Draft/Spec缺失；本轮A1/B1为“补回正文具有任务价值”新增了一个有效配对证据，但没有证明某一提示改动是唯一原因或自动生成后也一定奏效。参照[人工修复规范](D:/AS/analyize/2026-11-04_CorrectedSkill最小干预实验设计与候选审计/corrected_skill_rule_repair_spec.md)、[pilot协议](D:/AS/analyize/2026-11-04_CorrectedSkill最小干预实验设计与候选审计/corrected_skill_pilot_protocol.md)及[后续改动定位](D:/AS/analyize/2026-11-04_CorrectedSkill最小干预实验设计与候选审计/corrected_skill_next_step.md)。

本轮已停止。所有成功结果、失败请求、候选代码、请求/响应/工具轨迹、Hash和账本保留原位；没有启动新的实验身份。
