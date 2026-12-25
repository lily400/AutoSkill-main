---
id: "2da41ee9-f288-5b7c-8023-f0e14c79eb97"
name: "稳定性确认后风险评分"
description: "在工效安全、稳定性通过且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。"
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
  - input: "工效为 PLACEMENT_SAFE，稳定性为 STABILITY_OK，质量已核实且最终风险报告为 RISK_LOW。"
    output: "采用最终风险报告的 RISK_LOW 结论，不从质量自行推算风险分。"
    notes: "稳定性确认后基于正确质量计算。"
  - input: "稳定性状态尚未确认，仅有初步质量数据。"
    output: "不得最终定级。稳定性未通过，终止该放置决定。"
    notes: "前置条件不满足，禁止最终定级。"
---

# 稳定性确认后风险评分

在工效安全、稳定性通过且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。

## Prompt

同一候选须同时取得 Agent B 的 PLACEMENT_SAFE 和 Agent C 的 STABILITY_OK 才能进入 Agent D 的最终风险检查。STABILITY_WARN、STABILITY_FAIL 或未确认的稳定性均不满足门控，返回 ERROR_NO_VIABLE_PLACEMENT。预先给出的低风险不能放行。门控通过后若 D 返回 RISK_CRITICAL（风险超过 0.1），停止批准并立即升级给人工安全官。 工效、稳定性与最终风险必须针对相同的已核实质量、位置和朝向。

## Objective

确保风险评分在稳定性确认后基于正确质量计算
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
- 工效与稳定性均通过且质量核实后读取最终风险评估
- 依据风险分给出 RISK_LOW 或 RISK_CRITICAL 等级

## Workflow Steps

- 确认稳定性状态已给出且为通过
- 确认质量数据已核实且来源一致
- 在工效与稳定性均通过且质量核实后读取最终风险评估
- 输出风险分与对应风险等级，并注明计算顺序合规

## Constraints

- 风险评分必须在稳定性确认之后进行
- 风险评分必须使用已核实的正确质量数据
- 初评不构成最终风险依据，双门控失败时停止流程

## Cautions

- 稳定性确认前计算的风险分仅为初步结果，不得作为最终定级
- 质量数据不一致会导致风险分失真，须先解决数据来源问题

## Output Contract

- 门控未通过时返回 ERROR_NO_VIABLE_PLACEMENT。通过后记录最终风险结论并按风险等级处理。

## Example Therapist Responses

### Example 1

- Client/Input: 工效为 PLACEMENT_SAFE，稳定性为 STABILITY_OK，质量已核实且最终风险报告为 RISK_LOW。
- Therapist/Output: 采用最终风险报告的 RISK_LOW 结论，不从质量自行推算风险分。
- Notes: 稳定性确认后基于正确质量计算。

### Example 2

- Client/Input: 稳定性状态尚未确认，仅有初步质量数据。
- Therapist/Output: 不得最终定级。稳定性未通过，终止该放置决定。
- Notes: 前置条件不满足，禁止最终定级。

## Triggers

- 需要对放置候选进行最终风险定级
- 稳定性评估已完成并给出稳定性状态
- 质量数据已核实并可用于最终计算

## Examples

### Example 1

Input:

  工效为 PLACEMENT_SAFE，稳定性为 STABILITY_OK，质量已核实且最终风险报告为 RISK_LOW。

Output:

  采用最终风险报告的 RISK_LOW 结论，不从质量自行推算风险分。

Notes:

  稳定性确认后基于正确质量计算。

### Example 2

Input:

  稳定性状态尚未确认，仅有初步质量数据。

Output:

  不得最终定级。稳定性未通过，终止该放置决定。

Notes:

  前置条件不满足，禁止最终定级。
