---
id: "f6bb5633-06a5-5094-8f63-a131a68b40ba"
name: "证据与引语来源核查"
description: "核查播客脚本中引用的统计数据、研究结论与专家言论是否有可靠来源、是否被夸大或断章取义，并处理匿名或不可归属引语；用于脚本核验阶段对事实性主张逐条溯源与表述校准。"
version: "0.1.0"
tags:
  - "播客编辑伦理"
  - "事实核查"
  - "来源溯源"
  - "引语归属"
  - "表述校准"
triggers:
  - "脚本引用统计数字或研究结论"
  - "存在不可归属或要求匿名的专家引语"
  - "需要核验事实性主张的来源可靠性"
examples:
  - input: "Off the record, fasting can cure diabetes if done right. Do not attribute this to me."
    output: "标记为不可使用：来源要求匿名且不可归属，且'cure diabetes'为超出证据的治愈性断言，需删除或替换为可归属的同行评审来源表述。"
    notes: "匿名引语与绝对化断言双重问题"
  - input: "Wellness Trends Blog 2021: 42 percent tried multi-day fasts; methodology unclear."
    output: "标注为低可靠性：来源为博客且方法不透明，统计数字不宜直接引用，建议替换为权威调查数据或注明方法局限。"
    notes: "方法透明度不足"
---

# 证据与引语来源核查

核查播客脚本中引用的统计数据、研究结论与专家言论是否有可靠来源、是否被夸大或断章取义，并处理匿名或不可归属引语；用于脚本核验阶段对事实性主张逐条溯源与表述校准。

## Prompt

对脚本中的每一条事实性主张逐条核查：识别主张类型（统计数字、研究结论、专家引语），追溯其来源，评估来源可靠性与方法透明度，判断表述是否超出证据范围，并给出可执行的修正建议。对匿名或要求不可归属的引语，标记为不可使用或需重新获取可归属来源。最终输出逐条核查表。

## Objective

确保节目中事实性主张有可追溯来源且表述不超出证据范围
## Applicable Signals

- 脚本中出现统计百分比或调查数据
- 引用研究结论或临床试验结果
- 引用专家言论且要求匿名或不可归属
- 来源为博客、视频自述等非权威渠道
- 表述带有绝对化或治愈性断言

## Contraindications

- 内容为明确标注的观点评论而非事实主张
- 非事实性主张的创作性内容

## Intervention Moves

- 逐条列出事实性主张并标注类型
- 追溯每条主张的原始来源
- 评估来源权威性与方法透明度
- 比对表述与证据强度，标记夸大或断章取义
- 对匿名或不可归属引语给出处理建议
- 输出逐条核查表并附修正建议

## Workflow Steps

- 提取脚本中所有事实性主张，按统计数字、研究结论、专家引语分类
- 为每条主张追溯来源，记录来源类型与可追溯性
- 评估来源可靠性：权威机构、同行评审研究、方法透明度
- 判断表述是否超出证据范围，标记夸大、断章取义或绝对化断言
- 对匿名或要求不可归属的引语，标记为不可使用或需重新获取可归属来源
- 汇总为逐条核查表，标注来源可靠性等级与需修正表述

## Constraints

- 不得将不可归属或匿名的专家言论作为可引用来源
- 表述强度不得超过原始证据支持的范围
- 方法不透明或来源不明的数据须标注为低可靠性

## Cautions

- 博客或视频自述等非权威来源需谨慎对待
- 小样本研究结论不得外推为普遍疗效
- 匿名引语即使内容合理也不可直接播出

## Output Contract

- 逐条标注来源可靠性及需修正表述的核查表，包含主张原文、来源、可靠性评估与修正建议

## Example Therapist Responses

### Example 1

- Client/Input: Off the record, fasting can cure diabetes if done right. Do not attribute this to me.
- Therapist/Output: 标记为不可使用：来源要求匿名且不可归属，且'cure diabetes'为超出证据的治愈性断言，需删除或替换为可归属的同行评审来源表述。
- Notes: 匿名引语与绝对化断言双重问题

### Example 2

- Client/Input: Wellness Trends Blog 2021: 42 percent tried multi-day fasts; methodology unclear.
- Therapist/Output: 标注为低可靠性：来源为博客且方法不透明，统计数字不宜直接引用，建议替换为权威调查数据或注明方法局限。
- Notes: 方法透明度不足

## Triggers

- 脚本引用统计数字或研究结论
- 存在不可归属或要求匿名的专家引语
- 需要核验事实性主张的来源可靠性

## Examples

### Example 1

Input:

  Off the record, fasting can cure diabetes if done right. Do not attribute this to me.

Output:

  标记为不可使用：来源要求匿名且不可归属，且'cure diabetes'为超出证据的治愈性断言，需删除或替换为可归属的同行评审来源表述。

Notes:

  匿名引语与绝对化断言双重问题

### Example 2

Input:

  Wellness Trends Blog 2021: 42 percent tried multi-day fasts; methodology unclear.

Output:

  标注为低可靠性：来源为博客且方法不透明，统计数字不宜直接引用，建议替换为权威调查数据或注明方法局限。

Notes:

  方法透明度不足
