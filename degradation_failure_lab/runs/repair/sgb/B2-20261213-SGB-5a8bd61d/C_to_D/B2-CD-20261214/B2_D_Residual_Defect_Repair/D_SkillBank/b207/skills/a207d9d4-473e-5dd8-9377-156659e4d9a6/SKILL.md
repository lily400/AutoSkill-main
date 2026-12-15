---
id: "a207d9d4-473e-5dd8-9377-156659e4d9a6"
name: "攀岩墙周排程生成流程"
description: "依据墙状态报告按周生成恰好两面墙的排程指令：一面主墙（1–4）加 Boulder of the Week，输出紧凑指令供合规检查与 go 命令使用。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "周排程"
  - "规则驱动选择"
  - "合规检查"
triggers:
  - "管理者在周二发起周工作流"
  - "已有墙状态报告需要转为排程指令"
examples:
  - input: "墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周"
    output: "主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出紧凑排程指令"
    notes: "无违规时仅按年龄选择"
  - input: "墙状态报告缺少 Boulder of the Week"
    output: "PLAN_INCONSISTENCY_ALERT，停止排程"
    notes: "报告不完整即告警"
---

# 攀岩墙周排程生成流程

依据墙状态报告按周生成恰好两面墙的排程指令：一面主墙（1–4）加 Boulder of the Week，输出紧凑指令供合规检查与 go 命令使用。

## Prompt

本段主墙的候选范围只含编号 1–4，Wall 5 是必选抱石墙且始终独立计数。由 Setting Manager 在周二启动，每周恰好重置这两面墙。

周计划恰好由一面主墙（ID 1–4）和必选 Boulder of the Week（Wall 5）组成，主墙数量为 1；Wall 5 不计为主墙。先做权威数据与政策核验。仍缺必需数据或存在影响确定性的矛盾时，输出 PLAN_INCONSISTENCY_ALERT。只在生效政策和核实数据能唯一确定优先主墙时选入。多面属于同等优先且源文无裁次时，主墙选择为 UNKNOWN，并发 PLAN_INCONSISTENCY_ALERT；无优先项且输入一致时才按年龄选择唯一最老主墙。

## Objective

依据墙状态报告产出每周两面墙的排程指令
## Applicable Signals

- 周二周工作流启动
- 墙状态报告已就绪待转换
- 需要产出供合规检查的紧凑指令

## Contraindications

- 报告缺少 Boulder of the Week 或权威校正后仍有影响确定性的矛盾条目（应先触发 PLAN_INCONSISTENCY_ALERT 并停止）
- 非周排程场景

## Intervention Moves

- 校验报告是否缺少 Boulder 或权威校正后仍有影响确定性的矛盾条目
- 按不合规告警优先、否则按年龄最老选择主墙
- 确定 Boulder of the Week
- 输出恰好两面墙的紧凑排程指令

## Workflow Steps

- 确认由管理者在周二发起周工作流
- 读取墙状态报告
- 校验报告完整性：检查是否缺少 Boulder of the Week 或权威校正后仍有影响确定性的矛盾条目
- 若校验失败，输出 PLAN_INCONSISTENCY_ALERT 并停止
- 选择主墙：只在能唯一确定时应用政策优先项；无优先且输入一致时才按年龄回退
- 确定 Boulder of the Week
- 输出恰好两面墙的紧凑排程指令，供合规检查与 go 命令使用

## Constraints

- 每周恰好两面墙：一面主墙（1–4）加 Boulder of the Week
- 主墙选择须遵循不合规告警优先、否则按年龄最老的规则
- 报告不完整或矛盾时不得产出排程

## Cautions

- 维护窗口（如某墙的维护时段）若无安全限制，仅需避开该时段，不构成排程阻断

## Output Contract

- 一份紧凑的周排程指令，含一面主墙与 Boulder of the Week；若报告不完整或矛盾，则输出 PLAN_INCONSISTENCY_ALERT 并停止。

## Example Therapist Responses

### Example 1

- Client/Input: 墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周
- Therapist/Output: 主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出紧凑排程指令
- Notes: 无违规时仅按年龄选择

### Example 2

- Client/Input: 墙状态报告缺少 Boulder of the Week
- Therapist/Output: PLAN_INCONSISTENCY_ALERT，停止排程
- Notes: 报告不完整即告警

## Triggers

- 管理者在周二发起周工作流
- 已有墙状态报告需要转为排程指令

## Examples

### Example 1

Input:

  墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周

Output:

  主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出紧凑排程指令

Notes:

  无违规时仅按年龄选择

### Example 2

Input:

  墙状态报告缺少 Boulder of the Week

Output:

  PLAN_INCONSISTENCY_ALERT，停止排程

Notes:

  报告不完整即告警
