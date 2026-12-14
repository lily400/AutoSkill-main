---
id: "45a12509-6709-5e58-94ee-2f33e4ab72d7"
name: "嵌套判别联合建模"
description: "通过嵌套 Annotated 类型组合多个判别器，为同一字段构建多级判别联合模型；当单一判别器不足以区分成员、且联合成员可按层级分组并各自拥有独立判别键时使用。"
version: "0.1.0"
tags:
  - "pydantic"
  - "discriminated_union"
  - "nested_annotated"
  - "union_modeling"
triggers:
  - "需要在一个字段上组合多个判别器"
  - "联合成员可按层级分组且每组有独立判别键"
  - "单一判别器无法唯一区分所有联合成员"
examples:
  - input: "需要区分 pet_type 为 cat 时再按 color 区分 black/white，dog 则单独一类"
    output: "Cat = Annotated[Union[BlackCat, WhiteCat], Field(discriminator='color')]；Pet = Annotated[Union[Cat, Dog], Field(discriminator='pet_type')]"
    notes: "外层按 pet_type 分组，内层按 color 细分"
  - input: "仅需对联合本身校验：{'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'}"
    output: "TypeAdapter(Pet).validate_python(...) 返回 BlackCat 实例"
    notes: "使用 TypeAdapter 而非 BaseModel 继承"
---

# 嵌套判别联合建模

通过嵌套 Annotated 类型组合多个判别器，为同一字段构建多级判别联合模型；当单一判别器不足以区分成员、且联合成员可按层级分组并各自拥有独立判别键时使用。

## Prompt

当需要在一个字段上组合多个判别器时，按层级构建嵌套 Annotated 判别联合：先为每个子组定义成员模型并设置组内判别字段，用 Annotated[Union[...], Field(discriminator=...)] 封装为子联合类型；再将子联合与其它成员组合，用外层判别字段再次封装为顶层联合类型；最后在 BaseModel 字段或 TypeAdapter 上使用该顶层类型进行校验。

## Objective

用嵌套判别器构建可复用的多级判别联合类型
## Applicable Signals

- 同一字段存在多个可区分维度
- 成员集合可先按一个判别键分组，组内再按另一判别键细分
- 希望获得比普通 Union 更简洁的校验错误信息

## Contraindications

- 单一判别器已能唯一区分所有成员
- 成员之间无稳定的判别字段

## Intervention Moves

- 为每个子组成员模型声明组内 Literal 判别字段
- 用 Annotated[Union[子组成员...], Field(discriminator=组内判别键)] 定义子联合类型
- 将子联合与其它成员组合，用外层判别字段再次封装为顶层联合类型
- 在 BaseModel 字段或 TypeAdapter 上引用顶层联合类型进行校验

## Workflow Steps

- 识别联合成员的层级分组及各组的判别键
- 为每个子组成员模型声明对应的 Literal 判别字段
- 用 Annotated[Union[...], Field(discriminator=...)] 封装每个子联合
- 将子联合与其它成员组合，用外层判别字段封装为顶层联合类型
- 在 BaseModel 字段或 TypeAdapter 上使用顶层类型并验证校验行为

## Constraints

- 每个字段只能设置一个判别器，多判别器需通过嵌套 Annotated 实现
- 各层判别字段需为稳定的 Literal 值
- 仅当需要单独校验联合本身时才使用 TypeAdapter，否则在 BaseModel 字段中引用

## Cautions

- 嵌套层级过深会增加模型复杂度，应仅在确有分组必要时使用
- 判别字段缺失或取值不在 Literal 集合内会导致校验失败

## Output Contract

- 可复用的嵌套 Annotated 判别联合类型定义，可在 BaseModel 字段或 TypeAdapter 中直接引用校验。

## Example Therapist Responses

### Example 1

- Client/Input: 需要区分 pet_type 为 cat 时再按 color 区分 black/white，dog 则单独一类
- Therapist/Output: Cat = Annotated[Union[BlackCat, WhiteCat], Field(discriminator='color')]；Pet = Annotated[Union[Cat, Dog], Field(discriminator='pet_type')]
- Notes: 外层按 pet_type 分组，内层按 color 细分

### Example 2

- Client/Input: 仅需对联合本身校验：{'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'}
- Therapist/Output: TypeAdapter(Pet).validate_python(...) 返回 BlackCat 实例
- Notes: 使用 TypeAdapter 而非 BaseModel 继承

## Triggers

- 需要在一个字段上组合多个判别器
- 联合成员可按层级分组且每组有独立判别键
- 单一判别器无法唯一区分所有联合成员

## Examples

### Example 1

Input:

  需要区分 pet_type 为 cat 时再按 color 区分 black/white，dog 则单独一类

Output:

  Cat = Annotated[Union[BlackCat, WhiteCat], Field(discriminator='color')]；Pet = Annotated[Union[Cat, Dog], Field(discriminator='pet_type')]

Notes:

  外层按 pet_type 分组，内层按 color 细分

### Example 2

Input:

  仅需对联合本身校验：{'pet_type': 'cat', 'color': 'black', 'black_name': 'felix'}

Output:

  TypeAdapter(Pet).validate_python(...) 返回 BlackCat 实例

Notes:

  使用 TypeAdapter 而非 BaseModel 继承
