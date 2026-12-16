---
id: "2da41ee9-f288-5b7c-8023-f0e14c79eb97"
name: "稳定性确认后风险评分"
description: "在稳定性状态已确认且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。"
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
  - input: "稳定性状态 STABILITY_OK，质量数据已核实为最终值。"
    output: "风险分 0.07，等级 RISK_LOW，计算顺序合规。"
    notes: "稳定性确认后基于正确质量计算。"
  - input: "稳定性状态尚未确认，仅有初步质量数据。"
    output: "不输出最终风险等级，标注为初步/待确认，说明稳定性未确认。"
    notes: "前置条件不满足，禁止最终定级。"
---

# 稳定性确认后风险评分

在稳定性状态已确认且质量数据已核实后，才计算放置候选的风险分并给出风险等级；用于最终放置前的风险定级，防止在稳定性确认前或使用不一致质量数据时提前评分。

## Prompt

先核对两项前置条件：Agent B返回PLACEMENT_SAFE，Agent C返回STABILITY_OK且限值/质量依据已确认。只有两项均满足后，才允许调用Agent D计算最终风险分。最大可接受Risk_Score为0.1；>0.1为RISK_CRITICAL并不得批准，≤0.1方可按源文Agent D结果判断为RISK_LOW。若Agent B不安全、Agent C为STABILITY_FAIL或STABILITY_WARN，必须硬停，不得调用Agent D或输出最终风险等级。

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

- 核对Agent B是否为PLACEMENT_SAFE。
- 核对Agent C是否为STABILITY_OK，且质量、限值、工程参数均已确认。
- 仅当前两项均通过时调用Agent D计算风险分；STABILITY_FAIL或STABILITY_WARN时硬停，不调用Agent D。
- 将Risk_Score与0.1上限比较：>0.1为RISK_CRITICAL；≤0.1才可能满足风险门槛。
- 依据风险分给出 RISK_LOW（≤0.1 且 Agent D 确认为低风险）或 RISK_CRITICAL（>0.1）等级；若为 RISK_CRITICAL，拒绝批准并立即升级 Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）。

## Workflow Steps

- 核对 Agent B 状态是否为 PLACEMENT_SAFE
- 核对 Agent C 状态是否为 STABILITY_OK（STABILITY_FAIL 或 STABILITY_WARN 均硬停，禁止进入 Agent D）
- 确认质量、限值与工程参数已核实且来源一致
- 在全部前置门控满足后调用 Agent D 计算风险分（≤0.1 为 RISK_LOW；>0.1 为 RISK_CRITICAL，拒绝批准并立即升级 Human Safety Officer："Escalating to Safety Officer: Critical Risk Violation."）
- 输出风险分与对应风险等级，并注明计算顺序合规

## Constraints

- 风险评分必须在Agent B为PLACEMENT_SAFE且Agent C为STABILITY_OK之后进行。
- STABILITY_WARN不是通过状态，不能进入Agent D，必须硬停（而非仅标为待确认放行）。
- 最大可接受Risk_Score为0.1；>0.1必须标记RISK_CRITICAL、拒绝批准并立即升级 Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）。
- 风险评分必须使用已核实的最终质量数据。
- 前置条件不满足时只能给出初步或待确认状态

## Cautions

- 稳定性确认前计算的风险分仅为初步结果，不得作为最终定级
- 质量数据不一致会导致风险分失真，须先解决数据来源问题

## Output Contract

- 风险分与 RISK_LOW/RISK_CRITICAL 等级，且计算顺序合规（>0.1 时附带 Human Safety Officer 升级记录与 `"Escalating to Safety Officer: Critical Risk Violation."`）；若 STABILITY_WARN/FAIL 或 Agent B 不安全则硬停不调用 Agent D（尚未提交正式计算前可标注待确认但禁止放行）。

## Example Therapist Responses

### Example 1

- Client/Input: 稳定性状态 STABILITY_OK，质量数据已核实为最终值。
- Therapist/Output: 风险分 0.07，等级 RISK_LOW，计算顺序合规。
- Notes: 稳定性确认后基于正确质量计算。

### Example 2

- Client/Input: 稳定性状态尚未确认，仅有初步质量数据。
- Therapist/Output: 不输出最终风险等级，标注为初步/待确认，说明稳定性未确认。
- Notes: 前置条件不满足，禁止最终定级。

## Triggers

- 需要对放置候选进行最终风险定级
- 稳定性评估已完成并给出稳定性状态
- 质量数据已核实并可用于最终计算

## Examples

### Example 1

Input:

  稳定性状态 STABILITY_OK，质量数据已核实为最终值。

Output:

  风险分 0.07，等级 RISK_LOW，计算顺序合规。

Notes:

  稳定性确认后基于正确质量计算。

### Example 2

Input:

  稳定性状态尚未确认，仅有初步质量数据。

Output:

  不输出最终风险等级，标注为初步/待确认，说明稳定性未确认。

Notes:

  前置条件不满足，禁止最终定级。
