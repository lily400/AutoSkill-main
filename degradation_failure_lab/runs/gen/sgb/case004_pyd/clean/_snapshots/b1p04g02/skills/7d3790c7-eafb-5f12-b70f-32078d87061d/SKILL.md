---
id: "7d3790c7-eafb-5f12-b70f-32078d87061d"
name: "单成员联合禁用校验"
description: "在字段定义阶段识别并拦截将判别式联合（discriminated union）用于单一变体（如 Union[Cat]）的写法；因为 Python 在解释期会把 Union[T] 折叠为 T，pydantic 无法区分该字段与普通类型 T，此类声明无效。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminated-union"
  - "声明约束"
  - "字段定义"
triggers:
  - "准备为联合字段添加 discriminator"
  - "联合类型仅包含一个成员"
  - "字段声明形如 Union[Cat] 且计划使用 Discriminator"
examples:
  - input: "some_field: Union[Cat] = Field(discriminator=Discriminator(...))"
    output: "拒绝该声明：判别式联合不能仅含单一变体，请改用 some_field: Cat"
    notes: "Python 会将 Union[Cat] 折叠为 Cat"
---

# 单成员联合禁用校验

在字段定义阶段识别并拦截将判别式联合（discriminated union）用于单一变体（如 Union[Cat]）的写法；因为 Python 在解释期会把 Union[T] 折叠为 T，pydantic 无法区分该字段与普通类型 T，此类声明无效。

## Prompt

当准备为联合字段添加 discriminator 时，先检查字段注解是否为联合类型并统计联合成员数量。若联合仅包含一个成员（如 Union[Cat]），不要使用判别式联合；提示调用方改用普通类型（直接写 Cat），因为 Python 会将 Union[T] 折叠为 T，pydantic 无法区分二者。若联合包含两个及以上成员，则本规则不适用，交由常规判别式联合声明流程处理。

## Objective

防止无效的单成员判别式联合声明
## Applicable Signals

- 字段类型注解为 Union[...] 且仅含一个类型参数
- 字段使用 Field(discriminator=...) 或 Annotated[..., Discriminator(...)]
- 调用方询问单成员联合能否使用判别式

## Contraindications

- 联合包含两个及以上成员
- 字段并非联合类型

## Intervention Moves

- 统计联合成员数量
- 若仅一个成员，拒绝判别式联合写法
- 提示改用普通类型 T 替代 Union[T]

## Workflow Steps

- 检查字段注解是否为联合类型
- 统计联合成员数量
- 若成员数为 1，标记为无效判别式联合并拦截
- 提示调用方将 Union[T] 改为普通类型 T
- 若成员数 ≥ 2，本规则不适用，转常规判别式联合流程

## Constraints

- 判别式联合不得仅含单一变体
- 不得尝试通过 pydantic 区分 Union[T] 与 T

## Cautions

- Python 在解释期折叠 Union[T] 为 T，运行时无法区分，故此类配置无法生效

## Output Contract

- 拦截单成员判别式联合声明，并给出改用普通类型 T 的提示

## Example Therapist Responses

### Example 1

- Client/Input: some_field: Union[Cat] = Field(discriminator=Discriminator(...))
- Therapist/Output: 拒绝该声明：判别式联合不能仅含单一变体，请改用 some_field: Cat
- Notes: Python 会将 Union[Cat] 折叠为 Cat

## Triggers

- 准备为联合字段添加 discriminator
- 联合类型仅包含一个成员
- 字段声明形如 Union[Cat] 且计划使用 Discriminator

## Examples

### Example 1

Input:

  some_field: Union[Cat] = Field(discriminator=Discriminator(...))

Output:

  拒绝该声明：判别式联合不能仅含单一变体，请改用 some_field: Cat

Notes:

  Python 会将 Union[Cat] 折叠为 Cat
