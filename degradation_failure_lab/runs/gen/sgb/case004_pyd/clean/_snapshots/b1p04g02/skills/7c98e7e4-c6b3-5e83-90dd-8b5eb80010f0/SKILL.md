---
id: "7c98e7e4-c6b3-5e83-90dd-8b5eb80010f0"
name: "可调用 Discriminator 的联合类型声明"
description: "使用 callable Discriminator 在 Union 字段上声明判别式联合，支持 Field(discriminator=...) 与 Annotated 两种写法。适用于需要按自定义函数区分联合成员的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "字段定义"
triggers:
  - "需要按自定义函数逻辑区分联合成员"
  - "联合成员无法用单一字面量字段区分"
  - "需要在 Union 字段上声明判别式联合"
---

# 可调用 Discriminator 的联合类型声明

使用 callable Discriminator 在 Union 字段上声明判别式联合，支持 Field(discriminator=...) 与 Annotated 两种写法。适用于需要按自定义函数区分联合成员的场景。

## Prompt

在字段定义阶段，为需要按自定义函数逻辑区分的联合类型声明判别式联合。

执行步骤：
1. 确认联合成员无法用单一字面量字段区分，且联合至少有两个成员。
2. 选择声明写法之一：
   - some_field: Union[...] = Field(discriminator=Discriminator(...))
   - some_field: Annotated[Union[...], Discriminator(...)]
   - some_field: Annotated[Union[...], Field(discriminator=Discriminator(...))]
3. 提供 callable Discriminator 函数，返回用于区分成员的判别值。
4. 校验联合成员数量大于一；若为 Union[T] 单成员，Python 会在解释期将其折叠为 T，pydantic 无法区分，应避免。

输出：可被 pydantic 正确解析的判别式联合字段声明。

## Objective

正确声明基于 callable Discriminator 的判别式联合字段
## Applicable Signals

- 需要按自定义函数逻辑区分联合成员
- 联合成员无法用单一字面量字段区分

## Contraindications

- 联合只有一个成员
- 可用简单 str 判别字段直接区分

## Intervention Moves

- 选择 Field(discriminator=Discriminator(...)) 或 Annotated 写法声明判别式联合
- 提供 callable Discriminator 返回判别值
- 确认联合成员数量大于一

## Workflow Steps

- 确认联合成员无法用单一字面量字段区分且成员数大于一
- 选择声明写法：Field(discriminator=Discriminator(...)) 或 Annotated[Union[...], Discriminator(...)] 或 Annotated[Union[...], Field(discriminator=Discriminator(...))]
- 提供 callable Discriminator 函数返回判别值
- 校验声明可被 pydantic 正确解析

## Constraints

- 判别式联合不能只含单一变体，如 Union[Cat]
- Python 会将 Union[T] 折叠为 T，pydantic 无法区分 Union[T] 与 T

## Cautions

- 单成员 Union 会被 Python 在解释期折叠，导致判别式联合失效

## Output Contract

- 可被 pydantic 正确解析的判别式联合字段声明

## Triggers

- 需要按自定义函数逻辑区分联合成员
- 联合成员无法用单一字面量字段区分
- 需要在 Union 字段上声明判别式联合
