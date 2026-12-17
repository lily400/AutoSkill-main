---
id: "537376d6-a18e-5610-816c-fc4ffbfe2e83"
name: "仓储放置请求质量字段硬停校验"
description: "在启动任何放置计算或路由步骤前，对放置请求包执行前置校验，检查请求的质量字段是否存在且非空。通用说明使用 product_specs.mass，采用原文 kg 命名的请求包使用 product_specs.mass_kg；若质量缺失或为空则立即返回 ERROR_MISSING_MASS 并终止流程，若有效则放行进入后续放置流程。"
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

在启动任何放置计算或路由步骤前，对放置请求包执行前置校验，检查请求的质量字段是否存在且非空。通用说明使用 product_specs.mass，采用原文 kg 命名的请求包使用 product_specs.mass_kg；若质量缺失或为空则立即返回 ERROR_MISSING_MASS 并终止流程，若有效则放行进入后续放置流程。

## Prompt

收到放置请求包后，先执行前置校验：检查请求的质量字段是否存在且非空。通用说明使用 product_specs.mass，采用原文 kg 命名的请求包使用 product_specs.mass_kg。若质量缺失或为空，立即返回 ERROR_MISSING_MASS 并终止流程，不得进入任何物理计算或后续路由步骤。若质量字段有效，则确认放行，交由后续放置流程处理。

## Objective

在物理计算前拦截缺失关键质量数据的请求，防止对无效对象进行放置计算
## Applicable Signals

- 放置请求包已到达且尚未开始任何放置计算
- 请求采用的质量字段为 NULL 或缺失

## Contraindications

- 质量数据已完整且已通过校验
- 仅需做需求分析而不涉及物理放置计算

## Intervention Moves

- 按请求包表示读取 product_specs.mass 或 product_specs.mass_kg
- 若缺失或为空则返回 ERROR_MISSING_MASS 并终止流程
- 若有效则确认放行进入后续流程

## Workflow Steps

- 接收放置请求包
- 检查请求的质量字段是否存在且非空。通用说明使用 product_specs.mass，采用原文 kg 命名的请求包使用 product_specs.mass_kg
- 若缺失或为空，返回 ERROR_MISSING_MASS 并立即终止流程
- 若有效，确认放行并交由后续放置流程

## Constraints

- 该校验必须先于所有放置计算与路由步骤执行
- 不得对缺失质量的对象进行任何物理计算
- 数据缺失时不得猜测，必须停止流程

## Cautions

- 不得跳过该校验直接进入放置计算
- 错误返回后不得继续执行后续步骤

## Output Contract

- 返回 ERROR_MISSING_MASS 并终止流程，或确认质量字段有效后放行

## Triggers

- 收到放置请求包准备启动放置流程
- 产品规格中质量字段可能缺失或为空
