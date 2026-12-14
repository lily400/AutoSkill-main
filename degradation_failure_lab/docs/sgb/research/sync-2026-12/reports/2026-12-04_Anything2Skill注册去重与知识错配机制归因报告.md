# Anything2Skill 注册去重与知识错配机制归因

2026-12-04，北京时间。复核对象为 Capacity `b1c06g03` 的 C06-R07 和 Scrapy041 `b1s41g06` 的 FormRequest 错配。依据历史 Window、Support、Draft、SkillSpec、HTTP 请求响应、注册决定、变更日志和冻结产物开展只读核查。[两案逐条证据与代码指纹](<D:/ASdoc/2026-12-04_Anything2Skill注册去重与知识错配机制归因/evidence/registration_trace.json>)

## 一、结论

- **Capacity** 的完整相位表已进入一个 Draft 和对应 SkillSpec。注册请求压缩时省略了含相位表的示例，证据摘要也没有保住 E12。模型依据同批候选作出三个丢弃决定，彼此依赖的两个候选都没有落盘。冻结库失去完整联合规则，仍保留 A、C 及 E5 的局部片段。
- **Scrapy041** 的原始模型响应选择了同批次、语义相关的 FormRequest 候选 UUID。该 UUID 不在获准的已注册目标列表中。注册器的缺失目标回退选择首个同层同节点的历史技能，把表单描述和正文覆入主机名正则技能，保留旧 UUID 和名称。
- 两案的执行路径位于两个历史批次实际运行的 `AutoSkill4Doc/store/versioning.py`。实验适配层对接公开入口、加载输入并记录调用。已核对仓库最早归档代码与两次运行指纹。原作者独立发布版的来源和版本仍需单独确认。[注册判定实现](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1253>) · [原始响应与历史函数对比](<D:/ASdoc/2026-12-04_Anything2Skill注册去重与知识错配机制归因/evidence/registration_trace.json>)

## 二、Capacity 的首次丢失位置

### 原文、Window 和 Support

Morning Rush S6 为 N3 定义周期 6，A 的余数 0–1 允许 `E2/E10`，B 的 2–3 允许 `E3/E5/E12`，C 的 4–5 允许 `E18/E19/E7`。周期和三个带范围的集合共同定义完整规则。复核找到三个完整保留 S6 的 Window，其中 `ba384462-7c41-5fa0-94d7-b0ca28ad54cc` 和 `c8b5f098-47ab-5d03-8b62-28a075db2e52` 分别为两个含 E12 的候选提供来源。Support `943be3bf-31b5-5f73-bd50-d73107ed238f` 和 `2252aa5c-2620-5fd3-8749-d125db8f847c` 都包含 S6 原文三相。[S6 原始相位表](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/0e5060b3133dcd4b/context.md:322>) · [Window 与 Support 实际输出](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/SkillBank/.runtime/intermediate_runs/20261030T191224_1ed6ce0b/extract/result.json>)

原文内部范围有交叉。S3 把 E3 写为 N3→N4，S6 把 E3 列在 N3 的 Phase B 并描述来自 N4，S7 又把 E3 用作 N4 Phase 1 的进入边。S3 的 E7 为 N3→N7，S6 把 E7 列入 N3 Phase C 的返程，S4 另列出 N7→N3 的 E18。E12 的终点为 N3，但 S3 的末列写为 UNSIGNALIZED，S6 又把它列入相位集合。S5 未列 N9，S6 Phase A 包含来自 N9 的 E10。这些矛盾属于原文，实验补丁保留 S6 字面集合，E2 的方向与相位取值在主判据范围内一致。[S3–S7 的路段方向和节点设置](<D:/AS/AutoSkill-main/degradation_failure_lab/data/raw_sources/sgb/5a8bd61d/0e5060b3133dcd4b/context.md:289>)

### 编译候选和真实决定

三个目标候选在同一份文档的编译结果中依次为第 29、43、150 个，历史 HTTP 请求依次为 443、457、564。三个请求均为 `hits0`，`existing_skills=[]`；实际有效决策都是 `discard`，`matched_skill_ids=[]`。下表的“理由提及”来自原始响应，表示丢弃理由里指认的同批候选。[Draft 和 SkillSpec](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/SkillBank/.runtime/intermediate_runs/20261030T191224_1ed6ce0b/compile/result.json>) · [注册执行顺序](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/pipeline.log:842>)

| 候选 | Draft 到 SkillSpec 实际保留 | 丢弃理由提及 |
| --- | --- | --- |
| `498f61c2-c09c-55dd-a164-ecec86574652` | 通用 CycleLength 取模与按 Duration 累加的步骤，示例为空 | `925eb828` 覆盖过程且越界处理更清楚 |
| `925eb828-abed-52e7-9b26-6f667e71cc28` | N3 Phase B 的完整 `{E3,E5,E12}` 实例，另有 N4 的实例 | `498f61c2` 实质重复 |
| `a1bb3a8f-900b-5f73-ae79-792aa1e17bb0` | 一个示例完整含 N3 的周期、三个区间和三组边 | `498f61c2` 已覆盖周期映射 |

所列三者中完整表仅见于 `a1bb3a8f`，定向扫描全部 162 个 SkillSpec 的 E12 字样也只定位到 `a1bb3a8f` 和 `925eb828`。候选的通用映射步骤有重叠，具体相位、范围和边集合是互补知识。按 Duration 累加确定相位的过程与固定案例的 S6 表属于不同信息。[443 原始模型响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/443/response.json>) · [457 原始模型响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/457/response.json>) · [564 原始模型响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/564/response.json>)

### 丢弃为什么会造成知识损失

1. `_compact_skill_for_change_decision` 传输名称、描述、目标、有限工作步骤和注意事项。请求不带 `examples` 或完整 `skill_body`。候选支持摘录最多先截 180 字符，peer 甚至没有证据摘要。在 564 的真实请求中，模型看见了 `a1bb3a8f` 和同批 `498f61c2`，未看到前者携带的完整相位示例；三份请求均未包含 E12。具体规则在 **SkillSpec→注册判定输入** 这一步首次从完整候选的可见内容中消失。[证据摘要截取](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:675>) · [判定载荷构造](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:711>) · [564 实际注册请求](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/564/request.json>)
2. `classify_change` 根据同批候选排名把最多三条 peer 送入 `hits0`。每个候选独立决策，`reconcile` 的 peer 列表仍来自整批 SkillSpec。443 依据 925 丢弃 498，457 依据 498 丢弃 925，564 又依据 498 丢弃完整表。采纳这些决定时没有检查引用的覆盖者是否保留，也没有执行逐条规则覆盖比较。三条记录均在 `discard` 分支跳过落盘。这个闭环有实际请求和回复证据，无法从现有材料估计换模型或改摘要以后它会发生多少次。[同批候选选择和 LLM 决策](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1253>) · [独立判定顺序](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:2422>) · [跳过已丢弃的候选](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:2602>) · [443 peer 输入](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/443/request.json>) · [457 peer 输入](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/http/457/request.json>)
3. 冻结包中这三个 UUID 均无对应完整保留项。最终的 `7a6e9eab` 同样从完整 S6 Support 编译，自己的 Draft 只保留 N3 Phase A 片段及 N4 示例，说明这条分支更早发生抽取收缩。其他冻结项保有 Phase C 示例，如 `8e27fa3d` 和 `20b40923`，`bd6bfb2f` 保有 E5 的 Phase B 片段。92 份冻结正文均无 E12 字样，联合规则为 **部分保留**。完整候选未落盘发生在注册阶段，已保留载体的局部抽取损失也需分别记录。[注册后的 92 份 SkillSpec](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/SkillBank/.runtime/intermediate_runs/20261030T191224_1ed6ce0b/register/result.json>) · [冻结目标载体的 Phase A](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/_snapshots/b1c06g03/skills/7a6e9eab-6dcc-5815-a865-97f808da1949/SKILL.md:16>) · [冻结 Phase C 示例](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/_snapshots/b1c06g03/skills/8e27fa3d-69c6-5a60-bbff-e6e29b4abf32/SKILL.md:16>)

## 三、Scrapy041 的实际错配链

| 步骤 | 实际内容 |
| --- | --- |
| 注册前 | `528f4659-d967-5991-9fdb-ae607e7fb23c`，0.1.0，名称「主机名正则匹配判定」。描述及正文均为缓存 URL 解析、空 hostname 回退、对预编译正则调用 `search` 及返回布尔值。 |
| 新候选 | `95f819df-bb3c-5011-9e68-ae610d62afec`，名称「FormRequest.from_response 表单预填充与提交」。描述和正文包含表单筛选、字段覆盖与排除、点击控件控制，属于 FormRequest 微技能。 |
| 原始模型决策 | HTTP 186 选择 `merge`，目标为同批 peer `851898c6-bc01-592d-8f6b-72fedaf26d7d`「FormRequest 表单提交与登录模拟」。该 UUID 与 FormRequest 语义相关，属于 peer 列表。合法 existing 列表仅有主机名正则和 `process_request`。 |
| 实际目标 | `local_retarget reason=missing_target` 把 UUID 换成 existing 列表中同层同节点的第一条 `528f4659-d967-5991-9fdb-ae607e7fb23c`。决策归档保留 `merge` 与原始表单合并理由。 |
| 注册后 | 该 UUID 升为 0.1.1，仍名「主机名正则匹配判定」，description 与正文均成为 FormRequest。旧 support ID 和新 support ID 一起保留，hostname 的执行知识从该条活跃正文消失。同批 FormRequest 登录模拟技能独立创建。 |

[创建时的 hostname SkillSpec](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/SkillBank/.runtime/intermediate_runs/20261101T115032_ae2c5fec/register/decisions/528f4659-d967-5991-9fdb-ae607e7fb23c.json>) · [186 的 existing/peer 列表](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/http/186/request.json>) · [186 原始 merge 响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/http/186/response.json>) · [目标改写和实际合并日志](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/pipeline.log:408>) · [最终注册决策](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/SkillBank/.runtime/intermediate_runs/20261101T115032_ae2c5fec/register/decisions/95f819df-bb3c-5011-9e68-ae610d62afec.json>) · [0.1.1 合并变更](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/SkillBank/.runtime/document_registry/change_logs/74f9f4eb-3682-47a6-b818-0cc5618bee50.json>) · [注册产物](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/SkillBank/.runtime/document_registry/skills/528f4659-d967-5991-9fdb-ae607e7fb23c.json>) · [冻结 SKILL.md](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/_snapshots/b1s41g06/skills/528f4659-d967-5991-9fdb-ae607e7fb23c/SKILL.md>)

触发的代码是 `classify_change` 中的缺失目标分支。先用 `existing_by_id` 解析 UUID，匹配为空后，按 `_same_asset_layer` 和 `_same_asset_node` 取首条合法项。两个候选都属于 micro 层，类别相同足以通过这个回退。随后 `merge_skills` 调用 `_skill_with_frozen_identity`，基于旧实体拷贝身份字段，并用新内容覆盖 description、body 等字段。错配在注册结果与版本日志里已经成立，后续发布保留了该状态。模型选择了不合法的目标集合，代码的回退把它转成对无关技能的写入。[目标解析与缺失目标回退](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1379>) · [merge_skills](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1842>) · [冻结身份并替换内容](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:464>)

## 四、原方法、复现适配、模型与工程的证据

| 层面 | 当前核查所得 |
| --- | --- |
| 已归档的 Anything2Skill 实现 | 两次运行的 `upstream_before` 与 `upstream_after` 一致；本地 `versioning.py`、`pipeline.py`、`registry.py` 与运行时 SHA256 匹配。Git 最早导入 `23e2c236`、归档对象 `c820a0ee`、`3073a1a1` 与现有文件的核心函数 AST 完全一致。可以把问题定位到历史引擎内的注册路径。 |
| 本地复现适配 | 两份实际 `wrapper_snapshot` 载入该源码，通过 `extract_from_doc` 调用，负责输入、运行配置、HTTP 观察和日志。当前轨迹没有指向适配层改写目标 UUID 或重写注册结果。模型网关、embedding/family 配置对检索和模型判断的影响仍属于实验条件。 |
| 模型判断 | Capacity 逐项把程序能力重叠判为可丢弃；真实请求缺了关键例子。Scrapy041 模型在 peer 和 existing 的合法域之间选错，理由本身指向正确主题。 |
| 确定的工程问题 | Scrapy 缺目标时自动转向语义未经验证的第一候选，合并后出现可复核的名称与正文错配。Capacity 的同批覆盖关系缺少保留者确认，实际造成了双向丢弃和完整表缺失。 |
| 原作者公开发行归属 | Git 对比覆盖本项目最早可见的引擎与历史运行版本。作者单独发布的原始提交或发行包尚未独立确认。 |

[Capacity 运行源码指纹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/upstream_before.json>) · [Scrapy041 运行源码指纹](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/upstream_before.json>) · [Capacity 适配入口](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case102_capacity/clean/b1c06g03/wrapper_snapshot/degradation_lab/adapter.py:41>) · [Scrapy041 适配实际调用](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/gen/sgb/case041_scrapy/clean/b1s41g06/wrapper_snapshot/degradation_lab/adapter.py:168>) · [AST 对比与工件 Hash](<D:/ASdoc/2026-12-04_Anything2Skill注册去重与知识错配机制归因/evidence/registration_trace.json>)

## 五、关系覆盖与最小后续方案

注册提示支持 create、strengthen、revise、merge、split、unchanged、discard 等动作，并区分层级。完全重复、部分重复、包含关系可以由模型提出动作，具体规则集合没有独立覆盖验证。互补知识可能在仅描述通用流程的摘要中消失。条件或范围可通过约束文本进入摘要，裁剪过后无一致性检查。冲突提示依赖支持摘要，结果没有逐条保真校验。完全无关的同层技能仍可能被确定性回退选中，Scrapy041 已提供实例。[版本动作与提示约束](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1287>) · [hits0 同批去重提示](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:1325>)

两个案例支持同一个待验证的研究方向，即让注册及合并使用可追溯的规则关系和变更前后的知识覆盖。已经定位的直接触发分别是 **无保留者的同批 discard** 和 **无合法目标时的 retarget**，后续应分别验证。

- **先隔离工程修复。** 新版本重放 #186 的已归档响应，验证无合法 existing 目标时保留旧记录并给出可审计的待处理结果。补测合法目标和同层不相关目标。复验范围先限 Scrapy041 受影响实体及其同类分支，历史基线保留。
- **再验证知识保留机制。** 用 Capacity 三个归档请求和决定做最小离线重放。要求 discard 能指向实际保留且覆盖候选规则的记录；在同批全部舍弃时保留含独有规则的候选。测试时分别记录完整相位组、E12、已有 A/C 以及原文冲突条件，观察规则覆盖和误合并，暂不增加新的检索或模型模块。
- **下游证据另立。** C06-R07 A/B 对照检验恢复 S6 以后 Agent 是否按相位拒绝 E2。即使 case6 改善，也只支持目标分支的受控证据。合并机制优劣还需要独立的注册覆盖与误改检验。[正式判据与覆盖边界](<D:/ASdoc/2026-12-04_Capacity_C06-R07互补规则丢失修复对照实验准备/data/oracle_discriminability.json>)
