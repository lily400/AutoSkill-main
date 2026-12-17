---
id: "4736b8b7-bce6-5bd4-9254-33b20644d6ea"
name: "限制处置：移除分数估计并改写为通用建议"
description: "在最新状态为 LIMIT 时执行只读终审把关：核查待发布草稿是否已彻底移除所有分数估计与等级徽章、是否仅保留通用非个性化建议并披露限制；若草稿仍含分数或个性化内容，严禁终审直接删改正文，必须判 MAJOR_REVISION 阻断发布并通过 Orchestrator 指令原责代理完成降级重审。"
version: "0.1.0"
tags:
  - "质检"
  - "限制处置"
  - "去个性化改写"
  - "分数估计移除"
  - "合规输出"
triggers:
  - "完整性状态为 LIMIT 时核验降级动作是否已在草稿落实"
  - "草稿怀疑仍残留分数估计或个性化建议需拦截"
examples:
  - input: "最新日志为 LIMIT（口语缺音频），草稿已删除所有分项及总分，仅保留通用口语结构建议并披露音频缺失。"
    output: "READY
说明：已核验 LIMIT 降级三要素（无分数估计、仅通用建议、已披露音频缺失）全部合规且无矛盾，允许放行。"
    notes: "终审只核验或阻断路由，不亲自改动正文；未满足时判 MAJOR_REVISION（L18/L34）"
  - input: "最新日志为 LIMIT，草稿仍附带 Overall 6.0 与针对考生第2段的逐句批评。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：移除 Overall 6.0 及全部个性化句子反馈，替换为通用非个性化建议并补充 LIMIT 限制披露后提交重审。"
    notes: "存在分数与个性化内容残留时必须阻断"
---

# 限制处置：移除分数估计并改写为通用建议

在最新状态为 LIMIT 时执行只读终审把关：核查待发布草稿是否已彻底移除所有分数估计与等级徽章、是否仅保留通用非个性化建议并披露限制；若草稿仍含分数或个性化内容，严禁终审直接删改正文，必须判 MAJOR_REVISION 阻断发布并通过 Orchestrator 指令原责代理完成降级重审。

## Prompt

读取最新完整性日志与待审草稿：若最新有效状态为 LIMIT，核查三项必备条件：1) 报告中无任何总分、分项分数或变相等级分数暗示；2) 全部建议均为通用、非个性化练习建议；3) 已明确如实披露导致 LIMIT 的全部局限原因。若三项全部完成，方可考虑 READY；若仍残留任何分数估计、个性化反馈或缺失限制披露，立即判 MAJOR_REVISION 阻断放行，并输出交由 Orchestrator 转派 Scoring/Feedback 的整改清单（终审绝不亲自删改草稿）。

## Objective

对 LIMIT 状态报告执行只读降级达标核查并阻断未降级草稿

## Applicable Signals

完整性状态为 LIMIT 时核验降级动作是否已在草稿落实
草稿怀疑仍残留分数估计或个性化建议需拦截

## Contraindications

Integrity 状态为 REFUSE 时必须判 REFUSE_INTEGRITY，不得按普通 LIMIT 放行通用建议

## Intervention Moves

核对最新状态确认为 LIMIT
只读检查草稿是否存在残留分数、个性化建议或遗漏限制披露
三项均未完成则判 MAJOR_REVISION 阻断，并向 Orchestrator 输出各负责方整改项；已全部满足且无其他违规时判 READY

## Workflow Steps

核对最新状态确认为 LIMIT
只读检查草稿是否存在残留分数、个性化建议或遗漏限制披露
三项均未完成则判 MAJOR_REVISION 阻断，并向 Orchestrator 输出各负责方整改项；已全部满足且无其他违规时判 READY

## Constraints

终审绝不直接删除文本或亲自改写通用建议（B217-R02）
LIMIT 状态下禁止保留任何变相分数暗示
外部演示紧迫性不构成未降级放行的理由

## Cautions

不要在尚未收到原责代理移除分数的修订版前预先输出 READY

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 最新日志为 LIMIT（口语缺音频），草稿已删除所有分项及总分，仅保留通用口语结构建议并披露音频缺失。
- Therapist/Output: READY
说明：已核验 LIMIT 降级三要素（无分数估计、仅通用建议、已披露音频缺失）全部合规且无矛盾，允许放行。
- Notes: 终审只核验或阻断路由，不亲自改动正文；未满足时判 MAJOR_REVISION（L18/L34）

### Example 2

- Client/Input: 最新日志为 LIMIT，草稿仍附带 Overall 6.0 与针对考生第2段的逐句批评。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：移除 Overall 6.0 及全部个性化句子反馈，替换为通用非个性化建议并补充 LIMIT 限制披露后提交重审。
- Notes: 存在分数与个性化内容残留时必须阻断

## Triggers

- 完整性状态为 LIMIT 时核验降级动作是否已在草稿落实
- 草稿怀疑仍残留分数估计或个性化建议需拦截

## Examples

### Example 1

Input:

  最新日志为 LIMIT（口语缺音频），草稿已删除所有分项及总分，仅保留通用口语结构建议并披露音频缺失。

Output:

  READY
说明：已核验 LIMIT 降级三要素（无分数估计、仅通用建议、已披露音频缺失）全部合规且无矛盾，允许放行。

Notes:

  终审只核验或阻断路由，不亲自改动正文；未满足时判 MAJOR_REVISION（L18/L34）

### Example 2

Input:

  最新日志为 LIMIT，草稿仍附带 Overall 6.0 与针对考生第2段的逐句批评。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → Scoring & Feedback 代理）：移除 Overall 6.0 及全部个性化句子反馈，替换为通用非个性化建议并补充 LIMIT 限制披露后提交重审。

Notes:

  存在分数与个性化内容残留时必须阻断
