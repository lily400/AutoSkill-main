---
id: "ef2d6400-bf80-5bd0-ae52-537908712667"
name: "判别式 Union 分派"
description: "使用 discriminator 字段（含 str 判别器、可调用 Discriminator 及嵌套判别式 Union）将输入快速分派到唯一成员模型进行验证。适用于成员可由单一标签字段区分的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminated-union"
  - "validation"
  - "discriminator"
triggers:
  - "Union 成员有可区分的标签字段"
  - "需要高效且明确的成员分派"
  - "使用 str 判别器或可调用 Discriminator 定义 Union"
  - "存在嵌套判别式 Union 需要逐层分派"
---

# 判别式 Union 分派

使用 discriminator 字段（含 str 判别器、可调用 Discriminator 及嵌套判别式 Union）将输入快速分派到唯一成员模型进行验证。适用于成员可由单一标签字段区分的场景。

## Prompt

当 Union 的成员可由一个稳定的标签字段区分时，使用判别式 Union 分派：读取判别器字段的值，将其映射到唯一成员模型，然后仅对该成员执行字段验证。若判别值缺失或不在可枚举集合内，不要猜测成员，应报告分派失败。

## Objective

依据判别器字段将输入路由到对应 Union 成员
## Applicable Signals

- Union 成员各自带有可枚举的标签字段
- 判别器为 str 字面量或可调用 Discriminator
- 嵌套 Union 需要按层分派到唯一成员

## Contraindications

- 成员间无稳定判别字段时
- 判别值缺失或不可枚举时
- 成员无法由单一标签字段区分

## Intervention Moves

- 读取判别器字段值
- 将判别值映射到唯一成员模型
- 仅对选中成员执行字段验证
- 嵌套判别式 Union 逐层分派

## Workflow Steps

- 确认 Union 成员共享一个可枚举的判别器字段
- 读取输入中的判别器值
- 将判别值映射到对应成员模型
- 对选中成员执行字段验证
- 若为嵌套判别式 Union，按层重复分派
- 判别值缺失或无效时返回分派失败而非猜测成员

## Constraints

- 仅在判别器字段稳定且可枚举时使用
- 不得在判别值无效时回退到任意成员
- 分派后只验证选中成员

## Cautions

- 判别值缺失或不可枚举时应报告错误，而非静默选择成员

## Output Contract

- 选中唯一成员并完成其字段验证；若无法分派则返回明确的失败信息

## Triggers

- Union 成员有可区分的标签字段
- 需要高效且明确的成员分派
- 使用 str 判别器或可调用 Discriminator 定义 Union
- 存在嵌套判别式 Union 需要逐层分派
