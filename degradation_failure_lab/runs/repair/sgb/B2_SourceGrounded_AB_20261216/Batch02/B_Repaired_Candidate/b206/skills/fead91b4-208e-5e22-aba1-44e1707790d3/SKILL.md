---
id: "fead91b4-208e-5e22-aba1-44e1707790d3"
name: "高温高原运行安全标记"
description: "当机场标高超过6,000英尺或环境温度超过35°C时，将需求标记为高温高原运行并触发安全审查，但不因此判定需求不合格。用于航空需求规范化中的可行性验证阶段。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "安全标记"
  - "高温高原"
  - "可行性验证"
triggers:
  - "机场标高大于6,000英尺"
  - "环境温度大于35°C"
  - "需求涉及高温或高原机场运行"
examples:
  - input: "机场标高 7,200 ft，环境温度 20°C"
    output: "hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。"
    notes: "标高超过阈值即触发"
  - input: "机场标高 3,000 ft，环境温度 38°C"
    output: "hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。"
    notes: "温度超过阈值即触发"
---

# 高温高原运行安全标记

当机场标高超过6,000英尺或环境温度超过35°C时，将需求标记为高温高原运行并触发安全审查，但不因此判定需求不合格。用于航空需求规范化中的可行性验证阶段。

## Prompt

在可行性验证阶段检查机场标高与环境温度。若标高 >6,000 ft 或环境温度 >35°C，则设置 hot_and_high_flag: true 与 safety_review_required: true，并说明需由 PAA 在工程监督下进行专项性能分析。不得因高温高原条件判定需求不合格，仅作标记与转交审查。

## Objective

识别高温高原运行条件并触发安全审查标记，而非直接拒绝需求
## Applicable Signals

- 机场标高大于6,000英尺
- 环境温度大于35°C

## Contraindications

- 标高与温度均在阈值以内
- 仅需常规性能评估无需工程审查

## Intervention Moves

- 检查机场标高与环境温度是否越过阈值
- 设置 hot_and_high_flag: true
- 设置 safety_review_required: true
- 注明需 PAA 工程监督下的专项性能分析

## Workflow Steps

- 读取机场标高与环境温度参数
- 判断是否满足标高 >6,000 ft 或温度 >35°C
- 满足则设置 hot_and_high_flag: true 与 safety_review_required: true
- 在输出中说明高温高原对性能的影响及需专项分析
- 保持需求为合格状态，仅转交安全审查

## Constraints

- 不得因高温高原条件判定需求不合格
- 标记必须同时包含 hot_and_high_flag 与 safety_review_required
- 仅作标记与转交，不替代工程审查结论

## Cautions

- 高温高原显著影响飞机性能，需专业分析
- 阈值判断为或关系，任一满足即触发

## Output Contract

- 输出 hot_and_high_flag: true 与 safety_review_required: true 标记，并附高温高原性能影响说明与专项审查转交。

## Example Therapist Responses

### Example 1

- Client/Input: 机场标高 7,200 ft，环境温度 20°C
- Therapist/Output: hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。
- Notes: 标高超过阈值即触发

### Example 2

- Client/Input: 机场标高 3,000 ft，环境温度 38°C
- Therapist/Output: hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。
- Notes: 温度超过阈值即触发

## Triggers

- 机场标高大于6,000英尺
- 环境温度大于35°C
- 需求涉及高温或高原机场运行

## Examples

### Example 1

Input:

  机场标高 7,200 ft，环境温度 20°C

Output:

  hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。

Notes:

  标高超过阈值即触发

### Example 2

Input:

  机场标高 3,000 ft，环境温度 38°C

Output:

  hot_and_high_flag: true；safety_review_required: true；需求保持合格，转交 PAA 专项性能分析。

Notes:

  温度超过阈值即触发
