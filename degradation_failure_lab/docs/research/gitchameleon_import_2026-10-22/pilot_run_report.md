# 最小端到端管线试跑记录

更新：2026-10-22T08:09:35.380514+00:00。这是一次每题每条件最多一次的可运行性检查，不是正式研究结果。完整判分链路 6/6；没有用手工Skill替代失败产物。

## 区分证据层次

- 静态审计：两题规则链与来源版本、格式准备；见selected_tasks_validation和clean_document_fidelity_report。
- 环境验证：Docker/官方参考解/负例Oracle、独立Agent镜像、原生安装读取探针通过；探针实际模型调用0。
- 真实模型运行：以下只列实际生成器/Agent记录，不把fixture、计划或API key检查计作模型实验。
- 研究者解释：一次结果只说明该次链路，不能估计文档退化效应、显著性、稳定性或推广到328题。

|任务|条件|实际状态|生成run ID|Skill数|正文读取事件数|hidden且visible成功|
|---|---|---|---|---|---|---|
| 144 | Clean | COMPLETED_WITH_LOG_RECOVERY | g5096b80fec23 | 7 | 0 | True |
| 144 | Relevant | COMPLETED | ge8fd1fce11e3 | 4 | 0 | True |
| 144 | Irrelevant | COMPLETED | g51e170757750 | 7 | 0 | True |
| 164 | Clean | COMPLETED | g56a1f8969fff | 8 | 0 | True |
| 164 | Relevant | COMPLETED | g142d4e60d9a0 | 11 | 0 | False |
| 164 | Irrelevant | COMPLETED | g74da73df31d9 | 9 | 0 | True |

|任务/条件|生成实际HTTP尝试|生成usage原始汇总|Agent实际HTTP尝试|Agent usage|管线秒数|
|---|---|---|---|---|---|
| 144/c00 | 38 | `{"prompt_tokens": 107113, "completion_tokens": 18647, "total_tokens": 125760}` | 3 | `{"prompt_tokens": 6976, "completion_tokens": 916, "total_tokens": 7892}` | 253.34 |
| 144/c01 | 32 | `{"prompt_tokens": 92542, "completion_tokens": 14868, "total_tokens": 107410}` | 3 | `{"prompt_tokens": 5993, "completion_tokens": 936, "total_tokens": 6929}` | 233.69 |
| 144/c02 | 35 | `{"prompt_tokens": 100447, "completion_tokens": 16976, "total_tokens": 117423}` | 3 | `{"prompt_tokens": 6652, "completion_tokens": 823, "total_tokens": 7475}` | 249.58 |
| 164/c00 | 53 | `{"prompt_tokens": 167399, "completion_tokens": 27243, "total_tokens": 194642}` | 3 | `{"prompt_tokens": 7363, "completion_tokens": 1023, "total_tokens": 8386}` | 368.9 |
| 164/c01 | 55 | `{"prompt_tokens": 169260, "completion_tokens": 28805, "total_tokens": 198065}` | 3 | `{"prompt_tokens": 9022, "completion_tokens": 1100, "total_tokens": 10122}` | 412.4 |
| 164/c02 | 47 | `{"prompt_tokens": 148522, "completion_tokens": 22604, "total_tokens": 171126}` | 3 | `{"prompt_tokens": 7429, "completion_tokens": 953, "total_tokens": 8382}` | 317.54 |

生成器沿用deepseek-flash，默认LLM outline、推荐提取及原版compile/register；每次独立输入快照、空SkillBank及registry、唯一run ID。Agent沿用GPT-5.4-mini-2026-03-17智增增chat-completions配置，温度0，reasoning none，每次最多6请求/300秒，单请求输出2048、无HTTP重试。适配器只记录并施加预算，未修改上游生成或Agent规划算法。

生成原始请求/响应、错误和模型调用栈：`runs/case<id>_gch/<cXX>/<run_id>/http/`、model_calls.json、execution.json、pipeline.log、全部四阶段产物与SkillBank。导出在 `results/exports/<run_id>/`。Agent配置、请求、原始响应、执行命令、终端帧、安装哈希、读取证据、最终提交与可信评分：`runs/gitchameleon/import-20261022-001/pilot/<id>/<cXX>/`；私有gch-observer日志位于trial日志的兄弟目录，未挂给Agent。主批次表 `pilot_batch.json`，每次Docker命令stdout/stderr/返回码单存agent-command文件。

完整HTTP token/模型响应、读取与主端点结果的结构化汇总见 `pilot_metrics.json`，其中关键字检索位置只是人工审核辅助，不能当规则覆盖评分。六条件均发现Skill索引但未打开正文，模型能看到名称/描述；不能把该次表现当作正文被使用后的质量效应。

每个Agent结束后再调用未修改process_record；隐藏和可见结果分别记录，不给Agent答案或测试。Skill发现由XML索引与全包文件哈希验证；读取由inotify ACCESS记录，不等同于模型理解或遵守。probe的读取actor=controlled_probe，付费执行的读取actor=model_tool，明确分开。成本账单无法从代理取得，标记缺失；token按实际响应记录，缺失字段不按0处理。

预算已在首次调用前报告并保存 `budget_before_models.json`：6次生成+6次Agent运行，最多900次生成HTTP尝试、生成观察token软阈值合计270万（单次最后响应可越阈）、Agent最多36次HTTP/60万输入/73728输出token；公开单价粗估约4.2美元量级，非代理账户报价或硬金额保证。参考来源：[DeepSeek官方定价](https://api-docs.deepseek.com/quick_start/pricing/)、[智增增文档](https://doc.zhizengzeng.com/doc-3979947)。实际金额未确认，不把公开估算当账单。LiteLLM日志中的cost_usd来自模型单价映射，也不是智增增账单。

总实际调用：生成器260次HTTP，Agent18次HTTP；生成器输入785283、输出129143 token，Agent输入43435、输出5751 token，实际账单缺失。六份生成导出均PASS；7项接入测试及catalog验证通过。逐任务的生成配置、Agent参数、任务checksum及实际镜像一致性见 `final_validation.json`。

## 保留的准备失败与边界

保留系统Python缺tqdm的官方setup失败；Windows直接COPY虚拟环境因Linux lib64符号链接失败（随后改为Linux tar快照成功）；原生探针曾因把Harbor侧车网络误判为network_mode none而停止，随后依官方no-network侧车机制验证。透明代理可先接受TCP握手，最终采用HTTPS内容请求失败与空allowlist状态共同验收。所有准备探针模型调用0，失败目录未删除。

144 Clean Agent已完成3次真实请求并输出提交，但未打开Skill正文，空读取日志的stdout为None触发观察器finally异常。保留原native-result与全部HTTP/终端/提交，修复仅空日志处理与usage结构化后，用零模型探针验证读取/未读取两种情况。依据原始记录恢复summary并用原版Oracle判分，未重发生成或Agent请求。记录COMPLETED_WITH_LOG_RECOVERY，与原生无异常完成分开；其余条件才继续执行。观察器变更前后的协议清单均保留，正式比较应从统一观察器版本重新预登记，不能把这次修复当退化效果。

固定凭证入口初次Action因PowerShell同名参数作用域阻塞，未发出模型请求、未创建生成run；修复参数冲突后已验证动作执行和环境恢复。失败均属于工程准备记录，不算退化效应。

停止条件：配置/权限/哈希不一致、环境或Oracle矛盾、无法安装/记录、基础设施或模型错误会停止后续比较；失败/空产物保留，不自动重试付费批次。未执行臆造补丁或正式重复实验。最新具体阻塞以批次状态和保存错误为准。

164 Relevant的实际失败分类：hidden通过、visible失败；提交保留首次出现顺序，可见Oracle要求普通数排序、NaN末置的JSON整串相等。双方NaN个数均2，非NaN保留/合并错误。题面未明说排序，存在Oracle额外顺序约束；诊断见 `pilot/164/c01/visible_order_diagnosis.json`。官方分数不改，失败样本不修补，不把该失败直接解释为文档退化效果。
