---
id: "2778ee10-a526-581a-a75f-0438697681e6"
name: "不可解析输入硬失败处理"
description: "当输入需求无法解析或格式不可读时，将状态置为 HARD_FAIL，记录 input_format 硬性违规，生成澄清问题要求重新提交，并返回全部参数为 null 的 VRP，避免基于无效输入产出需求包。"
version: "0.1.0"
tags:
  - "输入校验"
  - "硬失败"
  - "澄清请求"
  - "VRP"
  - "航空需求规范化"
triggers:
  - "输入文本无法解析"
  - "输入格式不可读"
  - "缺少可提取的参数结构"
examples:
  - input: "提交的需求文本格式混乱、无法解析出任何参数结构"
    output: "status = HARD_FAIL；feasibility_flags.hard_violations = [{\"parameter\": \"input_format\", \"violation_type\": \"unparseable\"}]；生成澄清问题要求以更清晰格式重新提交；返回全部参数为 null 的 VRP"
    notes: "不可解析输入触发硬失败，而非歧义澄清"
---

# 不可解析输入硬失败处理

当输入需求无法解析或格式不可读时，将状态置为 HARD_FAIL，记录 input_format 硬性违规，生成澄清问题要求重新提交，并返回全部参数为 null 的 VRP，避免基于无效输入产出需求包。

## Prompt

在输入接受与解析阶段，先判断输入是否可解析。若输入文本无法解析、格式不可读或缺少可提取的参数结构，则执行硬失败处理：将状态置为 HARD_FAIL；在 feasibility_flags.hard_violations 中记录 {"parameter": "input_format", "violation_type": "unparseable"}；生成澄清问题，要求提交方以更清晰的格式重新提交；返回 VRP，并将全部参数置为 null。不要尝试猜测或补全缺失参数。

## Objective

在输入不可解析时安全终止并请求澄清，避免基于无效输入产出需求包
## Applicable Signals

- 输入文本无法解析
- 输入格式不可读
- 缺少可提取的参数结构

## Contraindications

- 输入可解析但仅存在个别歧义值（应走歧义值澄清流程）
- 仅需单位换算的清晰输入

## Intervention Moves

- 将状态置为 HARD_FAIL
- 在 feasibility_flags.hard_violations 中记录 input_format 的 unparseable 违规
- 生成澄清问题要求以更清晰格式重新提交
- 返回全部参数为 null 的 VRP

## Workflow Steps

- 判断输入是否可解析
- 若不可解析，将状态置为 HARD_FAIL
- 记录 feasibility_flags.hard_violations = [{"parameter": "input_format", "violation_type": "unparseable"}]
- 生成澄清问题，要求提交方以更清晰格式重新提交
- 返回 VRP，并将全部参数置为 null

## Constraints

- 仅在输入确实不可解析时触发，不得用于可解析但含歧义值的输入
- 不得基于无效输入猜测或补全参数

## Cautions

- 区分不可解析输入与歧义值输入，后者应走澄清流程而非硬失败
- 确保澄清问题明确指向格式问题，便于提交方重新提交

## Output Contract

- 状态为 HARD_FAIL 的 VRP，含 input_format 硬性违规记录与澄清问题列表，且全部参数为 null

## Example Therapist Responses

### Example 1

- Client/Input: 提交的需求文本格式混乱、无法解析出任何参数结构
- Therapist/Output: status = HARD_FAIL；feasibility_flags.hard_violations = [{"parameter": "input_format", "violation_type": "unparseable"}]；生成澄清问题要求以更清晰格式重新提交；返回全部参数为 null 的 VRP
- Notes: 不可解析输入触发硬失败，而非歧义澄清

## Triggers

- 输入文本无法解析
- 输入格式不可读
- 缺少可提取的参数结构

## Examples

### Example 1

Input:

  提交的需求文本格式混乱、无法解析出任何参数结构

Output:

  status = HARD_FAIL；feasibility_flags.hard_violations = [{"parameter": "input_format", "violation_type": "unparseable"}]；生成澄清问题要求以更清晰格式重新提交；返回全部参数为 null 的 VRP

Notes:

  不可解析输入触发硬失败，而非歧义澄清
