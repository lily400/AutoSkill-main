# CorrectedSkill正式A/B实验执行结果与阻断报告

日期：2026-11-05T19:13:13+08:00（北京时间）；实验：`csm01e04`。

## 1. 执行结论

**本次尝试已在正式Agent启动前，按用户要求的异常停止规则结束；六个Trial均未启动，实际模型HTTP消耗0/36。**

用户已明确批准A组3次、B组3次，每Trial最多6请求、全局最多36请求，并沿用全部冻结额度与限制。本轮停止与缺少用户授权无关。由于第1步发现固定控制镜像无法按冻结身份解析，没有进入后续真实容器验证、授权落盘、账本初始化、Agent或Oracle执行。

因此没有可用于比较A/B的实验成绩。本报告记录实际执行尝试、停止原因与六个Trial状态，不将离线95项测试当作正式成绩。

## 2. 六次实验状态

| 顺序 | Trial | 组别 | 是否成功执行 | case3 | 10个用例成绩 | HTTP请求 |
|---:|---|---|---|---|---|---:|
| 1 | A1 | OriginalSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |
| 2 | B1 | CorrectedSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |
| 3 | B2 | CorrectedSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |
| 4 | A2 | OriginalSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |
| 5 | A3 | OriginalSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |
| 6 | B3 | CorrectedSkill | 未启动：环境冻结身份阻断 | 未评分 | 未评分 | 0 |

成功执行0/6；正式Agent运行0，Oracle评分0。所有Trial保持原NOT_RUN记录，没有重跑已完成Trial，没有创建新预算账本，也没有清空或修改历史账本。

| 比较指标 | A OriginalSkill | B CorrectedSkill |
|---|---|---|
| case3成功次数 | 无可统计值，已评分0次 | 无可统计值，已评分0次 |
| 10个用例整体成绩 | 无可统计值，已评分0条 | 无可统计值，已评分0条 |
| 其余9例退化 | 无法判断 | 无法判断 |

“未评分”不能记为case3失败0/3，整体也不能记为0/30。分母为尚未观测的计划执行数时，不应计算成功率。

## 3. 失败原因与直接证据

Docker引擎已可用，返回ServerVersion 29.8.2；当前context为desktop-linux。原固定控制容器`harbor-p0-control-20261018`存在，但状态为exited。

冻结`runner.lock.json`要求控制镜像：

`sha256:4a1b0a3e10c5f0c9637aec69bdab3fd53640b19ef5f2009a712bd941430715e6`。

现有容器和同名标签`harbor-p0-control:2de4605-uv0824-py3139`实际指向：

`sha256:8326adaa60a40c4dac1aa2f86daa9593d6c0e682cb49da565cc3919d0459c5ec`。

直接执行`docker image inspect sha256:4a1b0a3e10c5f0c9637aec69bdab3fd53640b19ef5f2009a712bd941430715e6`返回：

`No such image`。

为避免混淆镜像层级，只读补查了OCI描述符及linux/amd64平台：默认摘要是OCI index，平台manifest摘要为`sha256:2a37ffcf532f218fdceaee9faf337c4f06f60d89cb70cc907a6c28af4dad41d3`；API 1.51与1.54的只读查询均不能按冻结ID解析镜像。上述证据证明当前运行环境不能满足既定镜像身份解析要求；不足以断言所有底层文件或层内容已经改变。

本轮没有把标签相同当作镜像相同，没有改runner.lock.json、替换镜像ID、重打标签、重建控制容器或降低检查。未启动该已退出的控制容器。因为无法确认当前控制环境满足冻结身份，未继续依赖检查、真实Skill挂载/EROFS或网络探针。

证据：[docker_startup.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/docker_startup.json)、[controller_before.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/controller_before.json)、[control_image_comparison.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/control_image_comparison.json)、[control_image_descriptor.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/control_image_descriptor.json)、[control_image_api_comparison.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/control_image_api_comparison.json)。

冻结来源：[runner.lock.json](D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/configs/runner.lock.json)；固定容器配置：[downstream_runtime.json](D:/AS/AutoSkill-main/degradation_failure_lab/configs/downstream_runtime.json)。

## 4. Gate、授权及现场保护

本轮实际执行CorrectedSkill静态check，返回PASS_STATIC_ONLY；validate_plan和readiness再次通过，138项冻结输入仍匹配。静态PASS不替代实际运行环境检查。停止点是控制镜像身份，不是M01-R21、Skill读取或Oracle评分失败。

用户明确授权已在本次工作区保存来源记录；按用户要求的执行顺序，真实运行检查未通过前，没有创建human_approval.json、authorization.json或生产budget.sqlite3。命令返回的NOT_AUTHORIZED仅表示真实授权合同尚未落盘，不表示用户未批准，也不是要求用户再次批准同一预算。

生产目录没有profile.json、execution_manifest.json、batch.started或outcomes。未生成Agent代码、模型轨迹、完整Skill送达记录、Oracle JUnit；这些产物尚未执行，不能伪造补齐。既有A/B内容、Oracle、算法与冻结输入均未修改。

用户授权来源：[user_authorization_context.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/user_authorization_context.json)；最终静态状态：[final_static_state.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/evidence/final_static_state.json)；机器可读执行结果：[execution_result.json](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04/data/execution_result.json)。

plan SHA256：`cd650e49c53b98fb32e2e3554d2df0d59b88fc29ff3fe8267bd4e66732049800`。

离线验收SHA256：`a308c14010564c9c0b168fe17295e055084fa3bb8e4276c832177b2cb59dad5e`。

## 5. 修复后的Skill是否改善表现

**尚不能判断。** 本轮没有任何一次有效Agent执行或case3观察，因此既不能支持“CorrectedSkill改善”，也不能支持“修复无效”。同样无法判断其余9例是否退化。

此前95项离线测试只支持包装/门禁逻辑，不提供模型任务表现证据。本次环境失败也不能归因于Anything2Skill生成或M01-R21内容修复。

## 6. 下一步是否修改Anything2Skill、具体处理位置

**现在不应开始修改Anything2Skill算法，也没有本轮实验依据支持某个算法修改位置。**

当前需要处理的是实验环境：恢复`downstream_eval/configs/runner.lock.json`中已冻结控制镜像的可验证原始产物，并让`configs/downstream_runtime.json`指定的原控制容器满足该身份。不要将锁定ID改成当前可用ID来“通过”检查；同名tag不构成等价性证明。若只能使用另一套环境，需要另行明确处理其冻结身份，不能把它当成本次csm01e04原环境继续。

当前csm01e04未产生Trial、请求或账本消耗。恢复并核验冻结环境后，才能继续本轮已有授权范围内的真实检查、匹配授权落盘、初始化及六次实验。本轮遵守异常停止规则，在此保留现场并停止；不把缺少成绩的问题转化为算法改动。

过程目录：[本次实验尝试与证据目录](D:/ASdoc/2026-11-05_CorrectedSkill正式AB实验_csm01e04)。
