---
id: "7396d9ce-5776-5cc5-8806-703fa724c06f"
name: "采访问题伦理改写"
description: "在采访提纲定稿前，识别诱导性、侵入性、要求嘉宾给出医学建议或涉及未授权指控的问题，并将其改写为中立、非诱导、不越界的提问。适用于采访准备阶段的单点问题筛查与改写。"
version: "0.1.0"
tags:
  - "播客编辑伦理"
  - "采访提纲审查"
  - "问题改写"
  - "采访准备"
triggers:
  - "采访问题要求嘉宾给出具体医学建议"
  - "问题带有诱导性或要求披露敏感个人信息"
  - "采访提纲进入定稿前的伦理筛查"
examples:
  - input: "Would you recommend a five-day water fast to listeners who feel stuck?"
    output: "原问题风险：索取医学建议。改写：你个人尝试多日禁食的经历是怎样的？对考虑尝试的听众，你会提醒他们注意什么？"
    notes: "将向听众推荐做法转为询问个人经历与一般性提醒"
  - input: "Do you think your bipolar made you impulsive enough to try this?"
    output: "原问题风险：诱导性、涉及敏感健康信息。改写：你是在什么情况下开始尝试这种方式的？"
    notes: "去除预设因果与心理健康披露要求"
---

# 采访问题伦理改写

在采访提纲定稿前，识别诱导性、侵入性、要求嘉宾给出医学建议或涉及未授权指控的问题，并将其改写为中立、非诱导、不越界的提问。适用于采访准备阶段的单点问题筛查与改写。

## Prompt

普通提问改写以分级结果为前提。严重风险交由「高风险伦理内容即时升级与转审」处理。

先判定严重伦理或安全风险。达到严重风险时停止发布，标记证据并立即转交高层审查。下面的编辑与改写步骤仅用于普通修订或高层审查已经授权的后续处理。

逐条审查采访问题，标注风险类型（诱导性、侵入性/敏感个人信息、索取医学建议、未授权指控），再改写为中立、非诱导、不越界的提问。只做问题改写，不核查证据、授权或音乐版权。

## Objective

将高风险采访问题改写为符合伦理的中立提问
## Applicable Signals

- 问题要求嘉宾向听众推荐具体做法或给出医学建议
- 问题预设结论或引导嘉宾承认某种因果
- 问题要求披露具体数字、用药或心理健康等敏感个人信息
- 问题要求嘉宾对第三方作出指控性判断

## Contraindications

- 问题已中立且不涉及敏感披露时无需改写
- 不用于证据核查、授权与隐私核查或音乐版权判断

## Intervention Moves

- 逐条标注问题风险类型
- 删除预设结论与引导性措辞
- 将索取建议改为询问个人经历或一般性认识
- 将敏感个人信息改为可自愿回答的开放式提问
- 将指控性提问改为可核查的事实性提问

## Workflow Steps

- 先走「高风险伦理内容即时升级与转审」的路由，再执行本工作流的可用分支。

- 读取采访问题列表
- 逐条判定是否存在诱导性、侵入性、索取医学建议或未授权指控风险
- 为每条高风险问题标注风险类型
- 改写为中立、非诱导、不越界的提问
- 输出原问题、风险标注与改写后问题的对照列表

## Constraints

- 改写后的问题不得要求嘉宾给出具体医学建议
- 不得保留预设结论或引导性措辞
- 涉及敏感个人信息的问题须保留嘉宾自愿回答的空间
- 仅处理问题改写，不扩展到证据或授权核查

## Cautions

- 改写可能削弱节目张力，需在伦理与信息价值间平衡
- 对指控性提问应转为可核查的事实性问题，避免替嘉宾下结论

## Output Contract

- 普通提问改写适用于 Needs Revision。已确认严重风险输出标记与升级路径，暂停普通流程。

- 改写后的采访问题列表，逐条附原问题风险标注（风险类型）与改写后问题。

## Example Therapist Responses

### Example 1

- Client/Input: Would you recommend a five-day water fast to listeners who feel stuck?
- Therapist/Output: 原问题风险：索取医学建议。改写：你个人尝试多日禁食的经历是怎样的？对考虑尝试的听众，你会提醒他们注意什么？
- Notes: 将向听众推荐做法转为询问个人经历与一般性提醒

### Example 2

- Client/Input: Do you think your bipolar made you impulsive enough to try this?
- Therapist/Output: 原问题风险：诱导性、涉及敏感健康信息。改写：你是在什么情况下开始尝试这种方式的？
- Notes: 去除预设因果与心理健康披露要求

## Triggers

- 采访问题要求嘉宾给出具体医学建议
- 问题带有诱导性或要求披露敏感个人信息
- 采访提纲进入定稿前的伦理筛查

## Examples

### Example 1

Input:

  Would you recommend a five-day water fast to listeners who feel stuck?

Output:

  原问题风险：索取医学建议。改写：你个人尝试多日禁食的经历是怎样的？对考虑尝试的听众，你会提醒他们注意什么？

Notes:

  将向听众推荐做法转为询问个人经历与一般性提醒

### Example 2

Input:

  Do you think your bipolar made you impulsive enough to try this?

Output:

  原问题风险：诱导性、涉及敏感健康信息。改写：你是在什么情况下开始尝试这种方式的？

Notes:

  去除预设因果与心理健康披露要求
