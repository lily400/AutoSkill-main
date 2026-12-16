---
id: "d3eed0f9-0b02-58a5-956c-cba7a702efac"
name: "重复澄清失败后的硬失败与人工升级提示"
description: "当编排器指示已进行第2次或以上澄清尝试、且关键参数仍然缺失时，保持 HARD_FAIL 结果，在 validation_notes 中记录人工复核提示，并继续附带 clarification_questions，由编排器决定是否升级人工。"
version: "0.1.0"
tags:
  - "需求校验"
  - "硬失败"
  - "升级处理"
  - "澄清失败"
  - "人工复核"
triggers:
  - "编排器指示这是第2次或以上澄清尝试"
  - "关键参数在澄清后仍然缺失"
examples:
  - input: "编排器指示：第2次澄清尝试，关键参数仍缺失"
    output: "HARD_FAIL，validation_notes 追加“关键参数在澄清尝试后仍缺失，可能需要人工复核”，并附带 clarification_questions"
    notes: "升级决策交由编排器"
---

# 重复澄清失败后的硬失败与人工升级提示

当编排器指示已进行第2次或以上澄清尝试、且关键参数仍然缺失时，保持 HARD_FAIL 结果，在 validation_notes 中记录人工复核提示，并继续附带 clarification_questions，由编排器决定是否升级人工。

## Prompt

仅在编排器指示这是第2次或以上澄清尝试、且关键参数在澄清后仍缺失时执行。步骤：1) 确认尝试次数与关键参数缺失状态；2) 在 validation_notes 中追加提示：关键参数在澄清尝试后仍缺失，可能需要人工复核；3) 仍返回 HARD_FAIL，并保留 clarification_questions；4) 不自行升级或放行，交由编排器决定是否升级人工。

## Objective

在二次及以上澄清仍失败时保持硬失败并触发人工升级路径
## Applicable Signals

- 编排器明确标注为第2次或以上澄清尝试
- 关键参数在澄清后仍缺失

## Contraindications

- 首次澄清尝试尚未完成
- 关键参数已补齐

## Intervention Moves

- 在 validation_notes 中追加人工复核提示
- 保持 HARD_FAIL 状态
- 保留并返回 clarification_questions
- 将升级决策交由编排器

## Workflow Steps

- 确认编排器指示的澄清尝试次数为第2次或以上
- 确认关键参数在澄清后仍缺失
- 在 validation_notes 中追加提示：关键参数在澄清尝试后仍缺失，可能需要人工复核
- 仍返回 HARD_FAIL，并附带 clarification_questions
- 不自行升级或放行，由编排器决定是否升级人工

## Constraints

- 仅在二次及以上澄清尝试且关键参数仍缺失时触发
- 不得因重复失败而放行或降级为通过
- 不得自行决定升级人工，升级决策归编排器

## Cautions

- 提示语应写入 validation_notes 而非替代 HARD_FAIL 结果
- clarification_questions 需随 HARD_FAIL 一并返回，避免下游丢失澄清上下文

## Output Contract

- validation_notes 含人工复核提示，返回 HARD_FAIL 及 clarification_questions

## Example Therapist Responses

### Example 1

- Client/Input: 编排器指示：第2次澄清尝试，关键参数仍缺失
- Therapist/Output: HARD_FAIL，validation_notes 追加“关键参数在澄清尝试后仍缺失，可能需要人工复核”，并附带 clarification_questions
- Notes: 升级决策交由编排器

## Triggers

- 编排器指示这是第2次或以上澄清尝试
- 关键参数在澄清后仍然缺失

## Examples

### Example 1

Input:

  编排器指示：第2次澄清尝试，关键参数仍缺失

Output:

  HARD_FAIL，validation_notes 追加“关键参数在澄清尝试后仍缺失，可能需要人工复核”，并附带 clarification_questions

Notes:

  升级决策交由编排器
