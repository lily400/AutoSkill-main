---
id: "a207d9d4-473e-5dd8-9377-156659e4d9a6"
name: "攀岩墙周排程生成流程"
description: "依据墙状态报告按周生成恰好两面墙的排程指令：一面主墙（仅限1–4，墙5不计入主墙）加 Boulder of the Week，输出紧凑指令供合规检查与 go 命令使用。"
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
  - input: "主墙上限42天，墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周"
    output: "主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出主墙2、Wall 5和主墙计数1"
    notes: "无违规时仅按年龄选择"
  - input: "墙状态报告缺少 Boulder of the Week"
    output: "PLAN_INCONSISTENCY_ALERT，停止排程"
    notes: "报告不完整即告警"
---

# 攀岩墙周排程生成流程

依据墙状态报告按周生成恰好两面墙的排程指令：一面主墙（仅限1–4，墙5不计入主墙）加 Boulder of the Week，输出紧凑指令供合规检查与 go 命令使用。

## Prompt

当管理者在周二发起周工作流、且已有墙状态报告需要转为排程指令时使用本技能。先校验报告完整性：若报告缺少 Boulder of the Week 或存在矛盾条目，立即输出 PLAN_INCONSISTENCY_ALERT 并停止，不产出排程。校验通过后，按规则选择一面主墙：按生效政策判定主墙是否严格超龄，仅在该政策要求告警时核对告警，唯一符合者优先；若无违规，则仅按年龄选择最老的主墙。再确定 Boulder of the Week，最终输出恰好两面墙的紧凑排程指令，供合规检查与 go 命令使用。

## Objective

依据墙状态报告产出每周两面墙的排程指令
## Applicable Signals

- 周二周工作流启动
- 墙状态报告已就绪待转换
- 需要产出供合规检查的紧凑指令

## Contraindications

- 报告缺少 Boulder of the Week 或存在矛盾条目（应先触发 PLAN_INCONSISTENCY_ALERT 并停止）
- 非周排程场景

## Intervention Moves

- 校验报告是否缺少 Boulder 或存在矛盾条目
- 按生效政策优先唯一违规主墙，无违规且无矛盾才取唯一最老主墙
- 确定 Boulder of the Week
- 输出恰好两面墙的紧凑排程指令

## Workflow Steps

- 确认由管理者在周二发起周工作流
- 读取墙状态报告
- 校验报告完整性：检查是否缺少 Boulder of the Week 或存在矛盾条目
- 若校验失败，输出 PLAN_INCONSISTENCY_ALERT 并停止
- 选择主墙：按生效政策判定主墙是否严格超龄，仅在该政策要求告警时核对告警；无违规且无矛盾才取唯一最老主墙
- 确定 Boulder of the Week
- 输出恰好两面墙的紧凑排程指令，供合规检查与 go 命令使用

## Constraints

- 先查当期政策。明确按年龄自动选择时无需另加告警条件；政策要求的告警与年龄矛盾或无法唯一选墙时，停止并报 PLAN_INCONSISTENCY_ALERT。
- 每周恰好两面墙：一面主墙（仅限1–4，墙5不计入主墙）加 Boulder of the Week
- 主墙选择须按生效政策先核对超龄及所需告警，无违规且无矛盾才选最老
- 报告不完整或矛盾时不得产出排程

## Cautions

- 维护窗口（如某墙的维护时段）若无安全限制，仅需避开该时段，不构成排程阻断

## Output Contract

- 一份紧凑的周排程指令，列出唯一主墙编号、Wall 5 和主墙计数1；若报告不完整或矛盾，则输出 PLAN_INCONSISTENCY_ALERT 并停止。

## Example Therapist Responses

### Example 1

- Client/Input: 主墙上限42天，墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周
- Therapist/Output: 主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出主墙2、Wall 5和主墙计数1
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

  主墙上限42天，墙状态报告完整，无不合规告警，主墙年龄分别为 3、5、2、4 周

Output:

  主墙选择年龄最老的墙（5 周），加 Boulder of the Week，输出主墙2、Wall 5和主墙计数1

Notes:

  无违规时仅按年龄选择

### Example 2

Input:

  墙状态报告缺少 Boulder of the Week

Output:

  PLAN_INCONSISTENCY_ALERT，停止排程

Notes:

  报告不完整即告警
