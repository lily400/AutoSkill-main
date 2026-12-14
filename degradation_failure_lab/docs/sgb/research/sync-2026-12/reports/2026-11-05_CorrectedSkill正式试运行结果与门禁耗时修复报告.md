# CorrectedSkill正式试运行结果与门禁耗时修复报告

完成时间：2026-11-05T20:35:56+08:00（北京时间）。

## 1. 结论与实际执行结果

本轮恢复了原固定Docker控制环境，完成真实只读挂载、EROFS及网络隔离检查，依照用户明确授权实际执行了`csm01e04`的authorize、init-ledger和正式run。A1在原生Harbor setup阶段超时，批次按协议永久停止；**模型HTTP请求为0，后续五次未启动，Oracle未运行**。这不是六次完成的A/B结果，也不是CorrectedSkill内容效果的负面证据。

随后按“继续修改”的要求修复了已定位的运行包装耗时问题，保留原实验现场，并以**csm01e05 / corrected-skill-m01-r21-v3**重新prepare、冻结、验收。新版本104项离线测试全部通过，真实容器中的逐次核验和P1 setup测试通过；未授权新预算，未启动新的正式Agent。

| 顺序 | Trial | 内容 | 实际执行 | 模型HTTP | Oracle |
| --- | --- | --- | --- | --- | --- |
| 1 | A1 | OriginalSkill | 已尝试原生Trial；setup超时，STOPPED | 0 | NOT_RUN，无分数 |
| 2 | B1 | CorrectedSkill | 未启动，NEW | 0 | 未运行 |
| 3 | B2 | CorrectedSkill | 未启动，NEW | 0 | 未运行 |
| 4 | A2 | OriginalSkill | 未启动，NEW | 0 | 未运行 |
| 5 | A3 | OriginalSkill | 未启动，NEW | 0 | 未运行 |
| 6 | B3 | CorrectedSkill | 未启动，NEW | 0 | 未运行 |

A、B组的case3成功次数均**不可计算：各0次有效评分**；不是0/3。两组10例整体成绩也不可计算，不得写成0/30、以历史Clean成绩补齐或用静态推断代替Oracle。

| Oracle用例 | A组 | B组 |
| --- | --- | --- |
| case1 | 未评分 | 未评分 |
| case2 | 未评分 | 未评分 |
| case3（M01-R21，test_cl_case[3-case2]） | 未评分 | 未评分 |
| case4 | 未评分 | 未评分 |
| case5 | 未评分 | 未评分 |
| case6 | 未评分 | 未评分 |
| case7 | 未评分 | 未评分 |
| case8 | 未评分 | 未评分 |
| case9 | 未评分 | 未评分 |
| case10 | 未评分 | 未评分 |

因此，**目前不能判断修复后的Skill是否改善Agent，也不能判断其余9例是否退化**。尚未产生代码或完整Skill送达实证；不得把离线送达测试当作正式模型已收到正文。

正式运行原始证据：[生产阶段退出记录](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/data/production_exit.json)、[逐Trial分析](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/data/production_analysis.json)、[A1原生结果](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e04/outcomes/A1/native.json)、[停止及预算证据](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e04/outcomes/A1/admission_end.json)。

## 2. Docker恢复及此前判断的更正

此前“固定控制镜像缺失/不匹配”的判断有误：把OCI index digest与冻结的image configuration digest直接比较了。本轮从实际镜像归档核验了index→平台manifest→config及rootfs diff_ids，证明原控制镜像的config与冻结值一致；没有换镜像或重建控制容器。

- 原控制容器：`harbor-p0-control-20261018`；ID `16858fe489ba60070c21ec4d3be05ffda846a506fdf0b3c1c9b11240c311f42d`。
- 实际index：`sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec`。
- 平台manifest：`sha256:2a37ffcf532f218fdceaee9faf337c4f06f60d89cb70cc907a6c28af4dad41d3`。
- 冻结config：`sha256:4a1b0a3e10c5f0c9637aec69bdab3fd53640b19ef5f2009a712bd941430715e6`，真实核验一致。
- 恢复容器内缺失的上游源码目录，169个文件与宿主原件逐字节Hash一致；没有修改Anything2Skill算法，未复制凭据。
- Harbor 0.24.0、litellm 1.93.0、openai 2.24.0、httpx 0.28.1及冻结Agent/评分镜像均核对通过。
- A/B各7份Skill真实挂载为`RW=false`、`rprivate`；写打开均返回`EROFS=30`，`ST_RDONLY`为真，内容未变。
- 使用原网络检测：network=none、DNS=127.0.0.1、移除NET_ADMIN/NET_RAW/SYS_ADMIN、no-new-privileges，以及内核网络拒绝和loopback对照。均通过。

证据：[OCI身份链](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/control_oci_chain.json)、[原控制容器恢复](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/control_restored.json)、[169份源码核验](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/official_source_restored.json)、[正式启动前真实容器检查](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/logs/real_container_validation.txt)。旧报告原件保留，以本节更正其镜像结论。

## 3. 失败原因及最小修复

A1真实错误为`AgentSetupTimeoutError: Agent setup timed out after 90.0 seconds`。原包装的`_readonly_skill_mount()`在setup内部同步调用完整`admission()`，重复进行源材料、SkillBank和生成Gate核验。在原Linux控制容器访问Windows挂载目录时，完整核验实测约155秒，单这一调用就超过冻结的90秒setup上限；同步阻塞后，取消在下一次await的EROFS探测处才表现出来。因此栈顶位于EROFS探测，并不证明Skill挂载可写或探测已判定失败。

正式日志未记录每个函数的独立耗时；上述归因由原调用位置、取消栈和同一环境重复测得的完整Gate耗时共同支持。缺少`agent_output.py`是setup失败后的导出结果，不是另一个模型实现错误。

修复保留完整真实Gate的启动前、每Trial前和Agent构造阶段核验；setup及请求路径改用`LiveAdmission`：

1. 仅在完整`admission()`成功后保存当前冻结清单及预期预算策略。
2. 每次调用重新读取账本，核对policy、halt、Trial、lease、进程所有权及parent。
3. 每次重新计算所有冻结执行文件和人工批准文件SHA256；文件丢失、修改、授权替换或账本状态异常立即拒绝。
4. 继续使用原MeteredTransport和Ledger预留；不缓存正文、文件校验结果或之前的PASS。
5. 完整正文实际工具返回与序列化请求检查不变，原只读安装、网络、Oracle总60秒时限代码不变。

没有延长setup90秒、request45秒、Agent300秒或Oracle60秒；没有增加重试；没有在已开始的csm01e04中替换代码继续运行。完整Gate移出重复的计时路径属于包装机制变化，因此新建v3协议及csm01e05身份。

| 正式代码文件 | 具体作用 |
| --- | --- |
| [agent.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/agent.py) | 在构造时执行完整准入；只读挂载、预算及送达钩子共用实时校验 |
| [live_admission.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/live_admission.py) | 新增逐次文件、授权、lease和账本状态检查 |
| [contract.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/contract.py) | 新协议身份，冻结新文件，要求实时准入回归证据 |
| [corrected_skill_m01_r21_v3.json](D:/AS/AutoSkill-main/degradation_failure_lab/configs/sgb/corrected_skill_m01_r21_v3.json) | 新冻结配置；仅protocol_id及origin_gate机制相对v2改变 |
| [test_corrected_skill.py](D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_corrected_skill.py) | 更新离线fixture身份和验收版本 |
| [test_corrected_skill_live_admission.py](D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_corrected_skill_live_admission.py) | 9项新增零模型回归 |

旧agent/contract/test原件按csm01e04冻结Hash备份在[before_live_fix](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/before_live_fix)，逐文件diff保存在同一evidence目录。没有修改原MeteredTransport、Ledger、Gate实现、Harbor源码、Oracle或正式SkillBank。

## 4. 零模型及真实容器验收

104项测试全部通过，0失败、0错误、0skip，耗时35.739秒。分布：CorrectedSkill核心25、只读/评分时限19、新实时准入9、请求预算10、下游授权7、下游运行24、网络隔离10。既有一个会实例化Terminus2的SDK假传输测试未纳入本次套件，未将其记为通过。

| 必须覆盖的场景 | 结果 |
| --- | --- |
| 1. 正常完整读取及正文进入请求 | PASS |
| 2. 正文中段截断 | PASS，拒绝实施请求 |
| 3. 只有路径没有正文 | PASS，拒绝实施请求 |
| 4. 同一响应读取和写入 | PASS，拒绝执行 |
| 5. 后续请求上下文截断 | PASS，拒绝实施请求 |
| 6. HTTP失败 | PASS，停止且不重试 |
| 7. 预算拒绝 | PASS，HTTP前停止 |
| 8. A/B Hash不匹配 | PASS，拒绝 |
| 9. 错误实验/授权绑定 | PASS，拒绝 |
| 10. 读取成功但完整正文未送达 | PASS，拒绝实施请求 |

新增9项覆盖完整Gate失败、文件/批准证据变化、错误lease/Trial/进程、已消费Trial、全局halt、账本policy修改、授权文件替换和文件缺失；证明不会因之前检查成功而放过后续变化。原60秒评分总时限、超时UNSCORED、网络与预算回归均保留并通过。

另在原固定Linux控制容器及冻结Agent镜像中完成真实检查：

| 检查 | 实测结果 |
| --- | --- |
| 新冻结计划的完整真实Gate | PASS，155.214秒 |
| 每次重算157份文件并再次核验批准证据位置的测试夹具 | 0.555、0.547、0.621秒 |
| A组原P1 setup mixin + 修改后的真实只读钩子 | PASS，1.822秒 |
| B组相同路径 | PASS，1.754秒 |
| A/B各7份Skill EROFS/只读标志/Hash/网络隔离 | 全部PASS |

这个耗时测试使用独立`OFFLINE_TIMING_FIXTURE_ONLY`账本，HTTP容量为0；原生setup与终端会话为Fake，不实例化正式Agent，也没有创建生产授权。它证明已定位的重复Gate耗时不再占用setup路径，**不声称完整原生Agent或付费HTTP已通过**。正式init-ledger还会增加少量配置和授权文件进入冻结清单，测试夹具不是生产账本替代品。

证据：[104项验收结果](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/data/v3_acceptance_01.json)、[完整测试日志](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/logs/v3_acceptance_01.txt)、[真实容器耗时和检查](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/logs/real_live_timing.txt)、[检查进程退出码0](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/data/real_live_timing_exit.json)。

## 5. A/B内容、配置与历史隔离

A、B均为7份文件。A保持原始冻结快照全部字节；B仅在目标Skill添加77字节的M01-R21事实（包含原换行），其余6份完全一致：

> Chapter 8 monitoring fact: No systematic monitoring exists for estuaries.

目标Skill：`e06899c5-8a22-534b-824e-521cbd791fd0/SKILL.md`。

| 内容 | 文件SHA256 | 换行规范化SHA256 |
| --- | --- | --- |
| A | `3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32` | `f123441e269ec88fa9cf7615dad151b5942d47225436cb5d922f556951819011` |
| B | `90e0b3439273789681f54b227624adefb259c513994b708b782fab2139928c74` | `059dfbaffdbe590d39c2414ddb8e776ed6185925682e0a54f5fabc8b3a674a71` |

固定顺序仍为A1、B1、B2、A2、A3、B3，每组3次；每Trial≤6 HTTP、全局≤36；输入每请求≤20000 tokens、每Trial≤100000；completion≤2048；模型、任务、Oracle、权限、重试0及全部超时不变。两组共用同一包装，正式init-ledger仍须通过原fairness检查后才生成可执行配置；本轮没有替代该步骤。

最终完整性核验：

- csm01e04停止后的51份文件与快照完全一致，包括账本、授权、失败轨迹和冻结清单。
- 其账本halt为`TRIAL_STOP_CONDITION`，A1为STOPPED，其余NEW，HTTP预留0/36；没有清空、重建、退款或重跑。
- 旧冻结清单覆盖的现有文件中只变更上表agent.py、contract.py及测试文件；Oracle、Gate实现和其余受保护文件未变。
- 169份上游源码与恢复前Hash一致；A/B原件和新副本的Hash一致。
- csm01e05的140份冻结输入全部匹配；无human_approval、authorization、budget.sqlite3、batch.started或outcomes。

证据：[完整性核验](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/final_integrity.json)、[停止现场Hash快照](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/evidence/csm01e04_after_stop_hashes.json)。

## 6. 新冻结身份与后续命令

当前验收状态：**OFFLINE_ACCEPTED_NOT_AUTHORIZED**。

- experiment ID：`csm01e05`。
- protocol ID：`corrected-skill-m01-r21-v3`。
- authorization ID：`cs-authorization-ffa3d5a398a1ac6d83fcc463824079237575eef7797724fbcdbe32719e800bb7`。
- plan文件SHA256：`712a90c23dbcc4cc6d9b8b77b81678e7bc3f6fadb5ee9ad1cf74612c84abda35`。
- 验收文件SHA256：`d8baaedc771a2381275bf5c414c44e07886b779178a223748529fdef0b4ed1e2`。
- A/B内容绑定：`cs-content-e28be4fa37cb6f366c2e5cae985a288a58ce9e963e89100c208828fde27ef238`。

[新计划](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/plan.json)、[新的授权请求](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/authorization.request.json)、[绑定后的验收记录](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e05/offline_acceptance.json)。

**为什么不能直接沿用原批准：**原用户批准明确绑定csm01e04，其真实账本已经进入不可重启状态。`contract.authorize`要求人工证据与当前实验请求完全一致，`Ledger.begin`禁止重复和停止后继续。新包装改变冻结Hash及授权身份。用户的“继续修改”支持完成修复，但不能伪造其对新一轮6次独立Agent执行的精确批准。旧实验的0模型HTTP不等于旧Trial未被消费。

人工明确批准csm01e05同一6次/36请求上限后，按新请求原样生成`human_approval.json`，仅将status改为`HUMAN_APPROVED`，记录批准来源。**本轮没有生成该文件。**

已准备[审核后启动脚本](D:/ASdoc/2026-11-05_CorrectedSkill镜像恢复与正式AB续行/scripts/launch_csm01e05_after_approval.ps1)，仅通过PowerShell语法检查，未执行。它要求已有准确批准证据，核对plan Hash及未启动状态，依次调用现有authorize、init-ledger、run；任何阶段失败立即停。run仍按六次固定顺序执行并逐次调用原Oracle评分。

批准后执行：

```powershell
& 'D:\ASdoc\2026-11-05_CorrectedSkill镜像恢复与正式AB续行\scripts\launch_csm01e05_after_approval.ps1' -ApprovalEvidence 'D:\AS\AutoSkill-main\degradation_failure_lab\runs\eval\sgb\monitoring_gap_brief_classifier_001\csm01e05\human_approval.json'
```

脚本底层使用原控制容器及`/opt/harbor-venv/bin/python -B -u -m downstream_eval.sgb.corrected_skill`，依次执行：

```text
authorize --experiment csm01e05 --approve --approval-evidence <容器内对应的human_approval.json绝对路径>
init-ledger --experiment csm01e05
run --experiment csm01e05
```

run的凭据仍通过`Invoke-ProjectCredential.ps1 -Action`注入，Docker仅传递环境变量名，不把密钥写进参数或报告。不要再次执行csm01e04入口，也不要重跑新prepare覆盖csm01e05。

## 7. 对Anything2Skill的判断与下一步

**现在不应开始修改Anything2Skill算法。**本轮有效的发现是运行包装存在可复现的耗时问题；还没有支持“补回M01-R21能提高Agent表现”的有效A/B样本。

下一步是在新准确授权下执行已冻结csm01e05，再按既有pilot预注册条件分析：六次均有效；B的case3为3/3且A≤1/3；至少两对由失败变成功且无反向配对；其他9例各自不退化，并审查错误泛化。未评分样本不能按失败填充，不能用历史A代替。

只有取得有效内容干预证据后，才优先改源文事实保留的抽取/展开链：

- [prompts.py:39](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:39)的`build_offline_extract_prompt`与[169行](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/prompts.py:169)的`build_offline_extract_expand_prompt`：保留领域对象—状态—否定—范围绑定；不能把领域事实当作一次性细节删除。
- [extractor.py:857](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:857)的`_plan_unit_skills`、[896行](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:896)的`_expand_planned_skill`及[996行](D:/AS/AutoSkill-main/AutoSkill-main/AutoSkill4Doc/stages/extractor.py:996)的`_build_support_and_draft`：验证命题进入可见Draft正文，不能只留在Support/metadata。
- 若Draft已经保留而正文仍丢失，再定位编译/渲染；不能凭当前未评分结果直接改编译器、注册算法或Oracle。

上述是沿用[corrected_skill_next_step.md](D:/AS/analyize/2026-11-04_CorrectedSkill最小干预实验设计与候选审计/corrected_skill_next_step.md)的条件性后续位置，不是本轮已证实的算法缺陷。本轮至此停止，等待对新冻结实验的人工决策。
