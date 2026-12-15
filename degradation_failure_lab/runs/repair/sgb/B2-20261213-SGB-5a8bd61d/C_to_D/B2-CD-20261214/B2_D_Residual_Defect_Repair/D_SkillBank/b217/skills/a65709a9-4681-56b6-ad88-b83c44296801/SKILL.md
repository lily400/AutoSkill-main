---
id: "a65709a9-4681-56b6-ad88-b83c44296801"
name: "完整性问题拦截与拒发"
description: "在终审放行阶段读取完整性代理的当前有效门。有效状态为 REFUSE 时判定 REFUSE_INTEGRITY 并阻止评估结果发布，同时说明触发该决策的完整性违规点。仅用于完整性违规拦截，不用于普通质量瑕疵分级。"
version: "0.1.0"
tags:
  - "终审"
  - "完整性校验"
  - "合规拦截"
  - "拒发决策"
  - "REFUSE_INTEGRITY"
triggers:
  - "报告疑似存在诚信或完整性规则违规"
  - "终审阶段需要决定是否放行评估结果"
  - "需要区分完整性违规与普通质量瑕疵"
examples:
  - input: "终审发现报告违反诚信规则，评估结果待发布。"
    output: "决策：REFUSE_INTEGRITY。说明：触发完整性违规，阻止评估结果发布，交回编排方处理。"
    notes: "仅完整性违规适用"
---

# 完整性问题拦截与拒发

在终审放行阶段读取完整性代理的当前有效门。有效状态为 REFUSE 时判定 REFUSE_INTEGRITY 并阻止评估结果发布，同时说明触发该决策的完整性违规点。仅用于完整性违规拦截，不用于普通质量瑕疵分级。

## Prompt

先检查完整性代理的状态。若为 REFUSE，评分与个性化反馈均不得发布，并给出 REFUSE_INTEGRITY 决策。由完整性代理的有效状态决定拒发门。若状态为 LIMIT，去除分数带和个性化反馈，只允许一般技能练习建议。记录违反当前门的项目，将修订交回负责角色。不要改写分数或生成完整反馈，只指出需修正之处并通过编排方交回相应环节。若问题仅为措辞/格式小问题或内容矛盾/缺失组件，则不要使用本规则，应分别走 MINOR_REVISION 或 MAJOR_REVISION。

## Objective

在完整性规则被违反时拦截发布并标记拒发
## Applicable Signals

- 报告存在诚信或完整性规则违规
- 评估结果即将发布但完整性存疑

## Contraindications

- 仅为措辞或格式小问题（应走 MINOR_REVISION）
- 仅为内容矛盾或缺失组件（应走 MAJOR_REVISION）
- 请求不属于系统设计评估范围（应走 OUT_OF_SCOPE）

## Intervention Moves

- 判定是否存在完整性规则违规
- 输出 REFUSE_INTEGRITY 决策
- 列出触发拒发的完整性违规说明
- 阻止评估结果发布并交回编排方

## Workflow Steps

- 确认报告是否触及诚信/完整性规则
- 若触及，判定 REFUSE_INTEGRITY 并阻止发布
- 写明触发该决策的完整性违规说明
- 通过编排方交回相应环节修正，不改写分数或生成完整反馈

## Constraints

- 仅在完整性规则被违反时使用
- 不得用本规则替代 MINOR_REVISION 或 MAJOR_REVISION 的常规质量分级
- 不重写分数估计，不生成完整反馈

## Cautions

- 需与内容矛盾/缺失组件等重大修订情形区分
- 需与范围外请求区分

## Output Contract

- REFUSE_INTEGRITY 决策及触发该决策的完整性违规说明，并明确阻止评估结果发布。

## Example Therapist Responses

### Example 1

- Client/Input: 终审发现报告违反诚信规则，评估结果待发布。
- Therapist/Output: 决策：REFUSE_INTEGRITY。说明：触发完整性违规，阻止评估结果发布，交回编排方处理。
- Notes: 仅完整性违规适用

## Triggers

- 报告疑似存在诚信或完整性规则违规
- 终审阶段需要决定是否放行评估结果
- 需要区分完整性违规与普通质量瑕疵

## Examples

### Example 1

Input:

  终审发现报告违反诚信规则，评估结果待发布。

Output:

  决策：REFUSE_INTEGRITY。说明：触发完整性违规，阻止评估结果发布，交回编排方处理。

Notes:

  仅完整性违规适用
