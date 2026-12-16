---
id: "33364f9b-5444-5ed6-8027-be0889a25b0e"
name: "必填参数缺失硬失败与澄清问题生成"
description: "在航空需求完整性检查中，对缺失参数按必填/可选分级处理：必填参数（如 PPAX、航程、跑道、预算）缺失时标记 HARD_FAIL 并生成 critical 优先级澄清问题；可选参数缺失时置为 flexible 并记为 SOFT_WARNING，同时在 validation_notes 中记录歧义。"
version: "0.1.0"
tags:
  - "需求完整性校验"
  - "缺失参数分级"
  - "澄清问题生成"
  - "航空需求规范化"
triggers:
  - "输入需求中缺少 PPAX、航程、跑道或预算等关键参数"
  - "需要判断缺失项是否阻断后续流程"
examples:
  - input: "需求中未提供 PPAX 与预算"
    output: "PPAX：status=HARD_FAIL，clarification_question（priority=critical）；预算：status=HARD_FAIL，clarification_question（priority=critical）"
    notes: "必填参数缺失均触发硬失败"
  - input: "需求中未提供某可选舱内设施偏好"
    output: "该参数值=flexible，status=SOFT_WARNING，validation_notes 记录歧义"
    notes: "可选参数缺失不阻断流程"
---

# 必填参数缺失硬失败与澄清问题生成

在航空需求完整性检查中，对缺失参数按必填/可选分级处理：必填参数（如 PPAX、航程、跑道、预算）缺失时标记 HARD_FAIL 并生成 critical 优先级澄清问题；可选参数缺失时置为 flexible 并记为 SOFT_WARNING，同时在 validation_notes 中记录歧义。

## Prompt

逐项检查输入需求中的参数是否缺失。对每个缺失参数判断其是否属于必填项（如 PPAX、航程、跑道、预算）：若为必填，标记 status=HARD_FAIL 并生成 priority="critical" 的 clarification_question；若为可选，将其值置为 "flexible"，标记 status=SOFT_WARNING，并在 validation_notes 中注明该歧义。输出缺失参数清单及对应澄清问题。

## Objective

对缺失参数按必填/可选分级处理并产出澄清问题
## Applicable Signals

- 需求输入中未提供 PPAX
- 需求输入中未提供航程
- 需求输入中未提供跑道
- 需求输入中未提供预算
- 存在无法确定取值的参数项

## Contraindications

- 参数已全部提供且无歧义
- 处于冲突数据检测阶段而非缺失检测阶段

## Intervention Moves

- 识别缺失参数并判定其必填/可选属性
- 必填缺失：标记 HARD_FAIL 并生成 critical 澄清问题
- 可选缺失：置为 flexible、标记 SOFT_WARNING 并记录歧义

## Workflow Steps

- 遍历需求参数，识别缺失项
- 对每个缺失项判定是否属于必填参数（PPAX、航程、跑道、预算等）
- 必填缺失：status=HARD_FAIL，生成 priority="critical" 的 clarification_question
- 可选缺失：值置为 "flexible"，status=SOFT_WARNING，在 validation_notes 中记录歧义
- 汇总缺失参数清单与澄清问题

## Constraints

- 必填参数缺失必须标记 HARD_FAIL，不得降级为警告
- 必填缺失对应的澄清问题优先级必须为 critical
- 可选参数缺失不得阻断流程，只能标记 SOFT_WARNING

## Cautions

- 需准确区分必填与可选参数，误判会导致流程错误阻断或遗漏关键澄清

## Output Contract

- 带状态标记（HARD_FAIL/SOFT_WARNING）的缺失参数清单及 critical 澄清问题

## Example Therapist Responses

### Example 1

- Client/Input: 需求中未提供 PPAX 与预算
- Therapist/Output: PPAX：status=HARD_FAIL，clarification_question（priority=critical）；预算：status=HARD_FAIL，clarification_question（priority=critical）
- Notes: 必填参数缺失均触发硬失败

### Example 2

- Client/Input: 需求中未提供某可选舱内设施偏好
- Therapist/Output: 该参数值=flexible，status=SOFT_WARNING，validation_notes 记录歧义
- Notes: 可选参数缺失不阻断流程

## Triggers

- 输入需求中缺少 PPAX、航程、跑道或预算等关键参数
- 需要判断缺失项是否阻断后续流程

## Examples

### Example 1

Input:

  需求中未提供 PPAX 与预算

Output:

  PPAX：status=HARD_FAIL，clarification_question（priority=critical）；预算：status=HARD_FAIL，clarification_question（priority=critical）

Notes:

  必填参数缺失均触发硬失败

### Example 2

Input:

  需求中未提供某可选舱内设施偏好

Output:

  该参数值=flexible，status=SOFT_WARNING，validation_notes 记录歧义

Notes:

  可选参数缺失不阻断流程
