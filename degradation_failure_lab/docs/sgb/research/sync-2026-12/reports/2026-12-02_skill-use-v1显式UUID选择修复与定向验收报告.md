# skill-use-v1 显式 UUID 选择修复与定向验收报告

日期 2026-12-02（北京时间）  
原批次 `suv1-20261202-transport-live-smoke`。新批次 `suv1-20261202-uuid-live-smoke`。

## 1. 真实失败归因

旧 O 组的实发请求含 7 项 Skill 索引。每项有独立的 `name` 和 `description`，UUID 只出现在 `location` 的目录段。原提示使用 `SKILL_ID` 占位符，缺少将该键绑定到哪一个字段的说明。真实模型在 HTTP 200 返回后按显示名称点名「监测现状分类盘点」，对该名称给出与任务匹配的理由，但把名称放进 `select` 键。清单对应的固定键是 `e06899c5-8a22-534b-824e-521cbd791fd0`。Guard 按清单键比较并返回 `INVALID_SELECTION_OR_SKILL_ID`，后续读取、送达和评分均未发生。实际错误可定位到选择键的表达和校验边界。模型采用该键的内部原因没有独立观测。 [真实 O 请求与响应](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-skill-use.jsonl>) · [旧索引](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-transport-live-smoke/trials/suv1-transport-live-smoke-o/p1-observer/p1-skill-index.xml>) · [原结果报告](<D:/AS/analyize/2026-12-02_skill-use-v1传输诊断复验真实NO实验结果报告.md>)

## 2. 代码改动

| 文件 | 改动 |
| --- | --- |
| [skill_use.py](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:125>) | 在原有路径、去重和元数据检查内，从冻结路径对应的清单键构造独立 `<skill_id>`。非空提示要求逐字复制该字段。示例使用本 Trial ID 和字典序第一项 UUID，仅说明命令格式，实际相关性仍由模型决定。 |
| [skill_use.py 的运行入口](<D:/AS/AutoSkill-main/degradation_failure_lab/downstream_eval/integration/skill_use.py:409>) | 返回经 Guard 验证的索引并记录到 `p1-skill-index.xml`。`before_wire` 继续检查完全相同的索引出现在实发请求中。 |
| [test_skill_use.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_skill_use.py:96>) · [test_skill_use_admission.py](<D:/AS/AutoSkill-main/degradation_failure_lab/tests/test_skill_use_admission.py:204>) | 既有夹具改用已验证的返回索引。 |

字节核对覆盖 E1 空库提示、`_selection` 精确校验、请求正文屏障、完整读取钩子及传输诊断。预算、权限、只读机制和独立 Oracle 沿用既有实现。7 份 Skill 正文 SHA256 与上次合同一致。 [源码范围核验](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/uuid_scope_verification.json>)

## 3. 定向验收

固定控制镜像在 `network=none` 下运行 9 项回放和 9 项既有定向回归，全部通过。真实失败响应重新解包时验证原始 SHA256，Mock 收到完全相同的响应字节。成功对照只把原决定的选择键替换为同一 Skill 的 canonical UUID。下一笔 Mock HTTP 请求逐字包含完整观察框、原文和绑定校验数据。 [九项回放证据](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/uuid_replay_results.json>) · [九项定向回归](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/logs/targeted-regression.log>)

| 场景 | 结果 |
| --- | --- |
| 原始 HTTP 200 名称键逐字节回放 | 仍报 `INVALID_SELECTION_OR_SKILL_ID`，工具 0 |
| 同一 Skill 使用正确 UUID | 接受选择，记录 1 份 `FULL_READ`，后续请求 1 份 `FULL_DELIVERED` |
| 错误名称、未知 UUID、UUID 大写变体 | 三项全部拒绝 |
| 两个相关 Skill 的 UUID | 完整读取和送达各 2 份 |
| 后续请求截断正文 | `FULL_BODY_ABSENT_FROM_WIRE_CONTEXT`，获得 1 份 `FULL_READ`，送达和实现均为 0 |
| 首轮实发载荷缺少显式 UUID 索引 | `INDEX_NOT_DELIVERED`，HTTP 预留 0 |
| 空库 E1 | 原提示逐字节相同，无选择命令示例，正常空库响应可直接执行 |

首次离线脚本因索引哈希抄录错误在回放前停止。按原索引实测 SHA256 修正后完成上述验收。正式实验没有参与修正或复测。 [首次离线日志](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/logs/uuid-replay.log>) · [最终回放日志](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/logs/uuid-replay-verified.log>)

## 4. 历史和上游保全

本次已止停批次的 91 个文件逐一核对。原 5 笔请求、SQLite、N 组 Oracle 1/10 及 O 止停轨迹均留在原位置。E1 止停批次的 49 个文件、再早批次 47 个文件和上游及设计材料 38 项哈希均匹配。上游既有 A/B/C 入口、Fake Smoke、历史回放、评价及 `frozen_v2` 检查点保留。 [保全清单](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/protected_before.json>) · [最终核验](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/final_checkout.json>)

## 5. 新冻结与授权

新合同通过现有来源 Gate 与 93 项冻结输入校验。固定 Monitoring 和 `b1m01g04`，按 N→O 各 1 次 Trial。每组最多 6 个模型请求，全局 12 个，重试 0 次，沿用原 token、时限及独立 Oracle。相对旧合同的 Trial 配置，在归一化新的身份和路径后全部匹配。 [新合同预检](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/downstream_smoke_unsigned_preflight.json>)

| 待审核材料 | SHA256 |
| --- | --- |
| [显式 UUID 冻结候选](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/data/skill-use-v1_freeze_candidate.json>) | `321aba24b893503317f7db99a91d59ad2ac2c0c60cf3179ea14ce0cdcb159aaa` |
| [新 N/O 合同](<D:/AS/AutoSkill-main/degradation_failure_lab/runs/eval/sgb/monitoring_gap_brief_classifier_001/suv1-20261202-uuid-live-smoke/skill_use_contract.json>) | `1c47fe9bc1c77f54f3f4218d6fa031ca8b7720adfc531c9c82dcb285bd55ae44` |

已创建并核对独立离线 SQLite，N/O 均为零计数。付费 transport 拒绝该离线账本。现有 Gate 在取得新人工冻结回执及对应合同批准证据后，由 `activate` 建立独立正式账本和执行清单。启动器已核对当前缺少正式授权文件。真实 O 的选择、`FULL_READ`、`FULL_DELIVERED`、规则应用和 Oracle 仍待该独立合同获批后取得。 [账本验收证据](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/evidence/independent_budget_preparation.json>) · [人工授权申请](<D:/ASdoc/2026-12-02_skill-use-v1显式UUID选择修复与复验准备/data/downstream_smoke_approval_request.json>)

本轮真实模型、原生 Trial 和 Oracle 均为零。860 项回归、传输层故障注入及 A–F 验收沿用历史证据。
