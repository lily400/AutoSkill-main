# B1 分类体系与 SkillBank 长期架构设计

日期：2026-10-28（北京时间）  
状态：**架构决策已确定；本轮仅设计，尚未实施下述新增机制。**

## 1. 已确定的方案

采用**“源文档集合为生成边界、生成配方为复现边界、冻结快照为共享边界、任务绑定为消费边界”**的 SkillBank。默认对一个任务允许的完整源集合联合运行 Anything2Skill；完全相同的输入与条件可以共享指定冻结快照。部分重叠集合第一版分别生成，后续通过独立冻结的组件和显式组合清单复用，禁止从更大混合库中按标签或 support 过滤后冒充独立产物。

分类采用三层职责：**Domain 组织知识目录，Family 表示同一规则体系，Skill 表示有明确适用条件的可复用能力或知识单元。** Family 不充当源数据权限、任务身份或库版本。Scrapy、Pydantic、NeuroKit 等按完整框架归族；组件、函数、工作流阶段、角色和场景优先使用 Skill 或适用范围字段表达。

当前必须落实四件事：①版本化分类目录与来源映射；②生成配方和冻结快照身份；③严格校验的任务—快照绑定；④修复版默认 Family 与修复版配置 Family 的独立对照。真正的文档内多 Family 路由、部分集合组件复用、自动分类和目录检索后置，第一版不依赖它们。

本设计承接《B1设计前置审计》，同时以已完成的元数据修复为新的工程基线。旧审计中“草稿丢字段、首次注册后才补齐”的结论描述的是修复前状态，不再作为当前故障。35 项相关零模型测试已通过，本轮不重复执行这些测试，也不重复初审 99 份源文件。[前置审计 L5](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:5>) [修复记录 L1](<D:/AS/analyize/ONT/2026-10-28_SkillDraft修复记录.md:1>)

## 2. 采用的事实与本轮增量

沿用固定 SkillGenBench 提交 5a8bd61d8191e34fa1bbbffbff7f70db1d2a027d 的审计结论：187 个任务、169 个有源任务、18 个零源任务；211 次引用对应 99 份不同内容，组成 86 个非空源集合，其中 35 份文件有多任务复用。B0 十任务使用的 15 份文件及十个集合均未被其他注册任务复用，因此 B0 可以研究 Family 配置，却不能证明同集合共享的成本收益。[前置审计 L42](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:42>)

本轮只从既有报告提取文档编号、内容 SHA、候选知识体系和共享关系，完成分类归并与架构设计。对当前源码只复核修复位置及仍影响设计的字段过滤条件；没有重新读取 99 份原文，也没有重新分析 Verifier、Agent 轨迹或评分。

|工程状态|本设计采用的解释|
|---|---|
|修复前 B0|历史基线，保持当时源码、生成配置、Skill、结果和评分修订记录。|
|当前修复版 R1|extractor 将三个非空 Family/profile 字段传入草稿；compiler 继承至 SkillSpec；首次 reconcile 前补齐缺失字段，保留已有显式值。|
|修复的实际边界|修复传递链，不自动增加文档内分族、分批、跨库组装或稳定 family_id 检索。|
|仍需工程约束的边界|检索仍以名称/profile 等字段过滤，空字段不触发对应的排除条件；名字、ID、profile 必须由同一分类版本校验一致。|

当前修复位置：[stages/extractor.py L1081](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:1081>)、[store/versioning.py L2909](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:2909>)。仍存在的检索条件：[store/retrieval.py L405](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/retrieval.py:405>)。本轮未修改这些文件。

## 3. Domain—Family—Skill 的职责与粒度

### 3.1 三层契约

|层级|确定的职责|身份与归属|明确边界|
|---|---|---|---|
|Domain|为人和目录组织上位知识范围；支持汇总、发现和统计。|稳定 domain_id；每个 Family 有一个主 Domain，可带跨领域标签。|不决定哪些文档能进入某任务，也不决定两个 Skill 能否合并。|
|Family|标识共同的规则来源、术语、适用条件与解释框架，例如一个软件项目、一套比赛规则、一份组织工作规范或有边界的知识材料。|稳定 family_id；一份源文件可涉及多个 Family；每个可执行 Skill 有一个主 Family。|不按某一次任务、失败点、函数名或输出格式建族。|
|Skill|表达可复用的判断/操作/交接合同，或可引用的知识单元；有适用条件、步骤或知识内容、输出和源证据。|保留 Anything2Skill 的 skill_id/version；库外引用必须再带 snapshot_id。|一个 Skill 可以引用同族多文档，不能凭“同 Family”扩张源材料或角色权限。|

Family 的类型可标为 software_framework、rule_system、workflow_contract、reference_corpus；这些是描述性类型，不增加新的执行层。事实型的 Nuggets 统计、约鲁巴历史、康德材料可以产生 knowledge_reference，无须强行改写为工作流。

“任务分类”继续保留在 benchmark/task 元数据中，与上述知识分类平行存在。数据集 collection 原值只作来源标签；例如 Finance 目录中的文学节材料进入组织运营 Domain，不据目录名创建金融 Family。

### 3.2 Family 粒度规则

第一版按照以下准则定界：

1. **同一框架保持一族。** Scrapy 的 Feed、请求、Middleware、Depth、Settings 均属 scrapy-framework；Pydantic 的 validators、unions、TypeAdapter、config 均属 pydantic-validation；NeuroKit API 文档与项目 README 归 neurokit。它们内部有多种能力，但共享对象模型和规则语境。
2. **只有操作目的相似，不足以合并。** CoquiTTS、F5TTS、Kokoro、Piper 的接口与约束来自不同项目，分别建族；实验数据分析与单位解释的两个不同工作合同也不因“都处理数字”自动合并。
3. **角色与局部场景先作为适用范围。** 中央裁判与边裁归 powerlifting-officiating，分别记录 role 和 authority；文学节作者联络与物流归 literature-festival，分别记录职责。AFN 核心规则、场景例外和遥测格式保留同族，规则优先级在 Skill 内表达。
4. **真正不同的规则体系才增加 Family。** Sanctuary 规则书与桌游咖啡店服务职责、PolyDB API 与交易系统工程约束分别登记两个 Family。当前主标签运行与未来精确分段的区别见第 4 节。
5. **粒度改变必须有源证据。** 后续拆族须证明长期存在独立的术语/规则适用范围，并给出跨多个能力的边界；合族须证明共享的规范来源与兼容性。单次失败、Skill 数量多、召回困难或任务得分变化都不是单独的拆族理由。

不设“每族必须至少几个任务/文档”的门槛。当前数据是异构任务整理片段，许多框架只有一份文件；强行合并反而会丢掉规则来源的差别。也不追求“Family 越多越好”：函数级和环节级细分先作为 facet，不改变执行族。

### 3.3 全数据集目录 v1 的确定结果

采用 **14 个 Domain、67 个主 Family，加 2 个明确的次级规则体系，共 69 个 Family 条目**。99 份有内容的文档各有一个主 Family；D082、D096 另登记次级 Family。该数目是对既有审计归并的设计结果，不是新审计发现，也不是要求生成 69 个库。

完整目录见附录 A。软件文档按框架跨来源归并；D064/D093 合为文学节，D090/D091 合为力量举裁判。18 个零源任务标为 SOURCE_PENDING，不从任务名猜 Family，不生成空集合快照。

|Domain ID / 名称|主 Family 数|次级 Family 数|按主归属计的文档数|
|---|---:|---:|---:|
|web-docs / 信息采集与文档处理|8|0|18|
|software-data / 软件、类型系统与数据工程|5|1|8|
|audio-speech / 音频与语音处理|8|0|14|
|vision-media / 视觉与视频处理|13|0|15|
|scientific-analysis / 科学数据分析与形式系统|4|0|13|
|operations / 组织运营与业务流程|7|1|8|
|humanities-content / 人文知识与内容生产|5|0|5|
|legal-materials / 法律材料与服务流程|2|0|2|
|nutrition / 营养与膳食|2|0|2|
|environment / 生态与环境风险|2|0|2|
|sports / 体育数据、裁判与场馆|5|0|6|
|rule-simulation / 规则游戏与封闭仿真|2|0|2|
|device-operations / 设备操作与维护|2|0|2|
|education-quality / 教育评估与质量控制|2|0|2|
|合计|67|2|99|

分类目录分为两个状态，避免把认识上的决定误作执行资格：

- **目录已登记**：源文主题与归属已有审计依据；包括短 README、索引和 autodoc 占位文档。
- **可生成/可评测**：另行通过既有来源、运行环境、适配器及证据充分性检查。目录登记不自动批准任务入队，短片段不据此获得源外知识。

第一版固定 family_id 和显示名，分类版本为 sgb-family-v1。Family 更名、拆分、合并都形成新分类版本，旧快照保留旧名字和映射。由于现有检索/可见树仍使用 family_name，暂不做“只改显示名、不影响行为”的承诺。

### 3.4 语义 Domain 与执行参数分开登记

新目录记录 semantic_domain_id；B1-F 首轮继续使用每个 B0 case 原有的 domain、domain_type、taxonomy_id、asset_tree。否则同时改变检索过滤、身份键和提示，无法归因于 Family。

Family 选择采用源文驱动的**显式映射**，由同一版本解析出 family_id、family_name、profile_id。全量 69 条目录放在管理层；每个单族生成单元只加载该族的最小 YAML 候选并显式指定 Family，不把其余 68 个族的名称或说明注入生成提示。profile_id 沿用现有 taxonomy/profile 派生方式，分类目录版本另记在 recipe 中；因此这轮研究显式分类配置，不研究自动分类准确率。现有代码中的 task_family、method_family、asset_type、granularity 继续保留原职责；它们不等价于本设计的 Family。


### 3.5 B0 十任务的配置落点

下面只落实主 Family，不按 Verifier 或历史得分调整粒度。三个 Scrapy case 使用同一族，两个 Pydantic case 使用同一族，但不同源集合仍各自生成。

|B0 case / 任务|源文档|B1-F 主 Family|
|---|---|---|
|case003_san / sanctuary_endgame_scheduler_002|D082|sanctuary-rules（primary_batch，含次级服务规则）|
|case024_sgb / scrapy-task-024|D028|scrapy-framework|
|case041_scrapy / scrapy-task-041|D029、D025、D027、D024|scrapy-framework|
|case101_monitor / monitoring_gap_brief_classifier_001|D076|sawcs-monitoring|
|case102_capacity / capacity_aware_edge_admission_controller_006|D083|afn-simulation|
|case001_pyd / pydantic-task-001|D019|pydantic-validation|
|case050_scrapy / scrapy-task-050|D026、D030|scrapy-framework|
|case004_pyd / pydantic-task-004|D020、D018|pydantic-validation|
|case103_reviews / reviews_csv_conformance_validator_007|D086|sku-review-workflow|
|case104_referee / referee_attempt_decision_router_009|D091|powerlifting-officiating（边裁权限必须保留）|

来源与原顺序沿用既有任务/输入清单；本表不代替有序生成计划。[前置审计 L74](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:74>)

## 4. 多 Family 输入的处理决策

### 4.1 先区别“多主题”与“多规则体系”

一份 Settings 文档涉及下载、去重、Feed，不必有多个 Family；它们属于 Scrapy 的共同体系。一个 Review 工作流含输入检查、匹配、情感、统计，也先保持一个 Family。反之，咖啡店客户服务规则与游戏规则具有不同目的和权限，属于真实混合。

上述判断直接继承前置审计的源文证据。不能让自动分类器仅按标题词数量决定拆族，也不能把文档长度、任务个数或生成 Skill 个数当划分标准。[前置审计 L91](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:91>)

### 4.2 第一版与长期目标的确定行为

|输入情况|第一版确定行为|长期精确处理|
|---|---|---|
|一个文件、同体系多个主题|完整输入、一个显式 Family；主题作 facet。|保持此方式，除非新源证据证明存在独立体系。|
|一个文件、确含多个体系，已有可解释主体系|B1-F 对照保留原始全文，用主 Family 作批次标签；登记 secondary_families、assignment_scope=primary_batch、mixed=true。|通过有来源映射的 SourceView 分成规则单元，各自进入相应 Family 的生成单元。|
|一个文件、无法决定主体系或规则边界冲突|标为 ROUTING_REQUIRED；不自动猜主族，不自动进入长期可复用库。|完成针对混合边界的定点审阅后才能建 SourceView；不是重做全部文档初审。|
|多个文件、同 Family、语境兼容且规则互补|对完整允许源集合联合生成；允许原生跨文档注册。|仍为默认；可按依赖关系形成更小、闭合的复用组件。|
|多个文件、真实不同 Family|计划检查明确标为 ROUTING_REQUIRED，第一版不把原生 mixed_rule 回退当作处理成功。|按 Family 与适用语境建立独立生成单元，再以组合快照交付。|
|同 Family 但规范版本/角色规则冲突|先登记冲突及适用范围，未经解决不进入可合并生成单元。|允许在明确区分的组件中并存；不能靠名称相同自动合并。|

**对当前 B0 的决定**：D082 继续以 Sanctuary 为主批次标签，保留服务规范次级标记；这测量的是主体系分类提示的影响，不能宣称整份文件及每个产出 Skill 都已完成准确分族。D083、D086、Scrapy 与 Pydantic 的多能力文档维持框架级 Family。D096 属全量目录中的另一明确混合文件，采用同样的“主 PolyDB、次级工程规范”登记。

primary_batch 快照可在**完全相同全文源集合与条件**下共享，但其 Skill 不能作为“纯 Family 组件”抽出复用。任务绑定显式接受这一粗分类范围。精确多族模式的产物使用新的 recipe/snapshot，与主标签模式并列，不能原地重标旧 Skill 来冒充精确路由。

前置审计中的有源多文件任务属于 code_doc，按本目录均可归入同一软件体系；同族不等于已经验证所有版本与规则兼容。因此上述跨 Family 阻断不会要求立即实现通用组装器；遇到新跨族集合时明确等待该能力，而非静默退化成未分类全局库。

B1-F 对源文已有歧义只作登记，保留原始输入与十任务名单，不新增按结果筛选或修正规则的步骤。上表的冲突门针对新建可合并生成单元及长期组件准入；它不授权回写历史材料。

### 4.3 SourceView 的最小设计，作为后续机制

SourceView 是原文件的确定性文本视图，记录 parent_source_sha256、原文行/偏移区间、必要的标题/定义/例外上下文、transform_version、view_sha256 和所属 Family。原始文件不修改；视图不以模型摘要替代证据，不能为了任务答案删掉相反条款。

切分必须满足：

- 所有输入区段有归属或显式保留为例子/情境/元信息；不得静默丢段。规范与对话实例分开标记，但清洗或排除规则属于另外的预处理版本。
- 被抽取规则所依赖的定义、适用条件、优先级和例外一并保留；无法确定依赖范围时扩大到完整逻辑文档或暂不切分。
- 通用定义可被多个视图引用，来源哈希相同但生成条件不同，不能因此把两个 Family 的 Skill 混为一个。
- 角色、软件/规则版本、产品型号、场景约束作为 applicability 传递；视图的父文档仍必须在任务允许源集合内。

长期采用一个主 Family 的 Skill。跨 Family 的组合能力通过显式 depends_on 连接多个冻结组件；确有编排规则时，单独生成有源依据的编排 Skill，而不是创建一个没有边界的“通用 Family”。这项能力后置，不要求第一版实现依赖图推理。

### 4.4 修复后的 Anything2Skill 能力边界

|能力|当前可直接使用|仍必须增加的机制|
|---|---|---|
|候选与显式 Family|YAML 候选、名称/别名/keywords、默认族、入口 family_name/profile_id 已有。|源 SHA 到分类版本的登记与运行前校验由实验管理层增加。|
|字段传递|修复后的 DocumentRecord→SkillDraft→SkillSpec→首次注册传递已具备。|检查三个字段与计划一致，防止 unit_metadata 显式覆盖造成不一致；默认基线允许旧默认族的空 family_id，配置族要求完整一致。|
|一个批次一个族|当前 resolver 和 pipeline 就是这一作用域。|多族路由、多个独立调用及组合交付不是 YAML 开关。|
|同族多文档交互|按文档编译，再顺序注册到同一库，原生可比较/合并/去重。|控制允许源集合、输入顺序、初始空库和规则适用性；不把“可合并”写成“必然正确互补”。|
|单文件多族|可保留主批次标签并传递。|SourceView、段落归属、证据闭合与逐单元分批；不能只给三个字段塞列表。|
|跨族硬隔离|非空且不同的 profile/name 可以排除部分召回。|当前仍按显示名且空值不排除；长期用独立生成单元和来源绑定隔离，不依赖这个过滤器作为权限机制。|
|多任务共享|已生成 canonical 包可以无损复制。|当前 case 强绑定、单 generator_run_id 合同需要受控的快照绑定分支。|
|多库组合|没有现成的研究级完整合同。|组合清单、来源并集、ID冲突、版本、依赖与引用校验。|

依据：既有审计的 resolver、compiler、检索与本地接口追踪 [前置审计 L128](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:128>)、[前置审计 L235](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:235>)；修复后变化仅以上述两个实际源码位置和修复记录为准。

## 5. 长期 SkillBank：五个逻辑对象，文件清单即可起步

```mermaid
flowchart LR
    A["源文件内容 SHA"] --> B["非空 SourceSet"]
    B --> C["BuildRecipe<br/>条件、顺序、版本"]
    C --> D["BuildRun<br/>独立生成实例"]
    D --> E["FrozenSnapshot<br/>不可变完整包"]
    F["任务允许源集合"] --> G["TaskBinding<br/>来源与条件校验"]
    E --> G
    G --> H["独立任务安装目录"]
```

这里的“Bank”是持有完整生成来历的一次冻结知识产物。Domain/Family 目录提供浏览和索引，不决定物理存储归属。不先引入数据库、服务或全局向量库。

### 5.1 内容身份与生成身份

|对象|最少字段|确定的身份规则|
|---|---|---|
|Source / SourceSet|原始文件 SHA256、所有来源别名/manifest；source_set_id。|source_set_id=规范化排序后的非空不同内容 SHA 集合的摘要。重复引用保留 provenance，但不制造新内容身份。|
|BuildRecipe|source_set_id、输入计划、生成条件、分类/代码版本、提示元数据策略。|recipe_id=完整声明条件的规范化摘要；它识别可复现配方，不保证输出确定。|
|BuildRun|recipe_id、独立 run_id、repeat/seed（如支持）、开始时间、实际模型标识、完成状态、resume祖先。|同 recipe 可有多个独立实现；run_id 不等于缓存键。|
|FrozenSnapshot|run_id、Skill ID/version、全包文件哈希、support/provenance、源暴露范围、冻结状态。|snapshot_id=不可变冻结清单摘要；同字节包可有不同生成来历，另用 package_set_digest 比较安装字节。|
|TaskBinding|task_key、允许源集合、snapshot_id、条件/实验组、范围模式、消费者版本。|任务明确绑定某一快照；运行开始时固定，不跟随 latest。|

一个 bank_manifest 可以承载 SourceSet、Recipe、Run 三个逻辑对象；不要求为每个概念分别建立存储系统。冻结清单复用现有 skills_manifest 的结构，增加身份和范围字段即可。

### 5.2 Recipe 必须包含什么

以下内容参与 recipe_id，缺一项就不能判定为严格的同条件复用：

- 实际输入字节集合，以及**有序输入计划**、相对文件名/布局；若使用视图，包含视图及父文档哈希、转换版本。集合无序，执行计划有序，两者不能混用。
- 生成模型/provider/参数、能够取得的模型版本，提取、窗口、编译、检索、注册参数，预算上限、重试及错误处理策略；不保存凭据。
- Anything2Skill 与本地 wrapper 的实际源码指纹、prompt 模板、taxonomy 文件字节、实际使用的分类映射及显式 Family/profile。模型同名但版本信息不足时保留其不确定性。
- prompt_metadata_policy，以及模型真正可见的稳定元数据；所有外部文件或已有资源若可被生成器读取，也必须纳入输入范围与指纹。
- 生成模式（joint_set、未来的 partitioned_families 或 component_union）、条件类型（clean/具体退化变体）、初始空 store 的声明。

第一版统一要求 **initial_store=empty**，不从别的任务或旧版本 warm start。以后若增加增量构建，所有父快照及其传递依赖必须进入 recipe 和源暴露范围，不能把它当透明优化。

配置中显式设置的 seed（若接口支持）属于 recipe 的生成参数，实际 seed 同时记录在 BuildRun；重复编号只属于 BuildRun。需要重复试验时强制创建独立 run，不能命中同一个冻结快照伪装成多个独立生成。允许跨任务共享时显式选择 reuse_frozen；同 recipe 有多个快照时，由预先确定的实验绑定选择，不按得分选最好，也不按最近修改时间自动选择。

规范化摘要的编码、键序、Unicode 与列表顺序规则需在 schema_version 中固定。实际目录可用短 run_id，完整摘要存清单并校验碰撞，避免 Windows 长路径问题。

### 5.3 冻结与消费的行为

生命周期采用 PREPARED→RUNNING→COMPLETED→VERIFIED→FROZEN；只有 FROZEN 快照可被新的任务绑定消费。失败、部分完成、来源不完整或冲突未解决的运行不得成为共享缓存。

冻结保留完整 canonical package，不复制可见导航树来替代 canonical 包。任务安装到独立的评测工作目录并逐文件验证；它无权更新源 bank。下游产生的反馈、补丁和评分留在该任务的 eval 产物，不自动回写库。

Snapshot 更新一律创建新版本，旧绑定继续指向旧快照。生成条件、源文件、分类映射、规则版本或 package 字节发生变化，都不能沿用旧 snapshot_id。历史实验引用的快照不进入清理候选；第一版不实现自动垃圾回收。

库外 Skill 引用使用 **(snapshot_id, skill_id, version)**。现有 UUID 不包含完整源集合身份，不将其当全局内容键，不为了共享而改写旧 UUID。

### 5.4 任务绑定的校验合同

第一版绑定必须同时满足：

1. 任务的允许源集合与快照声明的源集合完全相同且非空；来源别名可不同，内容摘要必须匹配。
2. recipe、分类版本、源码版本、条件、输入计划及模型可见元数据符合该实验预先选定的条件。
3. 快照已完成冻结校验，package、版本、support 和 provenance 引用闭合。
4. 原 case/generator_run_id 作为生成来历保存；消费任务使用自己的 task_key、adapter、任务文件、评分器及预算。新增绑定分支验证来源，不能简单删除旧代码的 case 匹配检查。
5. 绑定明确选择 whole_set/primary_batch 等范围模式；需要纯 Family 组件的消费者不能接受只有主批次标签的快照。

测试只给 T1 安装其绑定的 packages；仓库存在其他 Family 或快照，不意味着这些内容可被该任务读取。未来任何在线索引也必须先限定已绑定快照，再检索其中 Skill。

### 5.5 模型可见身份与共享资格

现有 adapter 把 case_id、lab_run_id、input_manifest 送入 metadata，extractor 又把 record.metadata放入提取提示。相同源文件并不自动意味着相同提示上下文。[前置审计 L231](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:231>)

作出以下决定：

- **B1-F 保留 legacy_prompt_metadata**，与修复版默认 Family 控制组一致，避免改提示后误称 Family 效果。
- 同字节旧快照可以被新绑定引用作机制验证，但必须保留“源自某 case”的来历；这不是新生成过程已经实现任务无关的证明。
- **正式跨任务共享的新生成库采用 source_scoped_prompt_metadata**：模型只见源题目/版本/结构、领域分类、Family和规则适用信息；case_id、task_key、评分信息、run路径与追踪ID保留在外部 provenance。移除的是提示中的任务身份，不是运行追踪信息。
- 这项元数据可见性改变记为独立的 N 因子，需显式策略版本与对照；它既不是已完成的字段传递修复，也不是“共享一个文件指针”本身。实现时继续使用现有生成入口。

因此，当前的严格快照绑定与未来的任务无关生成可以分阶段完成；不会为缓存命中而悄悄把不同的实际提示当成相同配方。

## 6. 部分重叠源集合：何时联合，何时复用

### 6.1 第一版的规则

对于 T1={A,B,C}、T2={A,C,E}，建立两个独立完整集合的配方和冻结快照：G(A,B,C)、G(A,C,E)。在同族、语境兼容的情况下，各自允许原生跨文档注册；A/C 的重复处理是目前为保留完整上下文和可归因性接受的成本。

若 T3 的允许集合与 T1 完全相同、生成条件符合绑定，则 T3 直接消费 T1 所指的指定冻结快照，无须再生成。只共享一部分文档、同属一个 Family、同名 Skill 或某条 support 只引用 A，均不足以复用完整库。

|情况|确定决策|
|---|---|
|源集合完全相同、配方相同、明确选择同一冻结实例|复用快照。|
|源集合相同但模型/代码/分类/顺序/提示元数据/条件不同|不能作为同条件缓存；保留不同 recipe/run/snapshot。|
|源集合部分重叠，尚无独立组件|分别完整生成，不从较大库剪裁。|
|某项 Skill 的 support 只指向共享文档，但来自更大混合运行|不能据 support 单独宣告可复用。|
|已经存在独立、闭合、条件兼容的组件快照|后续组装机制就绪后允许引用该组件；当前第一版不自动启用。|
|需要的例外或定义来自任务未允许的文件|不得为补全能力扩大来源；登记缺失并阻断该生成计划。|

**源暴露范围与支持证据是两件事。** support 表示输出声称的来源，不证明生成、检索和合并过程中只见过这些来源。默认把一次联合运行的全部输入视为其每个产物的保守暴露范围；未来组件暴露范围还要并入父组件、提示和已读 store 的传递来源。这防止共享系统引入未经允许的源材料，不等于证明模型输出必然正确。

### 6.2 后续只增加一种组件机制

复用单元选为**具有完整依赖范围的文档子集合**，不固定为“每份文档一个库”。组件与完整集合 bank 使用同一 recipe/run/snapshot 合同，不另建一套生成器。

例如 A 给出基础定义、C 给出例外，两者存在共同规则依赖，可先独立生成 K=G(A,C)。如果 B 与 E 分别是不同、独立的 Family，且没有未闭合的规则依赖，则：

|产物|输入|消费|
|---|---|---|
|共享组件 K|仅 A+C，空库生成，已冻结|T1、T2共同引用同一快照|
|组件 KB|仅 B及其允许依赖|仅T1|
|组件 KE|仅 E及其允许依赖|仅T2|
|组合 S1|K+KB，来源并集恰为{A,B,C}|绑定T1|
|组合 S2|K+KE，来源并集恰为{A,C,E}|绑定T2|

只有下面的条件全部成立才允许此复用：组件是在该范围内**独立生成**的；不存在未包含的定义/例外依赖；规则版本、角色和场景适用范围兼容；父快照和输入范围可追溯；组装后的文件与依赖引用通过校验。不能把联合 G(A,B,C) 中看起来属于 A+C 的部分事后命名为 K。

如果 B 对 A/C 的规则有重要例外，T1 应继续联合 G(A,B,C)，不能强行共享同一个 K。如果 T2 的 E 改变了 A 的解释，T2 也应单独联合。跨文档互补优先于缓存命中率；组件划分依据源规则关系，不依据任务得分。

组件复用得到的是 G(A,C)⊕G(B) 等组装结果，**不宣称它等价于 G(A,B,C)**。后续 C/D 对照验证组合能力与成本；该结果不能混入严格 B1-F。

### 6.3 组合冲突与污染的处理

组合快照记录有序成员 snapshot_id、全包文件清单、父来源并集、组装规则版本和依赖图。至少执行以下确定规则：

- 相同 skill_id、version、全包字节的重复只保留一份安装内容，保留全部来源链接。
- 相同 skill_id 但版本或字节不同，**拒绝组装**；不自动选最新、不最后写入覆盖、不现场改名或改UUID。
- 不同UUID但语义相似不自动合并；若存在规则冲突则在冻结前处理。第一版组合器只做确定性校验，不承担语义裁决。
- parent/child/depends_on/support引用必须闭合，不能复制孤立Skill或丢弃被引用的资源。
- 所有成员的暴露范围并集必须恰好符合该组合的声明源集合；任务绑定再核对其允许集合。
- 退化组件生成新快照。两个任务是否共同受到同一个组件退化，由实验绑定显式决定，不能原地修改共享clean快照。

原生跨文档合并只在生成单元内部发生；不同源集合的冻结产物不在共享目录里继续演化。需要跨组件的有源编排能力时，另建可追溯产物，不把整个全局库交给一次原生 merge。

## 7. 实验设计：R、F、S、N、M 各自回答一个问题

R 为已完成的元数据工程修复；F 为 Family 配置；S 为冻结产物的引用/共享；N 为模型可见元数据规范化；M 为多族分段及组件组织。正式报告必须标明使用了哪些因子，不能把组合改动统称“B1”。

### 7.1 当前最小对照

|组别|工程版本|Family|生成/共享|能得出的结论|
|---|---|---|---|---|
|B0-H|原历史版本|原默认族|原独立生成与冻结，完全保留|历史锚点。|
|B1-R0|修复版R1|原默认族|新空库、原case边界、原输入和legacy提示元数据|与B0-H是修复后的历史桥接，含重新生成及时间因素。|
|B1-F1|修复版R1|预登记的框架级Family|与B1-R0相同，仅分类配置及其派生profile不同|B1-F1−B1-R0用于研究配置Family的效果。|
|B1-Sref|与被引用快照一致|与被引用快照一致|消费同一快照；不重新生成|验证共享绑定、安装字节和成本归属；不宣称生成质量提升。|

首轮方案确定为：未来获准执行后，B0十任务各新增一次 R0 与一次 F1 生成；沿用原任务、源文件、窗口/ingest版本和各case参数，不“统一优化”其他配置。该首轮是成对定位试验，不报告由单次生成支持的显著性或稳定性结论。正式扩展重复次数与预算应在开跑前另行冻结；独立重复必须实际生成新run。

本轮仅设计这些组，不生成它们、不修改正式队列。35项零模型测试验证工程传递，不替代模型生成质量或下游效果实验。

**工程效果的可识别边界**：B1-R0与历史B0-H的差异不是纯R因果效应；要严格量化R，未来必须另行授权、以当时完整代码/参数执行新的旧行为控制，与R1同期配对。本设计不要求为了开展F而先重跑B0，也不把目前的源码原地切回旧版。

### 7.2 后续因子的独立对照

|因子|固定项|变化项|结论限制|
|---|---|---|---|
|S：共享绑定|同一snapshot、package字节、安装文件名/顺序、任务输入与阅读协议|不同任务引用同一冻结产物，或私有副本与共享引用的安装路径|优先零模型验字节与范围；下游随机性不代表库内容改变。|
|N：任务无关生成元数据|R1、Family方案、原始源、生成参数和库组织|legacy_prompt_metadata→source_scoped_prompt_metadata|提示上下文改变的效果单独记录，不能归到S或F。|
|M：多族分段/组件|R1、N策略、模型参数、任务允许源集合与预算口径|完整集合联合→视图/组件生成后组装|同时记录有效输入视图与生成粒度变化，作为组织机制整体评估，不称纯Family效应。|
|Domain重标注|其余因子固定|执行参数domain/domain_type等切换到语义目录|另立因子；当前仅目录登记不构成这一实验。|

Family修复后，B0每库仍只有一个主批次Family且从空库开始。R0/F1不会凭空产生库内多个Family的选择性分区；主要观察分类提示、编译身份和注册行为变化。只有M阶段的受控多族/多单元设置才能研究分族路由；即便如此，权限隔离仍由来源与快照合同实现。

### 7.3 数据、评测和统计口径

保留B0十任务及完整历史结果，不按成功/失败选择F族。B0生成模型、hashing embeddings、源文顺序、窗口/ingest既存修改与每case预算作为匹配基线；下游保持共同必读说明、模型、工具限制、预算、scorer及评分修订口径。既有原结果和后续rescore并存，主分析采用哪个scorer版本须在运行前固定，不能看过分数再选。[前置审计 L302](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:302>)

Family效果报告任务级配对结果，并同时列生成Skill数、安装字节、读取负担、来源覆盖、无依据规则、字段一致性、跨文档support与merge变化。不能为了让F1更好看而按Verifier答案挑Skill或设上限筛除失败条款。

S的全量测试对象必须来自真实共享集合：优先采用 soundfile 007/010/012/015/020 的完全相同四文档集合验证绑定；其他26个repo共享集合等其适配/准入完成后扩展。B0没有完全相同集合，不能用它报告共享收益。若该 soundfile 集合尚无合格冻结产物，先用合成 fixture 验证绑定接口；真实共享结果等后续获准生成后再报告。NeuroKit2的真实部分重叠关系用于后续M，但其索引/占位资料的证据充分性需定点检查。[前置审计 L66](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:66>)

共享同一快照或组件的任务存在共同生成误差。成本按唯一BuildRun计一次，并另报各任务消费成本；效果分析按共享快照/源组件簇标注相关性。未执行的169→86潜在生成单元归并只作为相同条件下的上界，不写成实测节省。

## 8. 最小实施方案及边界

### 8.1 下一轮必须实现的四个交付单元

以下是后续实施要求，本轮没有创建这些配置、清单或代码。

|优先级|必须实现的内容|最小落点与验收|
|---|---|---|
|P0-1 分类登记|sgb-family-v1目录；source_sha→主/次Family、scope、facet、审计证据；18个零源任务的显式状态。|新增B1专用登记文件，不改原tasks.jsonl；99个源各有一个主归属，两个明确混合文档被标记，ID唯一，映射完全覆盖既有有源任务。|
|P0-2 构建/冻结身份|recipe/run/snapshot三个身份、源集合和有序输入、配置/分类/代码快照、状态门。|扩展现有run/freeze清单；任一配方条件变化能形成不同recipe，冻结文件变更能被拒绝；重复试验不误命中缓存。|
|P0-3 只读绑定|TaskBinding验证源集合、快照、条件和包哈希，允许多个任务消费同一快照。|在pilot/freeze/install旁增加兼容分支；保留旧generator_run_id/case验证；不同或空源集合拒绝，完全相同快照安装字节相等。|
|P0-4 对照计划|明确B0-H、R0、F1、Sref及各自生成/评测身份，冻结输入和比较口径。|用计划校验断言R0/F1只有Family相关差异，Sref不新增生成；本阶段不修改主Domain执行参数、不做源清洗。|

实施顺序是 P0-1→P0-2→P0-3→P0-4 的零模型验收，再单独批准真实实验。已完成的传递修复不再重复开发；把现有35项检查作为工程基线记录。


### 8.2 代码落点：只扩展管理合同

以下落点沿用前置审计的接口分析，未在本轮实施。官方 AutoSkill4Doc 此阶段无需继续修改算法。

|位置|必须的最小调整|
|---|---|
|[src/degradation_lab/runner.py L59](<D:/AS/AutoSkill-main/degradation_failure_lab/src/degradation_lab/runner.py:59>) 的 resolve/prepare|准备新 B1 run 时记录源集合、有序计划、代码和外部 taxonomy 字节；加入 recipe/run 身份，继续每 run 空库。|
|[src/degradation_lab/adapter.py L159](<D:/AS/AutoSkill-main/degradation_failure_lab/src/degradation_lab/adapter.py:159>) 的 execute|F 阶段沿用参数透传和 legacy metadata；N 阶段再独立增加模型可见字段策略。|
|[schemas/case.schema.json L35](<D:/AS/AutoSkill-main/degradation_failure_lab/schemas/case.schema.json:35>)|F 可沿用已有 family_name override，taxonomy/profile 放 generation config；无需为了 F 扩大 case override。共享另加独立 binding/schema，兼容旧 case。|
|[downstream_eval/integration/skill_freeze.py L10](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_freeze.py:10>) 的 freeze_generation|新产物补齐 snapshot 身份、配方与来源指纹；绑定验证保留原生成身份和 lineage。旧冻结文件不补写。|
|[downstream_eval/integration/skill_install.py L17](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_install.py:17>) 的 canonical_packages/copy_packages|增加从已验证 snapshot 定位 canonical 包的分支，继续完整复制及哈希校验，不修改包内容。|
|[downstream_eval/sgb/pilot.py L19](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/pilot.py:19>) 的 binding/plan/prepare|解析 task→snapshot，核对允许源集合和条件；保留旧 task→generator 分支。|
|[downstream_eval/sgb/runner.py L23](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/runner.py:23>) 的 ExecutionConfig / trial_config|记录消费者 task 与 snapshot 身份，同时保留该快照的单一 generator_run_id；多成员组合留到 M 阶段。|


### 8.3 保持目录与入口简单

新增数据建议集中在实验室的B1命名空间，结构只作为实施设计：

    configs/sgb/b1/                 分类文件与实验计划
    data/manifests/sgb/b1/          源分类映射、bank索引、task绑定
    runs/gen/sgb/...                沿用现有生成入口和运行目录
    runs/eval/sgb/...               沿用独立任务评测目录

第一版允许沿用一个生成case承载run，TaskBinding将这个生成来历与消费任务解耦；不必立刻迁移目录或给每个抽象对象单建目录。旧run永不搬迁。以后需要任务无关生成单元时，仍走同一入口，显式增加bank主体身份；不能仅凭case改名就认为提示已经任务无关。

不立即创建全局可写Skill库、不更换registry/检索后端、不引入数据库服务、不重写canonical包，不建立替代源码目录或第二套运行入口。

### 8.4 必须后置的能力

|能力|进入实施的条件|当前处理|
|---|---|---|
|N：source_scoped提示元数据|P0完成；明确模型可见字段与外部追踪字段的分离策略和对照。|严格F实验继续legacy；新跨任务中性生成库投用前必须完成N。|
|SourceView与多Family路由|出现真实混合集合的精确路由需求，且源区段/定义/例外映射可验证。|mixed主批次标记；无可解释主族或跨族批次保持ROUTING_REQUIRED。|
|组件复用与组合冻结|来源范围、依赖、冲突与引用校验已实现。|部分重叠集合各自联合；不自动进行按文档缓存。|
|稳定family_id贯穿检索与可见树|有跨版本更名/重组需求，且迁移与对照方案明确。|冻结本分类版本的显示名；保留profile/name校验。|
|自动Family分类|人工源映射已作为独立评价基准，错误与默认回退可计量。|显式源映射，不加分类模型调用。|
|在线全库检索、自动语义去重、增量生成、自动清理|未来确有规模需求且来源隔离与版本合同已稳定。|不进入当前最小实现。|

这里“后置”表示不用它就能正确完成当前阶段，而不是默认由现有Anything2Skill自动提供。N与多族路由一旦被对应产品能力需要，就成为该能力上线前的门槛。

### 8.5 后续零模型验收清单

不重复泛化35项已通过测试；新增测试只验证新的管理合同：

- 完全相同源集合、条件与指定快照允许多任务绑定；部分重叠、超集、空集、错误条件均拒绝。
- 输入顺序、taxonomy字节、源码指纹、模型可见metadata策略变化不会误命中同配方。
- F配置要求family_id/name/profile一致；显式unit覆盖造成不一致时定位失败；默认控制组按其既定合同处理。
- 一个snapshot的全包字节被改动时拒绝安装；同recipe多run不会冒充独立重复缓存；绑定不随latest变化。
- 第一版跨Family批次会明确返回ROUTING_REQUIRED；primary_batch快照不能伪装成精确单族组件。
- Sref安装与原快照文件集合、内容、资源和链接一致；原生成case与消费task的身份都可追溯。

M阶段再增加SourceView覆盖、依赖闭合、同ID异内容拒绝和组合暴露范围验证。此处是验收规格，本轮没有运行新测试或真实任务。

## 9. 最终决策与仍需实验回答的问题

**现在先建立分类登记、生成配方/冻结身份和任务绑定合同；通过零模型验收、获准开展实验后，再运行独立的R0/F1对照。** 架构采用同允许源集合内联合生成、完全相同条件下共享冻结快照；Family保留框架级粒度。多族精确路由和部分重叠组件复用由同一快照合同逐步扩展，第一版不抢先实现。

需要新生成的是未来R0/F1处理组，以及N/M改变生成上下文或组织后的产物；单纯给现有合格冻结快照增加共享绑定，不需要重新生成。B0的源文件、case/config、生成run/resume、冻结Skill、eval结果、ledger和rescore记录全部保持历史身份。

架构正确性由来源、身份、冻结与安装测试验证；以下才是实验问题：配置Family是否改善覆盖和下游表现；粗主标签对混合文件的影响；任务身份规范化是否影响生成；组件组装是否保留联合生成的互补能力；原生顺序注册对输出的敏感性；实际共享规模下的成本与相关失误。结果可以修订分类和分组策略，但不得倒过来为某个失败任务专门造族。

本轮交付仅为中文设计报告与两份过程记录；未运行真实生成模型、下游Agent，未重构代码，也未修改B0产物。

## 附录 A. 全数据集 Family 目录 v1

下表由既有审计归并，不是对99份源文档重新初审。D编号链接回旧报告中已审阅的条目及源证据；主归属覆盖99份不同内容。次级两行只声明真实混合，未声称当前已有分段路由。

|Domain|Family ID|名称与知识范围|归属|既有审计文档条目|
|---|---|---|---|---|
|信息采集与文档处理|beautifulsoup|BeautifulSoup 对象树体系|主|[D001](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:327>)、[D002](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:335>)、[D003](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:343>)、[D004](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:351>)|
|信息采集与文档处理|scrapy-framework|Scrapy 框架规则|主|[D024](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:511>)、[D025](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:519>)、[D026](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:527>)、[D027](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:535>)、[D028](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:543>)、[D029](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:551>)、[D030](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:559>)、[D056](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:767>)|
|信息采集与文档处理|crawl4ai|Crawl4AI 工具链|主|[D040](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:639>)|
|信息采集与文档处理|docling|Docling 转换体系|主|[D044](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:671>)|
|信息采集与文档处理|pdfplumber|PDFPlumber 解析体系|主|[D052](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:735>)|
|信息采集与文档处理|pypdf2|PyPDF2 文档操作体系|主|[D054](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:751>)|
|信息采集与文档处理|scrapegraphai|ScrapeGraphAI 抽取流程|主|[D055](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:759>)|
|信息采集与文档处理|trafilatura|Trafilatura 提取体系|主|[D061](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:807>)|
|软件、类型系统与数据工程|pydantic-validation|Pydantic 验证与序列化|主|[D018](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:463>)、[D019](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:471>)、[D020](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:479>)、[D021](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:487>)|
|软件、类型系统与数据工程|eparse|Eparse 表格解析体系|主|[D045](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:679>)|
|软件、类型系统与数据工程|faker|Faker 数据提供器体系|主|[D047](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:695>)|
|软件、类型系统与数据工程|polydb|PolyDB API 体系|主|[D096](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1087>)|
|软件、类型系统与数据工程|yule-language|Yule 语言规范|主|[D097](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1095>)|
|软件、类型系统与数据工程|trading-engineering-policy|交易系统工程与部署约束|次级|[D096](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1087>)|
|音频与语音处理|librosa|Librosa 特征处理体系|主|[D005](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:359>)|
|音频与语音处理|soundfile|SoundFile 读写体系|主|[D031](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:567>)、[D032](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:575>)、[D033](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:583>)、[D034](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:591>)、[D035](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:599>)、[D036](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:607>)、[D037](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:615>)|
|音频与语音处理|coqui-tts|CoquiTTS 工具链|主|[D039](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:631>)|
|音频与语音处理|f5-tts|F5TTS 工具链|主|[D046](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:687>)|
|音频与语音处理|funasr|FunASR 文本与工具约定|主|[D048](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:703>)|
|音频与语音处理|kokoro|Kokoro 工具链|主|[D050](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:719>)|
|音频与语音处理|piper|Piper 工具链|主|[D053](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:743>)|
|音频与语音处理|speechbrain|SpeechBrain 评估工具约定|主|[D057](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:775>)|
|视觉与视频处理|moviepy|MoviePy 剪辑体系|主|[D006](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:367>)|
|视觉与视频处理|pillow|Pillow 图像处理体系|主|[D016](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:447>)、[D017](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:455>)|
|视觉与视频处理|scikit-image|scikit-image 图像分析体系|主|[D022](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:495>)、[D023](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:503>)|
|视觉与视频处理|animeganv3|AnimeGANv3 工具链|主|[D038](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:623>)|
|视觉与视频处理|deoldify|DeOldify 工具链|主|[D041](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:647>)|
|视觉与视频处理|descratch|DeScratch 工具链|主|[D042](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:655>)|
|视觉与视频处理|diffusers|Diffusers 工具链|主|[D043](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:663>)|
|视觉与视频处理|invisible-watermark|InvisibleWatermark 工具链|主|[D049](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:711>)|
|视觉与视频处理|stegano|Stegano 隐写工具体系|主|[D058](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:783>)|
|视觉与视频处理|style-transfer|StyleTransfer 配置体系|主|[D059](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:791>)|
|视觉与视频处理|super-resolution|SuperResolution 工具链|主|[D060](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:799>)|
|视觉与视频处理|transparent-background|TransparentBackground 工具链|主|[D062](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:815>)|
|视觉与视频处理|videopose3d|VideoPose3D 工具链|主|[D063](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:823>)|
|科学数据分析与形式系统|neurokit|NeuroKit 生理信号分析体系|主|[D007](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:375>)、[D008](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:383>)、[D009](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:391>)、[D010](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:399>)、[D011](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:407>)、[D012](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:415>)、[D013](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:423>)、[D014](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:431>)、[D015](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:439>)、[D051](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:727>)|
|科学数据分析与形式系统|experimental-analysis-contract|实验数值分析合同|主|[D079](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:951>)|
|科学数据分析与形式系统|physical-units-analysis|物理数据与单位解释合同|主|[D081](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:967>)|
|科学数据分析与形式系统|symmetric-ternary-logic|对称三值逻辑体系|主|[D095](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1079>)|
|组织运营与业务流程|literature-festival|文学节治理与角色工作流|主|[D064](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:831>)、[D093](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1063>)|
|组织运营与业务流程|aurelia-requirements|Aurelia 航空需求规范化|主|[D065](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:839>)|
|组织运营与业务流程|restaurant-notification|餐饮顾客状态通知流程|主|[D074](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:911>)|
|组织运营与业务流程|brand-feedback|品牌声誉反馈学习工作流|主|[D080](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:959>)|
|组织运营与业务流程|sku-review-workflow|SKU 评论归因工作流|主|[D086](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1007>)|
|组织运营与业务流程|weather-incident-archive|工作场所天气事件归档|主|[D087](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1015>)|
|组织运营与业务流程|warehouse-placement|仓储放置安全编排|主|[D089](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1031>)|
|组织运营与业务流程|boardgame-cafe-service|桌游咖啡店服务规范|次级|[D082](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:975>)|
|人文知识与内容生产|podcast-ethics|播客编辑伦理工作流|主|[D066](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:847>)|
|人文知识与内容生产|yoruba-history|约鲁巴与 Oyo 历史材料|主|[D068](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:863>)|
|人文知识与内容生产|kant-aesthetics|康德审美判断材料|主|[D069](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:871>)|
|人文知识与内容生产|literary-reading|文学批评阅读材料|主|[D085](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:999>)|
|人文知识与内容生产|theatre-curation|后现代戏剧策展工作流|主|[D088](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1023>)|
|法律材料与服务流程|divorce-intake|离婚咨询信息采集流程|主|[D070](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:879>)|
|法律材料与服务流程|east-palestine-case|East Palestine 诉讼材料|主|[D071](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:887>)|
|营养与膳食|nutrition-assessment|营养评估与配方分析|主|[D067](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:855>)|
|营养与膳食|vegan-lowcarb-recipes|纯素低碳食谱改写规范|主|[D072](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:895>)|
|生态与环境风险|sawcs-monitoring|SAWCS 监测与适应性管理|主|[D076](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:927>)|
|生态与环境风险|disaster-risk-review|灾害概率风险解释与审查|主|[D077](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:935>)|
|体育数据、裁判与场馆|nuggets-statistics|NBA Nuggets 统计材料|主|[D073](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:903>)|
|体育数据、裁判与场馆|airsoft-safety|Airsoft 活动安全规则|主|[D075](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:919>)|
|体育数据、裁判与场馆|rowing-feedback|行艇遥测反馈学习工作流|主|[D078](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:943>)|
|体育数据、裁判与场馆|powerlifting-officiating|力量举裁判规则与角色|主|[D090](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1039>)、[D091](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1047>)|
|体育数据、裁判与场馆|climbing-wall-scheduling|攀岩墙排程规则|主|[D094](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1071>)|
|规则游戏与封闭仿真|sanctuary-rules|Sanctuary 游戏规则|主|[D082](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:975>)|
|规则游戏与封闭仿真|afn-simulation|AFN 物流仿真规则|主|[D083](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:983>)|
|设备操作与维护|shark-vacuum|Shark 吸尘器操作维护|主|[D084](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:991>)|
|设备操作与维护|cloudlab-manuals|CLOUDLAB 产品手册体系|主|[D098](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1103>)|
|教育评估与质量控制|ielts-report-quality|IELTS 练习报告质检|主|[D092](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1055>)|
|教育评估与质量控制|school-lab-quality|学校实验手册质量门|主|[D099](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1111>)|

粒度上的保留项：D098 的多型号手册先归同一产品手册 Family，并不证明不同型号规则可以合并；D096 的 API/平台约束以主次归属登记，精确区段边界仍待后续定点确认。两者的分类不确定性影响未来 M 路由，不改变本轮按完整允许源集合隔离的决定。

附加规则：文学节的作者联络/物流、力量举的中央/边裁、CLOUDLAB不同产品型号保留各自适用范围；没有证据证明规则可互换时不能合并Skill。experimental-analysis-contract与physical-units-analysis是两个明确材料合同，不虚构源中未给出的物理定律。短README与autodoc片段的Family登记不等于功能实现完整。

## 附录 B. 依据与当前工程指纹

|依据|使用方式|
|---|---|
|[前置审计 L1](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md:1>)|复用文档计数、源关系、原始知识审阅、官方行为和本地接口结论；不重做初审。|
|[修复记录 L1](<D:/AS/analyize/ONT/2026-10-28_SkillDraft修复记录.md:1>)|确认已完成原地修复与35项零模型测试；本轮不把修复前缺口继续描述为现状。|
|[stages/extractor.py L1081](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:1081>)|本轮只读确认三字段继承和显式unit覆盖优先级。|
|[store/versioning.py L2909](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py:2909>)|本轮只读确认首次reconcile之前补齐默认Family字段。|
|[store/retrieval.py L405](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/retrieval.py:405>)|确认当前过滤仍按profile/name且仅双方非空时排除。|

|输入/只读核对对象|本轮核对 SHA256|
|---|---|
|[2026-10-28_B1设计前置审计.md](<D:/AS/AutoSkill-main/degradation_failure_lab/results/sgb/audits/2026-10-28_B1设计前置审计.md>)|5e4a606f779b8ae35c1a380632baf82b4f85b925adca43c6a21ad0c4b090014d|
|[2026-10-28_SkillDraft修复记录.md](<D:/AS/analyize/ONT/2026-10-28_SkillDraft修复记录.md>)|abdc82c48eef8de69996a8d584ba625f09a30bfadbd891feaec8fc7f2b0d84c5|
|[extractor.py](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py>)|672327baac37a6bf74e516cc6c5cd30a5a4de476126e097bd35d5764aa0c958a|
|[versioning.py](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/versioning.py>)|cc5e1fdd47bd02280470bd971a7fb32e9208fd72534ca0d5628b59ee4b0909cf|
|[retrieval.py](<D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/store/retrieval.py>)|3383958ec8ceb263e36a5c09a804b9aebd31578c37ccb805479780d277fb55ff|

过程记录见 [架构决策台账](<D:/ASdoc/2026-10-28_B1长期架构决策/架构决策台账.md>)、[分类覆盖校验](<D:/ASdoc/2026-10-28_B1长期架构决策/分类覆盖校验.md>)。本报告中的目录、字段和状态是确定的设计规格，尚未成为运行中的程序能力。
