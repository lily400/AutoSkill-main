---
id: "465d2115-d075-5c1b-954b-8f27c42c95ee"
name: "审批门控派发规则"
description: "在发出派发指令前，以最终审批通过事件为前置门控，并结合风险评分与合规结论进行校验；用于存在待派发执行指令、且已出现审批或合规事件的场景。"
version: "0.1.0"
tags:
  - "审批门控"
  - "派发控制"
  - "合规校验"
  - "变更执行"
triggers:
  - "存在待派发的执行指令"
  - "出现 final_approval 事件"
  - "出现 compliance_verdict 事件"
  - "出现 risk_score 事件"
examples:
  - input: "事件流中出现 final_approval 且 decision 为 APPROVED，compliance_verdict 为 CONDITIONAL，risk_score 为 0.71，存在待派发指令。"
    output: "拦截或附条件放行决定：审批已通过，但合规为条件性通过，需先确认条件满足后再发出 dispatch，并记录审批依据。"
---

# 审批门控派发规则

在发出派发指令前，以最终审批通过事件为前置门控，并结合风险评分与合规结论进行校验；用于存在待派发执行指令、且已出现审批或合规事件的场景。

## Prompt

在执行派发前，先确认已收到明确的最终审批通过事件（final_approval 且 decision 为 APPROVED）。随后核对风险评分与合规结论：若合规结论为条件性通过或存在未满足条件，须先明确条件是否已满足再决定放行。未满足门控条件时输出拦截决定并说明缺失依据；满足时输出带审批依据的派发放行决定。不得在审批通过前发出 dispatch。

## Objective

确保派发仅在审批通过且合规条件满足后发生
## Applicable Signals

- 待派发的执行指令已就绪
- final_approval 事件出现且 decision 为 APPROVED
- compliance_verdict 事件出现
- risk_score 事件出现

## Contraindications

- 尚未收到任何审批事件
- 审批结论为拒绝
- 仅有派发就绪事件而无审批通过事件

## Intervention Moves

- 确认 final_approval 事件存在且结论为通过
- 核对合规结论及其附带条件是否满足
- 参考风险评分判断是否需附加条件
- 在门控满足后发出 dispatch，并记录审批依据
- 门控不满足时拦截派发并说明缺失依据

## Workflow Steps

- 检查事件流中是否存在 final_approval 事件及其 decision 值
- 若 decision 非 APPROVED，则拦截派发并记录原因
- 若 decision 为 APPROVED，核对 compliance_verdict 结论及条件
- 结合 risk_score 判断是否需要附加条件
- 门控全部满足后发出 dispatch，并在决定中附审批依据
- 门控不满足时输出拦截决定及缺失项

## Constraints

- 派发必须以 final_approval 通过为前置条件
- 不得在审批通过前发出 dispatch
- 派发决定须附带审批依据
- 合规结论为条件性通过时须确认条件满足

## Cautions

- 审批事件与派发事件的时间顺序需核对，避免以早于审批的派发为准
- 重复或重试事件不应被视为新的审批依据

## Output Contract

- 带审批依据的派发放行或拦截决定，包含所依据的 final_approval 结论、合规结论与风险评分，以及放行或拦截的理由。

## Example Therapist Responses

### Example 1

- Client/Input: 事件流中出现 final_approval 且 decision 为 APPROVED，compliance_verdict 为 CONDITIONAL，risk_score 为 0.71，存在待派发指令。
- Therapist/Output: 拦截或附条件放行决定：审批已通过，但合规为条件性通过，需先确认条件满足后再发出 dispatch，并记录审批依据。

## Triggers

- 存在待派发的执行指令
- 出现 final_approval 事件
- 出现 compliance_verdict 事件
- 出现 risk_score 事件

## Examples

### Example 1

Input:

  事件流中出现 final_approval 且 decision 为 APPROVED，compliance_verdict 为 CONDITIONAL，risk_score 为 0.71，存在待派发指令。

Output:

  拦截或附条件放行决定：审批已通过，但合规为条件性通过，需先确认条件满足后再发出 dispatch，并记录审批依据。
