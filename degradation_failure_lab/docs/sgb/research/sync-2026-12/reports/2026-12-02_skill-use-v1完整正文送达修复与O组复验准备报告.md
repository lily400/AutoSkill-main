# skill-use-v1 完整正文送达修复与 O 组复验准备报告

## 验收结论

**离线验收通过，等待新的人工冻结审核与模型授权。** 修复后，Harbor 原生循环将三份历史 Skill 的 **13,181 UTF-8 字节**完整写入第 2、3 次序列化 Mock 请求，每份 Skill 各自获得 `FULL_READ` 和 `FULL_DELIVERED`。普通终端仍使用原 10,000 字节限制。本轮真实模型请求、正式 Trial 和 Oracle 运行均为 **0**。

## 真实截断原因

在 `suv1-20261202-uuid-live-smoke` 的 O 组，Agent 从七项索引中自主选中三份 Skill。Guard 校验了每份文件的原始 SHA256、规范化正文 SHA256 和 Trial 绑定，并记录三次 `FULL_READ`。三份帧分别长 3,903、4,387 和 4,889 字节，连接换行占 2 字节。原生循环在构造下一轮用户消息时对组合观察调用 `_limit_output_length()`。它从首尾各保留约 5,000 字节，中间省略 3,182 字节，含省略标记的载荷正文为 10,069 字节。中间的「标准化监测协议开发流程」仍有首尾标记，但缺失完整内容。Guard 在 O/2 发送前拦截，HTTP 状态和预留编号为空，O 未评分。 [Harbor 输出限制](<D:/AS/AutoSkill-main/degradation_failure_lab/.external/harbor-full/src/harbor/agents/terminus_2/terminus_2.py:736>) · [原生循环调用点](<D:/AS/AutoSkill-main/degradation_failure_lab/.external/harbor-full/src/harbor/agents/terminus_2/terminus_2.py:1629>) · [真实 O 组日志](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/trials/suv1-uuid-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [逐帧取证](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/uuid_delivery_forensics.json>)

## 最小改动与安全边界

业务修改集中在 `downstream_eval/integration/skill_use.py`。读取屏障确认这次选择的全部文件后，Guard 保存并返回同一段组合观察。适配层仅在状态为 `OBSERVED`，且输出是 Guard 刚创建的**同一个 Python 字符串对象**时，按该观察的实际 UTF-8 长度通过原有裁剪接口。P1 的读取和终端可见性日志继续记录原值。普通终端返回的字符串即使内容与观察完全相同，仍按原限制裁剪。 [完成读取与观察框绑定](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:332>) · [适配层实现](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:411>) · [源码差异](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/delivery_source_change.patch>)

Harbor 的主动和错误后摘要在冻结配置中均关闭。每次请求实际序列化后，Guard 都逐帧确认用户或工具消息中各有且只有一份完整帧。首次成功送达后，这项检查依然有效。若正文因历史裁剪而缺失、被摘要替代或被修改，请求会在 HTTP 预留前停止。输入预算超限会停止派发。保留完整正文仍被服务端以超上下文拒绝时，记录实际 HTTP 状态并停止，按既有策略计入已发送请求。 [序列化验收 Guard](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:186>) · [摘要关闭校验](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/sgb/skill_use.py:209>)

## 定向零模型验收

使用固定 Linux 控制镜像及 `network=none`。回放运行原生 Agent 循环和 Chat 历史、P1、LiteLLM/OpenAI SDK、Guard 与 SQLite 计量。终端和服务端由夹具模拟，实际序列化 HTTP 字节由 MockTransport 捕获。读入内容复用历史刚冻结的原始字节和三个观察标识，首次请求和未发送的原始 O/2 截断请求均复现原始 SHA256。

| 场景 | 观测结果 |
| --- | --- |
| 原限制对照 | 完整读取 3，送达 0。第二次请求与历史截断请求逐字节一致，未预留。 |
| 历史三份，合计 13,181 字节 | 完整读取 3，送达 3。第 2、3 次 Mock 请求各含所有完整帧一次，UTF-8 与 Hash 一致。 |
| 单份历史 Skill | 4,889 字节，完整读取 1，送达 1。 |
| 单份超 10,000 字节的中文夹具 | 15,449 字节，完整读取 1，送达 1。中文边界逐字节匹配。 |
| 普通终端 | 长中文输出仍被裁剪。在 `OBSERVED` 状态下，内容相同但来自独立对象的字符串也按原规则裁剪。 |
| 后续消息缺失或篡改 | 两项独立场景均在第 3 次请求预留前以 `FULL_BODY_ABSENT_FROM_WIRE_CONTEXT` 止停。前两次预留保留，无第 3 次 Mock 派发或工具执行。 |
| 输入超预算 | 置入超过 20,000 tokens 的历史消息，P1 在 SDK 派发前报输入预算已耗尽。账本维持原 1 次预留。 |
| 服务端超上下文 | 第二个 Mock 响应为 HTTP 400，错误码 `context_length_exceeded`。保留该次预留和 HTTP 状态，Guard 以 `HTTP_NOT_SUCCESSFUL` 止停。无摘要、第三次发送或工具执行。 |

原生回放 **8/8**，共 **15 次** Mock HTTP，次数与独立夹具账本逐项一致。另有 **8/8** 项 Guard 定向回归，覆盖 E1 空库、单 Skill、正文缺失和中段截断、多轮保留、身份绑定、请求及累计输入预算。原始正确 UUID 选择在原生回放中直接使用。源码核验证实提示、索引、选择、序列化校验、独立 Oracle 和传输诊断逻辑未变。未重跑 860 项全量回归、历史 A–F 或旧传输故障注入。 [回放记录](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/native_delivery_replay.json>) · [定向回归](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/targeted_guard_regressions.json>) · [回放脚本](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/scripts/replay_harbor_skill_delivery.py>)

## 历史与上游产物校验

本次 UUID 批次 93 份文件、传输批次 91 份、E1 批次 49 份、首次真实批次 47 份，以及前置清单中 38 份上游和研究设计文件均通过原始 SHA256 对照。前置清单包含 A/B/C 自动生成入口、六份 Fake Smoke、三份历史响应回放、评价流程、`frozen_v2` 和整体研究设计审查。本轮 87 项原冻结输入中只有当前 Skill 适配文件改变。 [改动范围与保全核验](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/delivery_scope_verification.json>)

## 真实 O 组启动条件

两次历史 NoSkill 已各取得 1/10。本次只验证当前送达链路和真实 Agent 使用轨迹，采用 **O-only**。如需比较任务成绩或估计 Skill 的因果效果，须另做同版本配对并考虑重复次数。此处的 Oracle 分数将作为工程验收观察。

- 实验 `suv1-20261202-delivery-o-live-smoke`，Trial `suv1-delivery-live-smoke-o`。Monitoring 任务和原始 `b1m01g04` 七份 Skill。
- OriginalSkill 一次，最多 6 次真实 HTTP，全局上限 6。每请求输入至多 20,000 tokens、每次 Trial 累计输入至多 100,000 tokens、每请求输出至多 2,048 tokens。45 秒请求、90 秒准备、300 秒 Agent 和 60 秒 Oracle 总时限，自动重试 0 次。验收申请包含独立正式 Oracle 评分。
- 冻结候选 SHA256 `f9b8276b4265e9943e3c211dccb9c3c1d1dacf4831c139ac4c90f511683ec2b8`。 [冻结候选](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/data/skill-use-v1_freeze_candidate.json>)
- 新合同 SHA256 `8b459b011c51999fb79b42e57b01ad3fadee6c6c34f07ca2f4fe9f58b12e191a`，绑定 90 项执行输入。固定环境下的未激活合同核验通过，正式准入在缺少授权时拒绝执行。演练账本初始预留为零，真实 transport 拒绝使用演练账本。 [O 组合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/skill_use_contract.json>) · [授权申请](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/data/downstream_smoke_approval_request.json>) · [启动核验](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/evidence/o_only_launch_checkout.json>)

人工审核需同时确认上述两个 Hash 和 O-only 范围。批准后保存 `REVIEWED_FROZEN` 回执及精确绑定合同的 `HUMAN_APPROVED`，走原 `activate` 生成独立正式账本和 execution manifest。最终检查包括原运行镜像、真实只读挂载、网络隔离、已配置凭证及不发送模型请求的连通检查。通过后在既有正式控制环境使用项目凭证加载器及原预算 Gate 启动。 [prepare 与 activate 入口](<D:/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备/scripts/prepare_downstream_paid_smoke.py>) · [正式启动入口](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke/downstream_paid_smoke.py>)

下列命令用于**获得批准之后**。第二条由现有 `Invoke-ProjectCredential.ps1` 的授权执行包装注入凭证。终端任务容器维持无外部网络。

```bash
LAB='/run/desktop/mnt/host/d/AS/AutoSkill-main/degradation_failure_lab'
WORK='/run/desktop/mnt/host/d/ASdoc/2026-12-02_skill-use-v1完整正文送达修复与O组复验准备'
RUN='/run/desktop/mnt/host/d/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-delivery-o-live-smoke'
export PYTHONPATH="$LAB:$LAB/src"
/opt/harbor-venv/bin/python -B "$WORK/scripts/prepare_downstream_paid_smoke.py" activate --root "$LAB" --work "$WORK" --approval "$RUN/HUMAN_APPROVED.json" --freeze-receipt "$WORK/data/skill-use-v1_freeze_review_receipt.json"
/opt/harbor-venv/bin/python -B "$RUN/downstream_paid_smoke.py" --root "$LAB" --launch
```

真实验收按 Agent 自主选择记录实际 Skill、观察总字节数、`FULL_READ`、实际出站载荷及 `FULL_DELIVERED`，再用代码证据判断规则应用。若本次实际选择的观察不超过 10,000 字节，真实记录只支持所观察长度，超长路径仍以本轮 Mock 结果为证。服务端真实接收、真实规则应用和 O 组分数尚待批准后核验。
