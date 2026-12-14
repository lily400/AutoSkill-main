---
id: "f6797ceb-2e94-5ec0-bbb8-9c195cbccc47"
name: "判别式联合建模"
description: "使用 discriminator（str 字段或 callable Discriminator）构建判别式联合，实现基于标签的精确成员分派，支持嵌套判别式联合。适用于多态数据解析与明确类型分派场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminated_union"
  - "polymorphic"
triggers:
  - "多态数据需按标签字段分派到具体模型"
  - "需要嵌套判别式联合结构"
---

# 判别式联合建模

使用 discriminator（str 字段或 callable Discriminator）构建判别式联合，实现基于标签的精确成员分派，支持嵌套判别式联合。适用于多态数据解析与明确类型分派场景。

## Prompt

当需要将多态数据按标签字段确定性分派到具体模型时，使用判别式联合建模：为联合成员定义稳定的判别字段（str 字面量）或 callable Discriminator，在 Union 上声明 discriminator，并验证输入能正确分派到目标成员；如需嵌套结构，逐层声明判别器。

## Objective

通过判别字段或 callable 判别器实现 Union 成员的确定性分派
## Applicable Signals

- 多态数据需按标签字段分派到具体模型
- 需要嵌套判别式联合结构

## Contraindications

- 无稳定判别字段可用
- 简单二选一 Union 无需判别

## Intervention Moves

- 为每个联合成员定义稳定的判别字段（str 字面量）
- 在 Union 上声明 discriminator 参数
- 对嵌套结构逐层声明判别器
- 验证输入按标签正确分派到目标成员

## Workflow Steps

- 确认数据存在稳定的判别字段或可构造 callable Discriminator
- 为各联合成员定义对应的判别字段取值
- 在 Union 上声明 discriminator（str 字段名或 callable Discriminator）
- 如为嵌套结构，在相应层级分别声明判别器
- 用样例输入验证分派结果指向预期成员

## Constraints

- 判别字段取值需在各成员间唯一且稳定
- 仅在存在明确类型分派需求时使用

## Cautions

- 判别字段缺失或不匹配会导致验证错误，需在输入侧保证标签完整

## Output Contract

- 定义了带 discriminator 的 Union 模型并能正确分派到目标成员

## Triggers

- 多态数据需按标签字段分派到具体模型
- 需要嵌套判别式联合结构
