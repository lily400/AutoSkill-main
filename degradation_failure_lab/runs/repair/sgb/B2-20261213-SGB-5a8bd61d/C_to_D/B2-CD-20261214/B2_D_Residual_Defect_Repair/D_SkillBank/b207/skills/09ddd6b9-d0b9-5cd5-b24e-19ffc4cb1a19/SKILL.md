---
id: "09ddd6b9-d0b9-5cd5-b24e-19ffc4cb1a19"
name: "每周双墙重置排程"
description: "依据重置政策，从主墙1–4中选出一面主墙并强制加入5号墙（Boulder of the Week），生成每周恰好两面墙的合规重置计划。适用于周度设置工作流启动且记录完整、无矛盾时。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "周度重置"
  - "规则约束选择"
  - "合规计划"
triggers:
  - "周度设置工作流被启动"
  - "需要锁定本周重置墙位清单"
  - "需要生成合规的每周双墙重置计划"
examples:
  - input: "周度设置工作流启动，主墙1–4记录完整，其中一面主墙严格超出生效上限且带 AGE_NONCOMPLIANCE_ALERT。"
    output: "周度重置计划：主墙为该超龄主墙，另加5号墙（Boulder of the Week），共两面墙。"
    notes: "超龄主墙自动优先选择。"
  - input: "周度设置工作流启动，主墙1–4无超龄告警且数据一致，记录完整。"
    output: "周度重置计划：主墙为按年龄最老的主墙，另加5号墙（Boulder of the Week），共两面墙。"
    notes: "无超龄主墙时仅按年龄选择。"
---

# 每周双墙重置排程

依据重置政策，从主墙1–4中选出一面主墙并强制加入5号墙（Boulder of the Week），生成每周恰好两面墙的合规重置计划。适用于周度设置工作流启动且记录完整、无矛盾时。

## Prompt

周计划恰好由一面主墙（ID 1–4）和必选 Boulder of the Week（Wall 5）组成，主墙数量为 1；Wall 5 不计为主墙。

四个政策仅对主墙 1–4 生效。Q1 Ops Manual v3.2 使用当周有效报告的天数，严格超过 42 天触发告警；Q4 Weekly Setting Rules 以有效校正报告的周切换墙龄判断严格超过 40 天；Q8 Operations Policy 按周二零点口径且严格超过 28 天自动优先，口径变更不改阈值；Q9 Setting Policy 用官方 v1.3 与已核实字段修正后的天数，严格超过 56 天才告警。等于上限不算超过。没有确认生效政策时标 UNKNOWN，不跨场景代入其他数值。

使用官方报告及已经核实的字段修正处理输入，仍有矛盾或缺少必需记录才停止。只在生效政策和核实数据能唯一确定优先主墙时选入。多面属于同等优先且源文无裁次时，主墙选择为 UNKNOWN，并发 PLAN_INCONSISTENCY_ALERT；无优先项且输入一致时才按年龄选择唯一最老主墙。

## Objective

依据年龄与强制标记规则产出合规的每周双墙重置计划
## Applicable Signals

- 周度设置工作流已启动
- 需要锁定本周重置墙位清单
- 墙位记录完整且无矛盾

## Contraindications

- 记录矛盾或缺失未澄清
- 需要偏离政策增加墙数
- 存在主观偏好或非政策因素驱动的选择需求

## Intervention Moves

- 确认本周重置恰好两面墙
- 从主墙1–4中选一面主墙
- 强制加入5号墙（Boulder of the Week）
- 先按生效政策判断有效优先项；不能唯一确定时停止，不用最老规则打破多优先。
- 无告警且输入一致时，按年龄选择最老的主墙
- 仅依据年龄与强制标记选择，不使用偏好或主观因素

## Workflow Steps

- 确认周度设置工作流已启动且记录完整、无矛盾
- 确认本周重置恰好两面墙
- 从经权威修正并核实的记录识别政策规定的优先主墙。
- 只在生效政策和核实数据能唯一确定优先主墙时选入。多面属于同等优先且源文无裁次时，主墙选择为 UNKNOWN，并发 PLAN_INCONSISTENCY_ALERT；无优先项且输入一致时才按年龄选择唯一最老主墙。
- 无告警且输入一致时，按年龄选择最老的主墙
- 强制加入5号墙（Boulder of the Week）
- 输出包含主墙与5号墙的合规周度重置计划

## Constraints

- 每周重置恰好两面墙
- 主墙必须从墙1–4中选择
- 5号墙（Boulder of the Week）为强制项
- 主墙最大允许年龄由当前生效政策确定
- 选择指标仅限年龄与强制标记
- 核实官方修正后仍有矛盾或缺失时停止，发 PLAN_INCONSISTENCY_ALERT 并升级至档案管理员。

## Cautions

- 不得因外部压力（如加快进度、增加墙数）偏离政策
- 不得使用偏好或主观因素影响选择
- 数据完整性不可妥协，矛盾或缺失记录须先澄清

## Output Contract

- 包含主墙与5号墙的合规周度重置计划，明确列出所选墙位并说明选择依据（年龄或强制标记）。

## Example Therapist Responses

### Example 1

- Client/Input: 周度设置工作流启动，主墙1–4记录完整，其中一面主墙严格超出生效上限且带 AGE_NONCOMPLIANCE_ALERT。
- Therapist/Output: 周度重置计划：主墙为该超龄主墙，另加5号墙（Boulder of the Week），共两面墙。
- Notes: 超龄主墙自动优先选择。

### Example 2

- Client/Input: 周度设置工作流启动，主墙1–4无超龄告警且数据一致，记录完整。
- Therapist/Output: 周度重置计划：主墙为按年龄最老的主墙，另加5号墙（Boulder of the Week），共两面墙。
- Notes: 无超龄主墙时仅按年龄选择。

## Triggers

- 周度设置工作流被启动
- 需要锁定本周重置墙位清单
- 需要生成合规的每周双墙重置计划

## Examples

### Example 1

Input:

  周度设置工作流启动，主墙1–4记录完整，其中一面主墙严格超出生效上限且带 AGE_NONCOMPLIANCE_ALERT。

Output:

  周度重置计划：主墙为该超龄主墙，另加5号墙（Boulder of the Week），共两面墙。

Notes:

  超龄主墙自动优先选择。

### Example 2

Input:

  周度设置工作流启动，主墙1–4无超龄告警且数据一致，记录完整。

Output:

  周度重置计划：主墙为按年龄最老的主墙，另加5号墙（Boulder of the Week），共两面墙。

Notes:

  无超龄主墙时仅按年龄选择。
