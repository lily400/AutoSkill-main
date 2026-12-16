---
id: "497e60b8-2c8d-5f89-a760-acad69ac7e16"
name: "全参数归一化完整性检查"
description: "在单位归一化完成后、需求包生成前，核对 normalized_requirements 是否覆盖全部 22 个参数，即使某参数取值为 flexible 也不得缺失，用于需求包生成前的完整性把关。"
version: "0.1.0"
tags:
  - "完整性检查"
  - "字段覆盖核对"
  - "需求归一化"
  - "航空需求"
triggers:
  - "完成单位归一化后准备生成需求包"
  - "需要确认参数覆盖度"
---

# 全参数归一化完整性检查

在单位归一化完成后、需求包生成前，核对 normalized_requirements 是否覆盖全部 22 个参数，即使某参数取值为 flexible 也不得缺失，用于需求包生成前的完整性把关。

## Prompt

在归一化需求已产出、准备生成需求包之前执行本检查：获取 22 个参数的基准清单，逐项核对 normalized_requirements 是否包含每个参数；对缺失参数补齐（可标注为 flexible），不得因取值为 flexible 而省略字段；确认覆盖完整后输出检查结果并放行至需求包生成。本检查只关注参数覆盖完整性，不负责 validation_status 与各标志数组的一致性校验。

## Objective

确保归一化需求覆盖全部 22 个参数无遗漏
## Applicable Signals

- 归一化结果已生成但尚未打包
- 对参数覆盖度存在疑问

## Contraindications

- 输入尚未解析
- 仅做澄清问题生成

## Intervention Moves

- 逐项比对 22 个参数清单与 normalized_requirements 的键集合
- 对缺失参数补齐并允许取值为 flexible
- 确认无遗漏后放行至需求包生成

## Workflow Steps

- 获取 22 个参数的基准清单
- 逐项核对 normalized_requirements 是否包含每个参数
- 对缺失参数补齐，取值为 flexible 时仍保留字段
- 确认覆盖完整后输出检查结果

## Constraints

- normalized_requirements 必须包含全部 22 个参数
- 参数取值为 flexible 不构成省略理由

## Cautions

- 本检查只关注参数覆盖完整性，不负责 validation_status 与各标志数组的一致性校验

## Output Contract

- 含全部 22 个参数的 normalized_requirements，且无缺失字段

## Triggers

- 完成单位归一化后准备生成需求包
- 需要确认参数覆盖度
