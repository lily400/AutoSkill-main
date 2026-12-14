---
id: "f72bc4ea-e9af-5920-81d0-84633052e75c"
name: "联合类型判别器配置参考"
description: "为 Pydantic 联合字段选择并应用判别器配置写法的语法参考，涵盖 str 判别器（Field(discriminator=...) 与 Annotated 两种写法）以及可调用 Discriminator 写法。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "annotated"
  - "语法参考"
triggers:
  - "需要为联合字段选择判别器配置写法"
  - "希望用 Annotated 模式聚合 Union 与 discriminator 信息"
  - "需要自定义判别逻辑（可调用 Discriminator）"
examples:
  - input: "some_field: Union[...] = Field(discriminator='my_discriminator')"
    output: "使用 str 判别器的 Field 写法"
    notes: "字符串判别器写法之一"
  - input: "some_field: Annotated[Union[...], Field(discriminator='my_discriminator')]"
    output: "使用 Annotated 聚合 Union 与 discriminator"
    notes: "字符串判别器写法之二"
---

# 联合类型判别器配置参考

为 Pydantic 联合字段选择并应用判别器配置写法的语法参考，涵盖 str 判别器（Field(discriminator=...) 与 Annotated 两种写法）以及可调用 Discriminator 写法。

## Prompt

当需要为联合字段选择判别器配置写法时，参考本知识条目：
1. 若判别器为字符串标签，可用 `some_field: Union[...] = Field(discriminator='my_discriminator')`，或用 Annotated 模式 `some_field: Annotated[Union[...], Field(discriminator='my_discriminator')]` 聚合 Union 与 discriminator 信息。
2. 若判别逻辑需自定义，使用可调用 Discriminator：为各成员加 Tag，并在 Annotated 中传入 `Discriminator(callable)`；callable 返回标签字符串，找不到时返回 None（将触发 union_tag_not_found 错误）。
3. 根据场景选定一种写法并应用到字段定义。

## Objective

提供判别器字段配置的语法参考
## Applicable Signals

- 联合字段需要判别器
- 判别器为字符串标签
- 判别逻辑需自定义可调用函数

## Contraindications

- 需要具体验证执行逻辑而非语法参考时

## Intervention Moves

- 选择 Field(discriminator=...) 写法
- 选择 Annotated 聚合写法
- 使用 Tag 与 Discriminator(callable) 自定义判别

## Workflow Steps

- 判断判别器是字符串标签还是自定义可调用逻辑
- 字符串标签：使用 Field(discriminator='...') 或 Annotated[Union[...], Field(discriminator='...')]
- 自定义逻辑：为成员加 Tag，并在 Annotated 中传入 Discriminator(callable)
- 将选定写法应用到字段定义

## Constraints

- 可调用判别器在找不到判别值时返回 None，会触发 union_tag_not_found 错误

## Cautions

- 本条目为语法参考，不直接执行验证逻辑

## Output Contract

- 选定并应用一种判别器配置写法

## Example Therapist Responses

### Example 1

- Client/Input: some_field: Union[...] = Field(discriminator='my_discriminator')
- Therapist/Output: 使用 str 判别器的 Field 写法
- Notes: 字符串判别器写法之一

### Example 2

- Client/Input: some_field: Annotated[Union[...], Field(discriminator='my_discriminator')]
- Therapist/Output: 使用 Annotated 聚合 Union 与 discriminator
- Notes: 字符串判别器写法之二

## Triggers

- 需要为联合字段选择判别器配置写法
- 希望用 Annotated 模式聚合 Union 与 discriminator 信息
- 需要自定义判别逻辑（可调用 Discriminator）

## Examples

### Example 1

Input:

  some_field: Union[...] = Field(discriminator='my_discriminator')

Output:

  使用 str 判别器的 Field 写法

Notes:

  字符串判别器写法之一

### Example 2

Input:

  some_field: Annotated[Union[...], Field(discriminator='my_discriminator')]

Output:

  使用 Annotated 聚合 Union 与 discriminator

Notes:

  字符串判别器写法之二
