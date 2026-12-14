---
id: "45cb6b66-c25d-5832-a610-f8750a68f2e2"
name: "可辨识联合构造"
description: "使用 discriminator 字段（含 str 与可调用 Discriminator 形式）构造可辨识联合，以确定性方式路由到唯一成员并支持嵌套，适用于多态数据模型解析。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union_validation"
  - "discriminated_union"
  - "schema_design"
triggers:
  - "输入含明确类型标签字段可用于路由"
  - "需要避免智能模式的歧义匹配"
  - "多态数据模型解析"
---

# 可辨识联合构造

使用 discriminator 字段（含 str 与可调用 Discriminator 形式）构造可辨识联合，以确定性方式路由到唯一成员并支持嵌套，适用于多态数据模型解析。

## Prompt

在需要将联合输入确定性映射到单一成员模型时，为联合类型配置 discriminator 字段。优先使用 str 判别字段；当判别逻辑需要自定义时使用可调用 Discriminator。确保判别字段在各成员中取值唯一且稳定，并验证嵌套可辨识联合的路由正确性。

## Objective

通过判别字段将联合输入确定性映射到单一成员模型
## Applicable Signals

- 输入含明确类型标签字段可用于路由
- 需要避免智能模式的歧义匹配

## Contraindications

- 数据中不存在可靠判别字段
- 成员结构高度重叠无法区分

## Intervention Moves

- 识别可用作判别依据的字段
- 为联合配置 str discriminator 或可调用 Discriminator
- 验证嵌套可辨识联合的路由结果

## Workflow Steps

- 确认输入中存在稳定且取值唯一的类型标签字段
- 在联合类型上配置 discriminator（str 形式或可调用 Discriminator）
- 对嵌套可辨识联合逐层验证路由到唯一成员
- 检查判别失败时的错误输出

## Constraints

- 判别字段在各成员中取值必须唯一
- 仅在存在可靠判别字段时使用

## Cautions

- 成员结构高度重叠时判别可能失效
- 判别字段取值缺失或重复会导致路由歧义

## Output Contract

- 带 discriminator 配置的联合模型定义

## Triggers

- 输入含明确类型标签字段可用于路由
- 需要避免智能模式的歧义匹配
- 多态数据模型解析
