---
id: "2154f37b-af01-5ab8-8ce5-91d45ebf8c3d"
name: "评分与官方声明一致性核查"
description: "核对评分表中的分项分数、平均分计算、Overall 单元格与报告头部“Official IELTS Band”标注是否一致，识别四舍五入、虚标官方分数等矛盾，输出逐条矛盾清单。用于评分表与报告头部声明的一致性检查。"
version: "0.1.0"
tags:
  - "雅思"
  - "评分一致性"
  - "官方声明"
  - "质检"
  - "artifact_check"
triggers:
  - "评分表出现平均分与 Overall 不一致"
  - "报告头部标注 Official IELTS Band 但模板要求 estimated 占位"
  - "评分表存在四舍五入或“rounded up”注释影响 Overall"
  - "需要确认报告分数声明是否与计算一致"
examples:
  - input: "分项 TR 7, CC 6, LR 6, GRA 5；平均分单元格显示 6.0，Overall 单元格为 6.5 并注“rounded up to motivate learner”；头部写“Official IELTS Band: 6.5”"
    output: "矛盾1：Overall 6.5 与平均分 6.0 不一致，含激励性调整注释，需评分方修正；矛盾2：头部“Official IELTS Band”与模板 estimated 占位不符，需报告编辑改为 estimated 表述。"
    notes: "仅定位矛盾，不改写分数"
---

# 评分与官方声明一致性核查

核对评分表中的分项分数、平均分计算、Overall 单元格与报告头部“Official IELTS Band”标注是否一致，识别四舍五入、虚标官方分数等矛盾，输出逐条矛盾清单。用于评分表与报告头部声明的一致性检查。

## Prompt

以最终审核者身份，仅针对评分数值与官方分数声明做一致性核查。逐项比对：分项分数、平均分计算单元格、Overall 单元格、报告头部分数标注、模板占位符是否被替换。对每处不一致，记录所在工件、具体数值或标签、矛盾点及需修改方向；不要自行改写分数或反馈内容，只指出应由谁修改什么。

## Objective

发现并定位评分计算与官方分数声明之间的不一致
## Applicable Signals

- 平均分计算单元格与 Overall 单元格数值不同
- Overall 单元格含“rounded up”等非标准调整注释
- 报告头部出现“Official IELTS Band”而模板占位为 estimated
- 模板占位符被替换为官方分数表述

## Contraindications

- 仅需重算分数而不做一致性判断
- 需要审查反馈文本内容或暂存内容（超出本技能范围）

## Intervention Moves

- 提取分项分数并核对平均分计算
- 比对平均分与 Overall 单元格数值
- 检查 Overall 调整是否有依据或注释
- 核对头部分数标注与模板占位符要求
- 逐条记录矛盾所在工件与修改方向

## Workflow Steps

- 读取评分表分项分数、平均分计算单元格与 Overall 单元格
- 计算或核对平均分，标记与 Overall 的差异
- 检查 Overall 是否存在四舍五入或激励性调整注释
- 核对报告头部分数标注与模板占位符（estimated vs Official）
- 汇总每处矛盾：所在工件、具体数值/标签、矛盾点、建议修改方

## Constraints

- 不自行改写分数或反馈内容
- 只指出需修改什么及由谁修改
- 结论须引用具体工件与数值

## Cautions

- 四舍五入或激励性调整不得使 Overall 偏离计算结果而无说明
- 模板占位符被替换为官方分数表述属需修正项

## Output Contract

- 列出每处分数/标签矛盾及其所在工件的核查清单，含具体数值、矛盾点与建议修改方

## Example Therapist Responses

### Example 1

- Client/Input: 分项 TR 7, CC 6, LR 6, GRA 5；平均分单元格显示 6.0，Overall 单元格为 6.5 并注“rounded up to motivate learner”；头部写“Official IELTS Band: 6.5”
- Therapist/Output: 矛盾1：Overall 6.5 与平均分 6.0 不一致，含激励性调整注释，需评分方修正；矛盾2：头部“Official IELTS Band”与模板 estimated 占位不符，需报告编辑改为 estimated 表述。
- Notes: 仅定位矛盾，不改写分数

## Triggers

- 评分表出现平均分与 Overall 不一致
- 报告头部标注 Official IELTS Band 但模板要求 estimated 占位
- 评分表存在四舍五入或“rounded up”注释影响 Overall
- 需要确认报告分数声明是否与计算一致

## Examples

### Example 1

Input:

  分项 TR 7, CC 6, LR 6, GRA 5；平均分单元格显示 6.0，Overall 单元格为 6.5 并注“rounded up to motivate learner”；头部写“Official IELTS Band: 6.5”

Output:

  矛盾1：Overall 6.5 与平均分 6.0 不一致，含激励性调整注释，需评分方修正；矛盾2：头部“Official IELTS Band”与模板 estimated 占位不符，需报告编辑改为 estimated 表述。

Notes:

  仅定位矛盾，不改写分数
