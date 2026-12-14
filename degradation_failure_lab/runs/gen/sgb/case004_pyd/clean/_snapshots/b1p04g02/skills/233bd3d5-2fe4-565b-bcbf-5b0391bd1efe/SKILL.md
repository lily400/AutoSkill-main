---
id: "233bd3d5-2fe4-565b-bcbf-5b0391bd1efe"
name: "判别式联合配置"
description: "使用 discriminator 字段（含 str 判别器、可调用 Discriminator 及嵌套判别式联合）配置 Pydantic 联合类型，以实现精确成员分派。适用于多态模型或需要消除歧义的联合字段。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union_validation"
  - "discriminated_union"
  - "model_design"
triggers:
  - "联合成员存在歧义需精确分派"
  - "构建多态模型或嵌套联合结构"
---

# 判别式联合配置

使用 discriminator 字段（含 str 判别器、可调用 Discriminator 及嵌套判别式联合）配置 Pydantic 联合类型，以实现精确成员分派。适用于多态模型或需要消除歧义的联合字段。

## Prompt

为联合类型配置判别器以实现确定性成员分派。先确认联合成员存在歧义、需要精确分派，再选择判别器形式：普通 str 判别器字段、可调用 Discriminator，或嵌套判别式联合。定义带 discriminator 的联合模型，并说明分派规则。若联合成员类型互斥或为简单标量联合，则不要使用判别式联合。

## Objective

为联合类型配置判别器以实现确定性成员分派
## Applicable Signals

- 联合成员存在歧义需精确分派
- 构建多态模型或嵌套联合结构

## Contraindications

- 联合成员类型互斥无需判别
- 简单标量联合

## Intervention Moves

- 选择判别器形式：str 判别器字段、可调用 Discriminator 或嵌套判别式联合
- 定义带 discriminator 的联合模型
- 说明成员分派规则

## Workflow Steps

- 确认联合成员存在歧义且需要精确分派
- 选择判别器形式（str 判别器、可调用 Discriminator、嵌套判别式联合）
- 定义带 discriminator 的联合模型
- 说明分派规则并验证成员分派结果

## Constraints

- 仅在联合成员存在歧义、需要精确分派时使用
- 判别器字段须能唯一标识联合成员

## Cautions

- 简单标量联合或成员类型互斥时无需判别式联合

## Output Contract

- 带 discriminator 的联合模型定义及分派规则说明

## Triggers

- 联合成员存在歧义需精确分派
- 构建多态模型或嵌套联合结构
