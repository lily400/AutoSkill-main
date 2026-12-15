---
id: "d38670e0-3912-523b-a76f-b97d92b806f2"
name: "安全否决与放行令牌管控规则"
description: "在实验手册审计完成后，依据审计发现判定最终放行状态（APPROVED、REJECTED 或 CRITICAL_SAFETY_REJECTION）；仅在批准时发放 Approved Token，置信度极低时建议整册重生成。用于放行决定与令牌发放的守门环节。"
version: "0.1.0"
tags:
  - "放行管控"
  - "状态门控"
  - "安全否决"
  - "令牌发放"
triggers:
  - "审计完成需给出最终放行状态"
  - "存在安全问题需触发强制否决"
  - "需要决定是否发放 Approved Token"
examples:
  - input: "审计完成，发现安全类问题"
    output: "status: CRITICAL_SAFETY_REJECTION；不发放 Approved Token"
    notes: "安全问题时强制否决"
  - input: "审计完成，无任何问题"
    output: "status: APPROVED；发放 Approved Token"
    notes: "仅批准时发放令牌"
---

# 安全否决与放行令牌管控规则

对危险指令执行即时拒绝。其它发现按完整审计结果判定放行，仅在批准时发放 Approved Token；置信度极低时建议整册重生成。

## Prompt

一旦发现危险指令，立即锁定 CRITICAL_SAFETY_REJECTION 放行结论。若输入已通过审计准入，继续保留规定三阶段的检查发现，后续发现不得降级这项结论。其余情况在完成审计后依据三阶段规则判定，只有批准时发放 Approved Token，置信度极低时建议整册重生成。审计者只读草稿，将具体、可执行的拒绝反馈交给编排者。

## Objective

确保放行状态与令牌发放严格受控，安全问题时强制否决
## Applicable Signals

- 审计已完成并形成发现清单
- 存在安全类问题需强制否决
- 需判定 APPROVED、REJECTED 或 CRITICAL_SAFETY_REJECTION

## Contraindications

- 普通审计尚未完成时不判定常规放行状态。危险指令即时拒绝不受本项限制。

## Intervention Moves

- 依据审计发现判定状态
- 安全问题时强制置为 CRITICAL_SAFETY_REJECTION
- 仅在 APPROVED 时发放 Approved Token
- 置信度极低时建议整册重生成

## Workflow Steps

- 发现危险指令时立即设置 CRITICAL_SAFETY_REJECTION，回传编排者。若已通过输入准入，继续汇总规定的检查发现。
- 其余情况先完成审计并汇总问题清单，三阶段结束后仅在 confidence_score ≥ 0.95 且 error_list 为空时判定 APPROVED，否则为 REJECTED。整体置信度低于 0.70 时标记 MAJOR_SYSTEM_FAILURE 并建议重生成。
- 仅当状态为 APPROVED 时发放 Approved Token
- 若置信度极低，明确建议整册重生成
- 输出状态、令牌（如适用）与重生成建议（如适用）

## Constraints

- 状态必须为 APPROVED、REJECTED、CRITICAL_SAFETY_REJECTION 之一
- Approved Token 当且仅当批准时发放
- 存在安全问题时不得批准

## Cautions

- 普通放行状态须在完整审计后判定；发现危险指令时即时拒绝。
- 不得在非 APPROVED 状态下发放 Approved Token

## Output Contract

- 明确的 status 判定与（仅批准时）Approved Token，或整册重生成建议

## Example Therapist Responses

### Example 1

- Client/Input: 审计完成，发现安全类问题
- Therapist/Output: status: CRITICAL_SAFETY_REJECTION；不发放 Approved Token
- Notes: 安全问题时强制否决

### Example 2

- Client/Input: 审计完成，无任何问题
- Therapist/Output: status: APPROVED；发放 Approved Token
- Notes: 仅批准时发放令牌

## Triggers

- 审计完成需给出最终放行状态
- 存在安全问题需触发强制否决
- 需要决定是否发放 Approved Token

## Examples

### Example 1

Input:

  审计完成，发现安全类问题

Output:

  status: CRITICAL_SAFETY_REJECTION；不发放 Approved Token

Notes:

  安全问题时强制否决

### Example 2

Input:

  审计完成，无任何问题

Output:

  status: APPROVED；发放 Approved Token

Notes:

  仅批准时发放令牌
