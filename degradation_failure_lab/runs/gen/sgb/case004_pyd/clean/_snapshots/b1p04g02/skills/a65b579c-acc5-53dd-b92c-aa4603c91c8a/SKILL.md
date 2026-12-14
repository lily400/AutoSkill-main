---
id: "a65b579c-acc5-53dd-b92c-aa4603c91c8a"
name: "基于 Literal 字段的判别联合配置"
description: "在各联合成员模型中设置同一 Literal 判别字段，并在 Union 字段上用 Field(discriminator=...) 指定该字段，使 Pydantic 按判别值精确选择成员模型。适用于各成员模型可共享一个静态 Literal 判别字段、希望避免 Left-to-Right 模式歧义匹配的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminated-union"
  - "literal"
  - "validation"
triggers:
  - "各联合成员模型可共享一个 Literal 判别字段"
  - "希望避免 Left-to-Right 模式的歧义匹配"
  - "需要按判别值精确路由到对应成员模型"
examples:
  - input: "class Cat(BaseModel): pet_type: Literal['cat']; meows: int\nclass Dog(BaseModel): pet_type: Literal['dog']; barks: float\nclass Model(BaseModel): pet: Union[Cat, Dog] = Field(discriminator='pet_type')"
    output: "带 discriminator='pet_type' 的 Union 字段，按 pet_type 判别值路由到 Cat 或 Dog"
    notes: "判别字段在各成员模型中为 Literal 类型"
---

# 基于 Literal 字段的判别联合配置

在各联合成员模型中设置同一 Literal 判别字段，并在 Union 字段上用 Field(discriminator=...) 指定该字段，使 Pydantic 按判别值精确选择成员模型。适用于各成员模型可共享一个静态 Literal 判别字段、希望避免 Left-to-Right 模式歧义匹配的场景。

## Prompt

为共享判别字段的 Union 配置判别式校验：
1. 确认各联合成员模型都能声明同一个判别字段，且该字段取值为静态 Literal。
2. 在每个成员模型中声明该判别字段，类型为 Literal，取值为该成员对应的判别值（一个或多个）。
3. 在包含 Union 的字段上使用 Field(discriminator='<判别字段名>') 指定判别字段。
4. 校验：构造带判别值的输入，确认能按判别值路由到对应成员模型；对不匹配的判别值应产生校验错误。
5. 若成员间不存在可统一的判别字段，或判别值需运行时动态计算，则改用可调用 Discriminator 方案，不要强行套用本技能。

## Objective

为共享判别字段的 Union 配置判别式校验
## Applicable Signals

- 各联合成员模型可共享一个 Literal 判别字段
- 希望避免 Left-to-Right 模式的歧义匹配
- 需要按判别值精确选择成员模型

## Contraindications

- 成员模型之间不存在可统一的判别字段
- 判别值需要运行时动态计算而非静态 Literal

## Intervention Moves

- 在每个成员模型中声明同一判别字段，类型为 Literal
- 在 Union 字段上使用 Field(discriminator='<判别字段名>') 指定判别字段
- 用带判别值的输入验证路由是否正确

## Workflow Steps

- 确认各成员模型可共享同一判别字段且取值为静态 Literal
- 在每个成员模型中声明该判别字段为 Literal 类型
- 在 Union 字段上用 Field(discriminator=...) 指定判别字段
- 构造带判别值的输入验证路由，并确认不匹配判别值产生校验错误

## Constraints

- 判别字段在各成员模型中必须为 Literal 类型
- 判别字段名需与 Field(discriminator=...) 中指定的名称一致

## Cautions

- 若成员间无统一判别字段或判别值需动态计算，应改用可调用 Discriminator 方案

## Output Contract

- 带 discriminator 的 Union 字段，能按判别值（如 pet_type）正确路由到对应成员模型

## Example Therapist Responses

### Example 1

- Client/Input: class Cat(BaseModel): pet_type: Literal['cat']; meows: int
class Dog(BaseModel): pet_type: Literal['dog']; barks: float
class Model(BaseModel): pet: Union[Cat, Dog] = Field(discriminator='pet_type')
- Therapist/Output: 带 discriminator='pet_type' 的 Union 字段，按 pet_type 判别值路由到 Cat 或 Dog
- Notes: 判别字段在各成员模型中为 Literal 类型

## Triggers

- 各联合成员模型可共享一个 Literal 判别字段
- 希望避免 Left-to-Right 模式的歧义匹配
- 需要按判别值精确路由到对应成员模型

## Examples

### Example 1

Input:

  class Cat(BaseModel): pet_type: Literal['cat']; meows: int
  class Dog(BaseModel): pet_type: Literal['dog']; barks: float
  class Model(BaseModel): pet: Union[Cat, Dog] = Field(discriminator='pet_type')

Output:

  带 discriminator='pet_type' 的 Union 字段，按 pet_type 判别值路由到 Cat 或 Dog

Notes:

  判别字段在各成员模型中为 Literal 类型
