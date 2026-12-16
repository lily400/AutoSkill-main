---
id: "fd510fa8-5082-56fd-9eae-659e2137d3ac"
name: "超目录参数硬失败标记"
description: "在航空需求可行性校验阶段，将超出产品目录上下限的参数（如 PPAX、航程、跑道长度）判定为硬失败，记录具体违规项并生成建议放宽约束的澄清问题。"
version: "0.1.0"
tags:
  - "可行性校验"
  - "目录边界"
  - "硬失败"
  - "澄清问题"
  - "航空需求"
triggers:
  - "参数值超出目录最大或最小值"
  - "需要判断需求是否物理可行"
  - "出现类似 PPAX 超过目录上限、航程超过目录上限、跑道长度低于目录下限的情形"
examples:
  - input: "PPAX = 650（超出目录上限 593）"
    output: "status = HARD_FAIL；hard_violations 记录 PPAX 650 超出目录上限 593；clarification_question 建议放宽 PPAX 约束"
    notes: "越界参数示例"
  - input: "Runway = 850m（低于目录下限 1,000m）"
    output: "status = HARD_FAIL；hard_violations 记录跑道 850m 低于目录下限 1,000m；clarification_question 建议放宽跑道约束"
    notes: "低于下限示例"
---

# 超目录参数硬失败标记

在航空需求可行性校验阶段，将超出产品目录上下限的参数（如 PPAX、航程、跑道长度）判定为硬失败，记录具体违规项并生成建议放宽约束的澄清问题。

## Prompt

当发现需求参数超出产品目录允许的最大值或最小值时，执行本微技能：先将状态置为 HARD_FAIL，再在 hard_violations 中记录具体越界项（参数名、给定值、目录边界），最后生成 clarification_question，向客户建议放宽相应约束。仅处理目录边界越界，不处理逻辑不一致类冲突。

## Objective

识别越界参数并输出硬失败与澄清建议
## Applicable Signals

- 参数值超出目录最大或最小值
- 需要判断需求是否物理可行

## Contraindications

- 参数在目录范围内
- 冲突属于逻辑不一致而非越界

## Intervention Moves

- 将 status 置为 HARD_FAIL
- 在 hard_violations 中记录具体违规项
- 生成 clarification_question 建议放宽约束

## Workflow Steps

- 比对参数值与产品目录上下限，确认越界
- 将 status 置为 HARD_FAIL
- 在 hard_violations 中记录具体违规（参数、给定值、目录边界）
- 生成 clarification_question，建议客户放宽相应约束

## Constraints

- 仅当参数确实超出目录最大或最小值时才标记硬失败
- 不得将逻辑不一致类冲突按本技能处理
- hard_violations 必须记录具体违规项而非笼统描述

## Cautions

- 逻辑不一致类冲突应走软警告路径，不应误判为硬失败
- 澄清问题应聚焦约束放宽，不擅自修改客户给定值

## Output Contract

- 输出 status=HARD_FAIL，hard_violations 记录具体违规项，并生成建议放宽约束的 clarification_question。

## Example Therapist Responses

### Example 1

- Client/Input: PPAX = 650（超出目录上限 593）
- Therapist/Output: status = HARD_FAIL；hard_violations 记录 PPAX 650 超出目录上限 593；clarification_question 建议放宽 PPAX 约束
- Notes: 越界参数示例

### Example 2

- Client/Input: Runway = 850m（低于目录下限 1,000m）
- Therapist/Output: status = HARD_FAIL；hard_violations 记录跑道 850m 低于目录下限 1,000m；clarification_question 建议放宽跑道约束
- Notes: 低于下限示例

## Triggers

- 参数值超出目录最大或最小值
- 需要判断需求是否物理可行
- 出现类似 PPAX 超过目录上限、航程超过目录上限、跑道长度低于目录下限的情形

## Examples

### Example 1

Input:

  PPAX = 650（超出目录上限 593）

Output:

  status = HARD_FAIL；hard_violations 记录 PPAX 650 超出目录上限 593；clarification_question 建议放宽 PPAX 约束

Notes:

  越界参数示例

### Example 2

Input:

  Runway = 850m（低于目录下限 1,000m）

Output:

  status = HARD_FAIL；hard_violations 记录跑道 850m 低于目录下限 1,000m；clarification_question 建议放宽跑道约束

Notes:

  低于下限示例
