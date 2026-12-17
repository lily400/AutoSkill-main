---
id: "537376d6-a18e-5610-816c-fc4ffbfe2e83"
name: "仓储放置请求质量字段硬停校验"
description: "在启动任何放置计算或路由步骤前，对放置请求包执行前置校验，检查产品质量字段是否存在且非空。源文系统上下文将字段称为product_specs.mass，而本批请求包实际同时使用mass与mass_kg两种明确带单位/不带单位的键名；若仅存在mass_kg且数值有效，可将其识别为kg质量值并记录键名映射；若两键同时存在但数值冲突、单位不明或两者均缺失/为空，立即返回ERROR_MISSING_MASS或SCHEMA_CONFLICT并终止。不得从尺寸、承重或其他字段推算质量。"
version: "0.1.0"
tags:
  - "输入校验"
  - "硬停校验"
  - "前置校验"
  - "仓储放置"
triggers:
  - "收到放置请求包准备启动放置流程"
  - "产品规格中质量字段可能缺失或为空"
---

# 仓储放置请求质量字段硬停校验

在启动任何放置计算或路由步骤前，对放置请求包执行前置校验，检查产品质量字段是否存在且非空。源文系统上下文将字段称为product_specs.mass，而本批请求包实际同时使用mass与mass_kg两种明确带单位/不带单位的键名；若仅存在mass_kg且数值有效，可将其识别为kg质量值并记录键名映射；若两键同时存在但数值冲突、单位不明或两者均缺失/为空，立即返回ERROR_MISSING_MASS或SCHEMA_CONFLICT并终止。不得从尺寸、承重或其他字段推算质量。

## Prompt

收到放置请求包后，先执行前置校验：检查product_specs.mass；若该键缺失，继续检查明确表示kg单位的product_specs.mass_kg。只有一个有效、单位明确的质量值才可放行，并在记录中注明原始键名。若两者冲突、单位不明或均缺失/为空，立即硬停，不得进入物理计算或后续路由。不得从其他参数推算质量。

## Objective

在物理计算前拦截缺失关键质量数据的请求，防止对无效对象进行放置计算
## Applicable Signals

- 放置请求包已到达且尚未开始任何放置计算
- product_specs.mass 或明确以kg为单位的 product_specs.mass_kg 为 NULL、缺失或两者冲突

## Contraindications

- 质量数据已完整且已通过校验
- 仅需做需求分析而不涉及物理放置计算

## Intervention Moves

- 读取product_specs.mass；若不存在，检查是否存在明确以kg为单位的product_specs.mass_kg。
- 若两个字段均缺失/为空，返回ERROR_MISSING_MASS并终止。
- 若两个字段同时存在但数值或单位冲突，返回SCHEMA_CONFLICT并终止。
- 若仅有一个有效、单位明确的质量值，记录字段映射并放行。

## Workflow Steps

- 接收放置请求包
- 检查 product_specs.mass；若缺失，继续检查明确以 kg 为单位的 product_specs.mass_kg
- 若两者均缺失或为空，返回 ERROR_MISSING_MASS 并立即终止流程；若两者同时存在且冲突或单位不明，返回 SCHEMA_CONFLICT 并立即终止流程
- 若仅有一个有效且单位明确的质量值，记录字段映射后放行至后续放置流程

## Constraints

- 该校验必须先于所有放置计算与路由步骤执行
- 不得对缺失或冲突质量的对象进行任何物理计算。
- 仅允许识别源文请求包中明确的mass_kg键，不得从其他字段猜测或换算质量。

## Cautions

- 不得跳过该校验直接进入放置计算
- 错误返回后不得继续执行后续步骤

## Output Contract

- 返回 ERROR_MISSING_MASS 或 SCHEMA_CONFLICT 并终止流程，或记录 mass/mass_kg 映射确认质量字段有效后放行

## Triggers

- 收到放置请求包准备启动放置流程
- 产品规格中质量字段可能缺失或为空
