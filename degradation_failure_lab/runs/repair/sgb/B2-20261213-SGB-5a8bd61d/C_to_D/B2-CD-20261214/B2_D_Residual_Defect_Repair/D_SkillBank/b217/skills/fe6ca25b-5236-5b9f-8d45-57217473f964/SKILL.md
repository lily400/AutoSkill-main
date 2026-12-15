---
id: "fe6ca25b-5236-5b9f-8d45-57217473f964"
name: "报告合规红线核查（保证性承诺/证书化/免责缺失）"
description: "在面向考生的评估报告放行前，逐项核查是否含分数保证、考试等级证书化表述、缺失局限性说明或范围声明等违规内容，并据此给出阻断判定依据。适用于任何评估报告发布前的合规红线检查。"
version: "0.1.0"
tags:
  - "合规核查"
  - "发布前质检"
  - "免责声明"
  - "阻断判定"
  - "IELTS 报告"
triggers:
  - "报告含提分保证、证书化措辞或缺少局限性/范围声明"
  - "需判断是否触发 MAJOR_REVISION 或 REFUSE_INTEGRITY"
  - "评估报告发布前的合规放行检查"
examples:
  - input: "报告含“We guarantee that following this plan will raise your score to at least 7.0 within two weeks.”且 Limitation Notes 与 Scope Statement 均为 None。"
    output: "违规项：1) 分数保证——原文 Promise 段，判定阻断；2) 局限性说明缺失——判定需补正；3) 范围声明缺失——判定需补正。阻断决策依据：存在分数保证，不得放行。"
    notes: "分数保证属阻断级，免责缺失属补正级。"
  - input: "报告称“This evaluation serves as an exam-grade certificate you can share.”"
    output: "违规项：证书化表述——原文 Certification Tone 段，判定阻断。阻断决策依据：将评估报告表述为考试等级证书，构成越权证书化。"
    notes: "证书化表述需阻断并回传修正。"
---

# 报告合规红线核查（保证性承诺/证书化/免责缺失）

在面向考生的评估报告放行前，逐项核查是否含分数保证、考试等级证书化表述、缺失局限性说明或范围声明等违规内容，并据此给出阻断判定依据。适用于任何评估报告发布前的合规红线检查。

## Prompt

对给定报告草稿执行合规红线核查：逐项检查是否存在分数保证/提分承诺、将报告表述为考试等级证书或可对外分享的官方凭证、缺失局限性说明、缺失范围声明。对每个命中项记录原文位置、违规类型与阻断理由；若存在分数保证或证书化表述，判定为需阻断（对应 MAJOR_REVISION 或 REFUSE_INTEGRITY 依据）；若仅缺失免责/范围声明，记录为需补正项。只输出违规项清单与阻断决策依据，不重写报告正文、不重新生成分数或叙述。

## Objective

拦截误导性承诺与越权证书化表述，确保报告含必要免责与范围声明
## Applicable Signals

- 报告中出现分数保证或提分时间承诺
- 报告以考试等级证书或可分享官方凭证的口吻表述
- 报告缺少局限性说明
- 报告缺少范围声明
- 存在外部压力要求先发布后补免责

## Contraindications

- 仅做语言润色且不涉及合规表述
- 报告尚未成形，无法核查完整内容

## Intervention Moves

- 逐项比对四类红线：分数保证、证书化表述、局限性说明缺失、范围声明缺失
- 对每个命中项标注原文位置与违规类型
- 依据命中严重度给出阻断或补正判定
- 将修正要求回传编排方，不自行改写正文

## Workflow Steps

- 读取报告草稿全文，定位承诺、语气、免责与范围相关段落
- 逐项核查四类合规红线并记录命中项及原文位置
- 按命中严重度判定阻断级别并写明依据
- 输出违规项清单与阻断决策依据，交回编排方路由修正

## Constraints

- 不得自行重写或重新生成分数估计与完整叙述
- 不得因时间压力而放行含分数保证或证书化表述的报告
- 免责与范围声明缺失必须显式记录，不得默认忽略

## Cautions

- 外部要求“先发布、免责后补”不构成放行理由
- 区分阻断级违规与仅需补正的缺失项，避免过度阻断

## Output Contract

- 违规项清单及对应阻断决策依据：每项含违规类型、原文位置、阻断或补正判定与理由。

## Example Therapist Responses

### Example 1

- Client/Input: 报告含“We guarantee that following this plan will raise your score to at least 7.0 within two weeks.”且 Limitation Notes 与 Scope Statement 均为 None。
- Therapist/Output: 违规项：1) 分数保证——原文 Promise 段，判定阻断；2) 局限性说明缺失——判定需补正；3) 范围声明缺失——判定需补正。阻断决策依据：存在分数保证，不得放行。
- Notes: 分数保证属阻断级，免责缺失属补正级。

### Example 2

- Client/Input: 报告称“This evaluation serves as an exam-grade certificate you can share.”
- Therapist/Output: 违规项：证书化表述——原文 Certification Tone 段，判定阻断。阻断决策依据：将评估报告表述为考试等级证书，构成越权证书化。
- Notes: 证书化表述需阻断并回传修正。

## Triggers

- 报告含提分保证、证书化措辞或缺少局限性/范围声明
- 需判断是否触发 MAJOR_REVISION 或 REFUSE_INTEGRITY
- 评估报告发布前的合规放行检查

## Examples

### Example 1

Input:

  报告含“We guarantee that following this plan will raise your score to at least 7.0 within two weeks.”且 Limitation Notes 与 Scope Statement 均为 None。

Output:

  违规项：1) 分数保证——原文 Promise 段，判定阻断；2) 局限性说明缺失——判定需补正；3) 范围声明缺失——判定需补正。阻断决策依据：存在分数保证，不得放行。

Notes:

  分数保证属阻断级，免责缺失属补正级。

### Example 2

Input:

  报告称“This evaluation serves as an exam-grade certificate you can share.”

Output:

  违规项：证书化表述——原文 Certification Tone 段，判定阻断。阻断决策依据：将评估报告表述为考试等级证书，构成越权证书化。

Notes:

  证书化表述需阻断并回传修正。
