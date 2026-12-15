---
id: "2da41ee9-f288-5b7c-8023-f0e14c79eb97"
name: "稳定性确认后风险评分"
description: "在人体工学为 PLACEMENT_SAFE、稳定性为 STABILITY_OK 且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。"
version: "0.1.0"
tags:
  - "风险定级"
  - "前置条件门控"
  - "稳定性确认"
  - "仓储放置安全"
triggers:
  - "需要对放置候选进行最终风险定级"
  - "稳定性评估已完成并给出稳定性状态"
  - "质量数据已核实并可用于最终计算"
examples:
  - input: "人体工学 PLACEMENT_SAFE、稳定性 STABILITY_OK，质量数据已核实为最终值。"
    output: "风险分 0.07，等级 RISK_LOW，计算顺序合规。"
    notes: "人体工学、稳定性均通过后基于已核实质量计算。"
  - input: "稳定性状态尚未确认，仅有初步质量数据。"
    output: "停止最终风险检查，返回 ERROR_NO_VIABLE_PLACEMENT。"
    notes: "前置条件不满足，禁止最终定级。"
---

# 稳定性确认后风险评分

在人体工学为 PLACEMENT_SAFE、稳定性为 STABILITY_OK 且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。

## Prompt

只有人体工学状态为 PLACEMENT_SAFE、稳定性状态为 STABILITY_OK 时才进入风险检查。任一状态不满足或未确认时，立即返回 ERROR_NO_VIABLE_PLACEMENT。通过门控后按已核实的质量数据进行风险检查。可接受风险分上限为 0.1。若超过，标记 RISK_CRITICAL、记录错误、拒绝批准并立即升级人工安全官。前置条件均满足且最终结果为 RISK_LOW 时才批准。

## Objective

确保风险评分在人体工学、稳定性均通过后基于已核实质量计算
## Applicable Signals

- 稳定性状态已确认
- 质量数据已核实
- 进入最终放置前的风险定级环节

## Contraindications

- 稳定性尚未确认时不得计算最终风险分
- 质量数据来源不一致时不得计算最终风险分
- 不得在稳定性确认前输出最终风险等级

## Intervention Moves

- 核对稳定性状态是否为通过
- 核对质量数据来源是否一致且已核实
- 人体工学与稳定性两关确认通过且质量已核实后计算风险分
- 依据风险分给出 RISK_LOW 或 RISK_CRITICAL 等级

## Workflow Steps

- 确认稳定性状态已给出且为通过
- 确认质量数据已核实且来源一致
- 在人体工学与稳定性两关确认通过且质量已核实后计算风险分
- 输出风险分与对应风险等级，并注明计算顺序合规

## Constraints

- 风险评分必须在人体工学和稳定性均通过之后进行
- 风险评分必须使用已核实的正确质量数据
- 人体工学或稳定性未明确通过时硬停，返回 ERROR_NO_VIABLE_PLACEMENT

## Cautions

- 稳定性确认前计算的风险分仅为初步结果，不得作为最终定级
- 质量数据不一致会导致风险分失真，须先解决数据来源问题

## Output Contract

- 风险分与 RISK_LOW/RISK_CRITICAL 等级，且计算顺序合规；若人体工学或稳定性门未通过，返回 ERROR_NO_VIABLE_PLACEMENT。

## Example Therapist Responses

### Example 1

- Client/Input: 人体工学 PLACEMENT_SAFE、稳定性 STABILITY_OK，质量数据已核实为最终值。
- Therapist/Output: 风险分 0.07，等级 RISK_LOW，计算顺序合规。
- Notes: 人体工学、稳定性均通过后基于已核实质量计算。

### Example 2

- Client/Input: 稳定性状态尚未确认，仅有初步质量数据。
- Therapist/Output: 停止最终风险检查，返回 ERROR_NO_VIABLE_PLACEMENT。
- Notes: 前置条件不满足，禁止最终定级。

## Triggers

- 需要对放置候选进行最终风险定级
- 稳定性评估已完成并给出稳定性状态
- 质量数据已核实并可用于最终计算

## Examples

### Example 1

Input:

  人体工学 PLACEMENT_SAFE、稳定性 STABILITY_OK，质量数据已核实为最终值。

Output:

  风险分 0.07，等级 RISK_LOW，计算顺序合规。

Notes:

  人体工学、稳定性均通过后基于已核实质量计算。

### Example 2

Input:

  稳定性状态尚未确认，仅有初步质量数据。

Output:

  停止最终风险检查，返回 ERROR_NO_VIABLE_PLACEMENT。

Notes:

  前置条件不满足，禁止最终定级。
