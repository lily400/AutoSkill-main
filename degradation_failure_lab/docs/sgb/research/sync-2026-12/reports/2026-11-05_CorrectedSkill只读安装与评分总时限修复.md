# CorrectedSkill只读安装与评分总时限修复及最终离线验收报告

生成时间：2026-11-05T18:40:06+08:00（北京时间）。

## 1. 最终验收状态

**`PASS_OFFLINE_AWAITING_HUMAN_AUTHORIZATION`：两项代码阻断已修复，95项零模型与回归测试全部通过，新实验csm01e04完成prepare、冻结与本次验收登记。正式实验未启动。**

付费模型调用0，正式Agent执行0，真实Harbor/Oracle评分0；未创建生产授权、预算账本或批次启动标记。

**真实Docker链路尚未验证。** 本轮只读查询Docker版本失败，`dockerDesktopLinuxEngine`命名管道不存在。未启动Docker Desktop、控制容器、Agent或评分容器。因此离线PASS不等于现场容器PASS。正式入口仍须在首个模型请求前通过真实镜像、网络、mount及内核只读检查，失败即停止。

本轮依据上一份运行包装报告的两个阻断继续修复，保持原五份报告确定的候选、M01-R21修复内容、3+3设计与预注册判据。未改Anything2Skill生成算法、A/B Skill正文、正式SkillBank、冻结快照、任务Oracle和历史结果。

上一份报告：[CorrectedSkill_AB运行包装实现与零模型验收报告.md](D:/AS/analyize/2026-11-05_CorrectedSkill运行包装与零模型验收/CorrectedSkill_AB运行包装实现与零模型验收报告.md)。

## 2. 方法与全部代码变更

保存1374个文件的基线SHA256及必要源码副本后，实施独立包装，以Fake环境、Fake时钟/子进程、Mock transport及原预算/Gate回归测试验收。未跳过真实Gate，未扩大旧实验的挂载权限，未伪造生产授权。

| 文件 | 类型 | 作用 |
|---|---|---|
| [downstream_eval/integration/p1_observer.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/p1_observer.py) | 修改 | setup接入可选只读准入；默认hook为None，旧流程仍使用原日志挂载allowlist。 |
| [downstream_eval/sgb/corrected_skill/agent.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/agent.py) | 修改 | 仅CorrectedSkill返回经真实admission验证的staged目录，并固定Skill发现路径。 |
| [downstream_eval/sgb/corrected_skill/contract.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/contract.py) | 修改 | v2机制、配置冻结、公平性比较、Linux初始化限制与新验收绑定。 |
| [downstream_eval/sgb/corrected_skill/runtime.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/runtime.py) | 修改 | 接入60秒监督器，保存UNSCORED/null结果，以infra_ok=False停止后续Trial。 |
| [tests/test_corrected_skill.py](D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_corrected_skill.py) | 修改 | 25项原测试适配新身份与只读配置，保留完整送达和无授权拒绝测试。 |
| [downstream_eval/integration/mount_admission.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/mount_admission.py) | 新增 | 精确bind来源/权限准入，内核EROFS探针，不修改文件内容。 |
| [downstream_eval/sgb/corrected_skill/readonly.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/readonly.py) | 新增 | 生成只读Compose overlay；关闭原生上传，保留发现与生命周期。 |
| [downstream_eval/sgb/corrected_skill/scoring_deadline.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/scoring_deadline.py) | 新增 | 总截止点、子进程监督、超时UNSCORED及限定范围的清理。 |
| [downstream_eval/sgb/corrected_skill/scoring_worker.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/scoring_worker.py) | 新增 | 独立Linux子进程调用原评分适配器，只追加专属容器标签。 |
| [configs/sgb/corrected_skill_m01_r21_v2.json](D:/AS/AutoSkill-main/degradation_failure_lab/configs/sgb/corrected_skill_m01_r21_v2.json) | 新增 | 新增机制声明与协议ID；v1原文件不变。 |
| [tests/test_corrected_skill_runtime.py](D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_corrected_skill_runtime.py) | 新增 | 新增19项只读、时限、清理隔离与原评分委托测试。 |

逐行差异：[source_diff.patch](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/evidence/source_diff.patch)；源码Hash及函数行号：[final_audit.json](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/data/final_audit.json)。

## 3. 真正只读的Skill安装

每组将本实验staged内容副本bind到`/harbor/skills`，要求`read_only=true`、`propagation=rprivate`、`create_host_path=false`。A/B使用同一安装机制与权限。

Harbor原上传会先empty_dirs再upload_dir，与只读挂载冲突。本包装设置`agent.skills=[]`，让固定版本Harbor的原`_upload_injected_skills`正常返回；通过`agent.kwargs.skills_dir=/harbor/skills`保留原生发现。未改Harbor源码，保留Trial创建、健康检查、setup、run、停止与日志流程。

overlay追加在原`network-none.yaml`之后，网络none、DNS约束、NET_ADMIN/NET_RAW/SYS_ADMIN drop、no-new-privileges、无Docker socket/Oracle/答案目录和镜像ID检查均保留。

首个模型请求前，实际Docker inspect必须显示恰好一个目标mount：来源等于经授权staged绝对路径、Type=bind、RW=false、传播private/rprivate。缺失、重复、错源、可写、额外子挂载或其他主机路径全部拒绝。旧实验默认hook=None，不获得此挂载特例。

随后对全部7个文件执行`os.open(path, os.O_WRONLY)`：无O_TRUNC、无write、无创建/删除，即使错误可写也不会修改正文。必须同时满足`ST_RDONLY=true`及所有写打开返回`EROFS=30`。EACCES不算只读证明；stderr、非零退出、缺文件或其他errno均拒绝。

remote_hashes、Skill索引/元数据核验及原ExposureGuard继续有效：只读挂载防止正文被Agent改写；完整工具结果、正文Hash及后续实际请求payload校验保证正文完整送达，摘要不能替代。

关键源码：[downstream_eval/sgb/corrected_skill/readonly.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/readonly.py:17)、[downstream_eval/integration/mount_admission.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/mount_admission.py:9)、[downstream_eval/integration/mount_admission.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/mount_admission.py:25)、[downstream_eval/integration/p1_observer.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/p1_observer.py:173)。

## 4. Oracle统一60秒总时限

监督器在输出目录创建与子进程启动前记录唯一monotonic截止点。worker启动、原容器准备、网络检查、全部候选观察、Oracle评分、结果接收均消耗同一60秒额度，等待使用`deadline-now`，不会每个阶段重置为60秒。原单例10秒和pytest 30秒只作为内层上限。

worker仍调用原`json_task.for_task(...).grade_export`。原候选/评分分离、Oracle字节、10条用例、网络与安全参数不变，仅给create追加专属随机标签用于清理。

超时或迟到成功结果必须记为：

```json
{"status":"UNSCORED","infra_ok":false,"task_success":null,
 "task_result":null,"failure_category":"verifier_total_timeout"}
```

父进程终止worker进程组，清理仅限本worker标签查出的容器ID；校验ID格式后删除并复查。清理失败/未知也记为UNSCORED。正常Oracle断言失败且基础设施完整时仍为SCORED、task_success=false，不混成未评分。

最终状态写入`deadline_result.json`和外层`score.json`，原worker结果另存；`admission_end.json`及Ledger接收infra_ok=False后停止批次，不自动重试或补跑。

**时限与回收边界：**正常清理跨过60秒也拒绝评分。到期后的强制终止/紧急回收不延长评分资格，但函数可能继续有限回收等待：worker wait最多5秒，Docker查询/移除/复查分别最多3/5/3秒，单独记录cleanup_elapsed_sec。这里保证的是包含准备、观察和评分的60秒有效窗口，不宣称整个函数硬实时在60.000秒内返回。

关键源码：[downstream_eval/sgb/corrected_skill/scoring_deadline.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/scoring_deadline.py:41)、[downstream_eval/sgb/corrected_skill/scoring_worker.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/scoring_worker.py:22)、[downstream_eval/sgb/corrected_skill/runtime.py](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/corrected_skill/runtime.py:27)。

## 5. 零模型与回归结果

| 模块 | 通过数 | 验证范围 |
|---|---:|---|
| test_corrected_skill | 25 | 完整送达、内容/授权绑定、每Trial预算、公平配置 |
| test_corrected_skill_runtime | 19 | 本轮只读和60秒监督器 |
| test_request_budget | 10 | 原metered transport、未知扣账、不可重置/转移 |
| test_sgb_downstream_authorization | 7 | 真实准备及独立授权门禁 |
| test_sgb_runner | 24 | 原下游配置、导出、评分与异常停止 |
| test_network_isolation | 10 | 原网络准入与setup顺序 |

**95/95通过，失败0、错误0、跳过0**，耗时29.787秒；完成时间：2026-11-05T18:22:41.053000+08:00。原`test_actual_agent_SDK_path_uses_metered_client_with_fake_transport`会实例化Terminus-2，按本轮禁止正式Agent要求未纳入95项；未拿旧测试结果替代。

新增7项只读测试覆盖正确/错误挂载、旧allowlist不变、EROFS要求、探针失败/不完整、原生空上传与发现、overlay篡改、网络门禁和setup顺序。新增12项评分测试覆盖共用总额度、启动耗时计入、迟到成功拒绝、回收跨期、清理失败、worker错误/单例超时、正常断言失败、缺导出/错误额度、限定标签清理、非法ID拒绝、安全参数保持及委托原适配器。

前轮十项必测重新执行通过：正常完整读取、中段截断、仅路径、读写同响应、后续上下文截断、HTTP失败、预算拒绝、A/B Hash错配、错误实验/授权绑定、读取成功但正文未送达。所有异常仍阻断实现请求。

逐项日志：[acceptance_01.txt](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/logs/acceptance_01.txt)；本轮机器验收：[offline_acceptance.json](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e04/offline_acceptance.json)；执行脚本：[run_acceptance.py](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/scripts/run_acceptance.py)。脚本使用排他创建保护历史，不可在原输出路径直接覆盖复跑；复验须另建过程目录。

## 6. 新身份、配置冻结与A/B内容

csm01e04已重新prepare并登记本次验收，不复用csm01e03旧授权/验收。138个冻结输入Hash全部通过，测试前后未变化。prepare仅生成plan、staged副本、待批准请求与六条NOT_RUN记录。

目前冻结协议、模型、预算、任务/镜像、内容与配置构造源码；完整六路配置已在OFFLINE_PREVIEW fixture中构造比较通过。生产Linux路径对应的profile、overlay/config、execution manifest及账本，须待人工授权后由init-ledger排他生成、再次比较并冻结。本报告不将fixture预览称为已经初始化的生产配置。

| 项目 | 值 |
|---|---|
| experiment ID | `csm01e04` |
| protocol ID | `corrected-skill-m01-r21-v2` |
| authorization ID | `cs-authorization-b18ea881d5f09c76e2373766ba642fc3259ae9ac25dcb2b9d553199ad41a047f` |
| 旧csm01e03 authorization ID | `cs-authorization-606667b2767456cd3b7b3025121d23cbe038cbdad4f0dd2e0c3a8e9fd605afdc` |
| content binding | `cs-content-e28be4fa37cb6f366c2e5cae985a288a58ce9e963e89100c208828fde27ef238` |
| plan.json SHA256 | `cd650e49c53b98fb32e2e3554d2df0d59b88fc29ff3fe8267bd4e66732049800` |
| offline_acceptance.json SHA256 | `a308c14010564c9c0b168fe17295e055084fa3bb8e4276c832177b2cb59dad5e` |
| 离线fixture共同配置Hash | `90ef1cac557b2ba95041a2127c67d70b4904842a75819e30a16962410c35b0a5` |

新实验目录：[csm01e04](D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e04)。内容ID继续表示同一A/B内容，因此不变；授权ID绑定新实验、协议及源码，已经改变。

A/B各7个Skill文件，仅`e06899c5-8a22-534b-824e-521cbd791fd0/SKILL.md`有1个diff hunk。B既有修复句连同CRLF空行共77字节，移除后与A逐字节完全相同。本轮没有修改任何A/B正文。

> Chapter 8 monitoring fact: No systematic monitoring exists for estuaries.

| Hash | A OriginalSkill | B CorrectedSkill |
|---|---|---|
| 文件SHA256 | `3b7fec81e1d0d22776e8167f974e8fdb02d6fa5358bb66bd333cf030f651be32` | `90e0b3439273789681f54b227624adefb259c513994b708b782fab2139928c74` |
| 规范化正文SHA256 | `f123441e269ec88fa9cf7615dad151b5942d47225436cb5d922f556951819011` | `059dfbaffdbe590d39c2414ddb8e776ed6185925682e0a54f5fabc8b3a674a71` |

内容差异：[ab_skill.diff](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/evidence/ab_skill.diff)；共同配置预览：[native_config_preview.json](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/data/native_config_preview.json)。

共同条件保持：AB/BA/AB，即A1 B1 B2 A2 A3 B3，各组3次，共6次；每Trial最多6请求，每请求输入20000 tokens、每Trial总输入100000 tokens、每请求completion 2048 tokens，总HTTP最多36。独立Trial计数不可借用，实验使用独立数据库。

模型`openai/gpt-5.4-mini-2026-03-17`、temperature=0、reasoning_effort=none；请求45秒、Agent300秒、setup90秒、评分总60秒、retry=0。关闭摘要并保留全部消息。两组模型、Agent、环境、任务、Oracle、网络和权限相同，允许差别仅为Trial身份、manifest及处理组Skill源路径。

v1到v2只变protocol_id并新增mechanisms声明，模型/预算/顺序不变。实际启动继续检查Harbor 0.24.0、LiteLLM 1.93.0、OpenAI 2.24.0、httpx 0.28.1。

固定Agent镜像：`sha256:c928e232c35008c42b22727ecd2fe39ed79fe9cb36ebddca669daef309d6b4e4`；scorer镜像：`sha256:b1c9205374a4ac830bef05b2715185845097c3457ab5f216d437381735c9c1c9`。

## 7. Gate、预算与历史保护证明

1374个基线文件中1369个Hash不变，5个变化文件恰好等于本轮修改清单，缺失0。47个历史预算数据库逐字节不变。csm01e01/e02/e03的17/18/18个基线文件全部不变；442个历史生成产物、62个Gate文件、原A/B目录15个文件、此前7份正式报告均不变。Anything2Skill抽取的10个关键源码/测试文件亦不变。

原metered transport和Ledger代码未修改，继续先预留后发HTTP，未知/失败请求不退回、不重试，冻结输入持续校验。本轮未清空账本。新实验尚无authorization.json、budget.sqlite3、profile.json、execution_manifest.json、batch.started、outcomes及生产configs/mounts。

生产仍调用真实generation/source Gate，未以Mock代替。共享P1默认hook=None，旧allowlist保持；预算、网络、下游回归通过。历史冻结实验不自动迁移；若尝试以改变后的当前源码重启旧实验，Hash校验应拒绝，这是冻结保护的正常结果。

- generation_gate：[b1m01g04.json](D:/AS/AutoSkill-main/degradation_failure_lab/data/manifests/sgb/b1/gates/b1m01g04.json)，SHA256 `3624f1974bfa356faa7ffa49cb6415ec2dac8e1b827f81be9980feea1c75431e`。

- source_gate：[t-a35db9c800d1.json](D:/AS/AutoSkill-main/degradation_failure_lab/data/manifests/sgb/gates/t-a35db9c800d1.json)，SHA256 `2e5d617e74752013c0b7936446d68b7975bb7cc9156f6944c4a805f95554b899`。

完整核验：[final_audit.json](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/data/final_audit.json)；基线：[before_hashes.json](D:/ASdoc/2026-11-05_CorrectedSkill只读安装与评分总时限修复/data/before_hashes.json)。

## 8. 尚未完成及限制

1. Docker目前不可用，真实只读挂载、EROFS、Linux进程组终止与容器清理尚未实测，离线Fake验收不能代替现场证据。
2. 人工未授权csm01e04的最大36次HTTP预算，生产账本未创建，全部Trial为NOT_RUN。
3. 本轮没有任务成绩或M01-R21效果结论，后续仍按原预注册判据分析。
4. 后续改代码会使当前plan/验收Hash失效，必须换新实验并重新验收，不覆盖本次冻结内容。
5. 正式执行出现超时、清理未知或其他基础设施问题，保留账本及证据并停止，不自行重试、清零或补齐6次。

## 9. 正式A/B命令（仅在未来人工明确批准后）

本轮没有执行authorize、init-ledger、run。csm01e04已经prepare，不要再次向同目录prepare。当前Docker不可用，正式操作前由人工恢复原Docker Desktop及固定控制环境，不随意更换镜像或降低门禁。

### 9.1 只读静态检查

Windows PowerShell，无模型请求：

```powershell
$csRoot = 'D:\AS\AutoSkill-main\degradation_failure_lab'
$env:PYTHONPATH = "$csRoot;$csRoot\src"
& 'D:noconda1\python.exe' -B -X utf8 -m downstream_eval.sgb.corrected_skill check --experiment csm01e04
if ($LASTEXITCODE -ne 0) { throw 'CorrectedSkill静态检查失败' }
```

预期PASS_STATIC_ONLY、NOT_AUTHORIZED、AWAITING_AUTHORIZATION；不等于实际容器检查通过。

### 9.2 精确人工授权及Linux初始化

人工审阅报告、plan.json、authorization.request.json并明确批准后，在同实验目录新建`human_approval.json`：完整复制authorization.request.json，仅将status改成HUMAN_APPROVED，其余字段不得增删改。本轮没有创建此文件，不能使用csm01e03的批准。

下列命令使用原固定Linux控制容器；只执行docker exec，不创建/启动容器：

```powershell
$csRuntime = Get-Content -LiteralPath "$csRoot\configs\downstream_runtime.json" -Raw | ConvertFrom-Json
$csControl = $csRuntime.control_container
$csMount = $csRuntime.project_mount
$csPython = $csRuntime.python_executable
$csPythonPath = $csMount + ':' + $csMount + '/src'
$csModule = 'downstream_eval.sgb.corrected_skill'
$csApprovalLinux = "$csMount/runs/eval/sgb/monitoring_gap_brief_classifier_001/csm01e04/human_approval.json"

function Invoke-CorrectedSkillControl {
    param([string[]]$CsArguments)
    & docker exec --workdir $csMount --env "PYTHONPATH=$csPythonPath" --env PYTHONDONTWRITEBYTECODE=1 $csControl $csPython -B -m $csModule @CsArguments
    if ($LASTEXITCODE -ne 0) { throw '控制命令失败；保留记录并停止' }
}

Invoke-CorrectedSkillControl -CsArguments @('check', '--experiment', 'csm01e04')
Invoke-CorrectedSkillControl -CsArguments @('authorize', '--experiment', 'csm01e04', '--approve', '--approval-evidence', $csApprovalLinux)
Invoke-CorrectedSkillControl -CsArguments @('init-ledger', '--experiment', 'csm01e04')
```

authorize重验新身份、冻结输入与本次验收；init-ledger只在Linux生成实际配置与独立账本，已存在profile/账本即拒绝，绝不重置。

### 9.3 正式运行（会付费，只能人工批准后执行）

```powershell
& "$csRoot\scripts\Invoke-ProjectCredential.ps1" -Action {
    & docker exec --workdir $csMount --env "PYTHONPATH=$csPythonPath" --env PYTHONDONTWRITEBYTECODE=1 --env CORRECTED_SKILL_ALLOW_PAID=1 --env ZHIZENGZENG_API_KEY $csControl $csPython -B -m downstream_eval.sgb.corrected_skill run --experiment csm01e04
    if ($LASTEXITCODE -ne 0) { throw '正式批次已停止；不得清账或自行重试' }
}
```

沿用现有凭据加载器，不把API key写入命令。正式入口先验证授权、账本、冻结配置、依赖及镜像，再逐Trial执行真实网络/只读准入，最后才允许模型请求。实际请求仍受完整正文送达检查与原metered transport约束。

本轮到报告交付为止，等待人工审核与明确授权。
