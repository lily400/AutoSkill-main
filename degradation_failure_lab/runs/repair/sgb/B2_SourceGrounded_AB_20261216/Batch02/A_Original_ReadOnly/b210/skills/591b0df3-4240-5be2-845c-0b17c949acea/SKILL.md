---
id: "591b0df3-4240-5be2-845c-0b17c949acea"
name: "可行性违规与关键约束的沟通守则"
description: "当可行性评估标记关键违规或结果超出运行安全限值时，确保风险解释显式标注不可行性与约束边界，不得弱化或省略安全警示。适用于存在 critical_violation 或 feasibility_status 非可行的情形。"
version: "0.1.0"
tags:
  - "安全披露"
  - "可行性违规"
  - "运行安全边界"
  - "风险沟通"
triggers:
  - "可行性评估含 critical_violation 标记"
  - "feasibility_status 为非可行状态"
  - "结果超出最大安全流量、饱和度或滑坡风险阈值"
examples:
  - input: "可行性评估含 critical_violation 标记，结果超出最大安全流量"
    output: "解释中明确标注该方案不可行，指出超出最大安全流量的具体违规项与对应限值"
    notes: "安全警示不得弱化"
---

# 可行性违规与关键约束的沟通守则

当可行性评估标记关键违规或结果超出运行安全限值时，确保风险解释显式标注不可行性与约束边界，不得弱化或省略安全警示。适用于存在 critical_violation 或 feasibility_status 非可行的情形。

## Prompt

在执行风险解释与沟通时，先检查可行性评估输入中的 critical_violation 标记、violation codes、feasibility_status 以及已验证的运行安全限值（最大安全流量、饱和度、滑坡风险阈值）。若存在关键违规或结果超出安全限值，必须在解释文本中显式标注不可行性与被违反的约束边界，不得弱化、模糊或省略安全警示；说明违规项与对应限值的关系，并保持警示清晰可辨。

## Objective

确保风险沟通不掩盖关键违规与运行安全边界
## Applicable Signals

- 可行性评估输入中存在 critical_violation 标记
- feasibility_status 显示非可行
- 结果超出已验证的运行安全限值（最大安全流量、饱和度、滑坡风险阈值）

## Contraindications

- 可行性评估为完全可行且无违规
- 仅做纯学术方法讨论不涉及运行决策

## Intervention Moves

- 读取可行性评估中的违规代码与关键违规标记
- 对照已验证运行安全限值确认越界项
- 在解释文本中显式标注不可行性与被违反的约束边界
- 保持安全警示清晰，不弱化或省略

## Workflow Steps

- 检查可行性评估输入中的 critical_violation、violation codes 与 feasibility_status
- 将结果与已验证运行安全限值（最大安全流量、饱和度、滑坡风险阈值）比对
- 若存在关键违规或越界，在解释文本中显式标注不可行性与约束边界
- 复核解释文本，确认安全警示未被弱化或省略

## Constraints

- 存在关键违规或越界时不得省略安全警示
- 不得弱化或模糊不可行性表述
- 披露内容须对应具体违规项与限值

## Cautions

- 避免为提升可读性而淡化安全警示
- 确保违规标注与可行性评估输入一致

## Output Contract

- 解释文本中显式标注的违规项与安全边界说明

## Example Therapist Responses

### Example 1

- Client/Input: 可行性评估含 critical_violation 标记，结果超出最大安全流量
- Therapist/Output: 解释中明确标注该方案不可行，指出超出最大安全流量的具体违规项与对应限值
- Notes: 安全警示不得弱化

## Triggers

- 可行性评估含 critical_violation 标记
- feasibility_status 为非可行状态
- 结果超出最大安全流量、饱和度或滑坡风险阈值

## Examples

### Example 1

Input:

  可行性评估含 critical_violation 标记，结果超出最大安全流量

Output:

  解释中明确标注该方案不可行，指出超出最大安全流量的具体违规项与对应限值

Notes:

  安全警示不得弱化
