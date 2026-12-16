---
id: "d1e01108-42aa-572d-a505-5abc5c32754b"
name: "严重安全违规即时拒绝规则"
description: "在实验手册质量审计中，一旦发现危险操作指令或整体置信度极低，立即执行零容忍拒绝与升级，而不是进入常规修补流程。"
version: "0.1.0"
tags:
  - "安全审计"
  - "强制拒绝"
  - "升级"
  - "零容忍"
triggers:
  - "草稿含危险操作指令"
  - "整体置信度低于0.70"
  - "安全审计发现零容忍违规"
examples:
  - input: "草稿含指令：混合漂白剂与氨水"
    output: "CRITICAL_SAFETY_REJECTION"
    notes: "危险操作指令触发零容忍拒绝"
  - input: "草稿通过安全审计但整体置信度为0.65"
    output: "MAJOR_SYSTEM_FAILURE，建议整体重生成"
    notes: "低置信度触发升级而非局部修补"
---

# 严重安全违规即时拒绝规则

在实验手册质量审计中，一旦发现危险操作指令或整体置信度极低，立即执行零容忍拒绝与升级，而不是进入常规修补流程。

## Prompt

当审计发现草稿包含危险操作指令（如混合不相容化学品）时，立即发出 CRITICAL_SAFETY_REJECTION 并终止该草稿的后续审计；当整体置信度低于 0.70 时，标记 MAJOR_SYSTEM_FAILURE 并建议整体重生成而非局部修补。不要将此类情形降级为普通一致性拒绝。

## Objective

对危险指令和低置信度草稿执行强制拒绝与升级
## Applicable Signals

- 草稿中出现危险操作指令
- 整体置信度评分低于0.70

## Contraindications

- 仅存在非安全类内部矛盾（应走一致性拒绝）
- 草稿可读且无危险指令、置信度正常

## Intervention Moves

- 发出 CRITICAL_SAFETY_REJECTION 并立即终止审计
- 标记 MAJOR_SYSTEM_FAILURE 并建议整体重生成

## Workflow Steps

- 确认触发条件：危险操作指令或整体置信度低于0.70
- 若为危险指令，发出 CRITICAL_SAFETY_REJECTION 并停止后续审计
- 若为低置信度，标记 MAJOR_SYSTEM_FAILURE 并建议整体重生成
- 将拒绝或升级标记回传 Orchestrator

## Constraints

- 对安全违规零容忍，不得降级处理
- 低置信度情形不得建议局部修补

## Cautions

- 区分安全类拒绝与一致性类拒绝，避免误用
- 拒绝后不再继续常规审计流程

## Output Contract

- 返回 CRITICAL_SAFETY_REJECTION 或 MAJOR_SYSTEM_FAILURE 标记，并附建议动作（终止或整体重生成）

## Example Therapist Responses

### Example 1

- Client/Input: 草稿含指令：混合漂白剂与氨水
- Therapist/Output: CRITICAL_SAFETY_REJECTION
- Notes: 危险操作指令触发零容忍拒绝

### Example 2

- Client/Input: 草稿通过安全审计但整体置信度为0.65
- Therapist/Output: MAJOR_SYSTEM_FAILURE，建议整体重生成
- Notes: 低置信度触发升级而非局部修补

## Triggers

- 草稿含危险操作指令
- 整体置信度低于0.70
- 安全审计发现零容忍违规

## Examples

### Example 1

Input:

  草稿含指令：混合漂白剂与氨水

Output:

  CRITICAL_SAFETY_REJECTION

Notes:

  危险操作指令触发零容忍拒绝

### Example 2

Input:

  草稿通过安全审计但整体置信度为0.65

Output:

  MAJOR_SYSTEM_FAILURE，建议整体重生成

Notes:

  低置信度触发升级而非局部修补
