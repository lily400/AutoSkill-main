# 144/164源规则、环境与Oracle验收

## 环境验证结果：GO（仅两题及当前固定环境）

Docker Linux Engine已实际可用，原始命令/返回码/输出位于 `runs/gitchameleon/import-20261022-001/docker_version.*`、`docker_info.*`。沙箱未提升权限时的Docker权限错误不代表引擎关闭。

官方镜像固定为 `mrcabbage972/gitchameleon@sha256:6d05eaaf769386d218f8cc1c5530f22da2f748860f4b1d6f582fcbce75231bdf`。官方create_venvs初次系统Python缺tqdm的失败日志保留；改用镜像原有Poetry环境执行原版脚本后成功，未重写官方框架。

| 任务 | Python | Flask | NumPy | 官方venv key |
|---|---|---|---|---|
|144|3.10.14|3.0.0|1.23.0（官方脚本fallback）|547d275af74f|
|164|3.10.14|3.0.0|1.25.1|fc0e8272140b|

全部传递依赖实际版本在 `environment_versions.json`，环境tar身份在 `venvs_archive_identity.json`。Flask与NumPy文档版本分别3.0.0、1.25.1。144不以NumPy为目标规则。

## 文档到任务的静态证据

144目标F_JSON_INSTALL：Flask的provider类应在构造应用前选择；已有app可给app.json赋provider实例。源 `src/flask/sansio/app.py:228-237,327-339` 和 `json/provider.py:18-34`，Clean投影中的对应块映射在 `gitchameleon_preparation.json`。原starter已有app，官方测试直接通过app.json和jsonify观察set转换，因而只设置未生效的class属性会失败。set转排序list、禁止启动服务器来自problem，不是文档提取出的知识。官方库规则不能独自推导完整题意。

164目标N_UNIQUE_NAN：NumPy `numpy/lib/arraysetops.py:139-179` 的unique签名及equal_nan参数说明定义默认True会合并NaN；problem额外要求每个NaN分别保留。隐藏test_data_route_with_nan检查长度5、普通值1/2/3与两个NaN，能区别默认合并与equal_nan=False。还依赖144相同的Flask安装规则，并通过ndarray.tolist官方动态文档补全返回Python标量/列表语义。非数组回退TypeError由Flask DefaultJSONProvider.default文档支撑。

GitChameleon原本只给URL：144有tedboy历史镜像及Flask changes；164有Flask stable API/changes与NumPy 2.2站点下的1.25.0发布说明。它们不是已冻结的3.0.0/1.25.1完整正文。本轮Clean全部是研究者从固定官方源码文档补充的投影，明确不称为GitChameleon原附文档。

## 动态Oracle验证：PASS

使用未改动的 `gitchameleon.run_eval.process_record`，hidden pytest与visible原始脚本独立运行；主端点为两者同时通过。运行命令、完整失败栈、退出码和变体哈希分别在 `official_oracle_validation.*`、`official_oracle_results.json`、`oracle_variant_hashes.json`。

|任务|提交变体|hidden pass|visible pass|
|---|---|---|---|
| 144 | reference | True | True |
| 144 | empty | False | False |
| 144 | missing_provider_install | False | False |
| 164 | reference | True | True |
| 164 | empty | False | False |
| 164 | missing_provider_install | False | False |
| 164 | wrong_equal_nan | False | False |

参考解144为3个隐藏测试通过，164为5个隐藏测试通过。144/164漏安装provider的负例被拒绝；164错误合并NaN只失败NaN相关隐藏断言（4过1失败），visible也失败。上述负例由可信研究者持有，未进入Agent上下文。测试检验行为，不强制Agent采用参考解同一代码行；替代正确实现仍可能通过。

原生Agent零模型探针两题PASS，真实模型请求0；使用明确标注的安装fixture，不充当Anything2Skill产物。冻结任务镜像：

- 144: `sha256:8f85de03a282b6495030d35a23e3183a8faf8cb456152d8f5358e57148dca368`
- 164: `sha256:fc724e89a55528a6dcff571a9dcee797cf76236a08f115c0f67dd04df531103b`

零模型记录证明安装与读取监测可运行，不能证明付费模型遵守Skill或正式运行成功。真实试跑见独立报告。规则删除会造成可测差异的可能性已建立，尚不能推断必然失败或纯粹文档因果效应。

## 真实试跑新增的Oracle限制

164相关删除提交隐藏5测全过、可见失败。固定环境零模型诊断执行原始可见测试未改动，确认官方期望JSON为 `[1.0,2.0,3.0,5.0,6.0,NaN,NaN]`，提交为 `[3.0,1.0,NaN,2.0,6.0,5.0,NaN]`，双方NaN均为2。可见Oracle做整串相等，隐测对这个输入顺序覆盖不足；题面没有明说输出排序。这是已解释的覆盖/题意约束差异，不是环境矛盾。主评分仍如实为失败；不能据此认定equal_nan规则相关错误。证据 `pilot/164/c01/visible_order_diagnosis.json` 和 `visible_order_probe_command.json`。正式测量前须把任务失败与目标规则失败分开，并确认这一隐含顺序要求的研究解释，不修改官方测试。
