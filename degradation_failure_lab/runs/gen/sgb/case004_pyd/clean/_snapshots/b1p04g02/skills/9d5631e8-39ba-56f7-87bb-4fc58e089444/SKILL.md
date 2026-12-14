---
id: "9d5631e8-39ba-56f7-87bb-4fc58e089444"
name: "可调用 Discriminator 的联合类型校验"
description: "使用 Annotated + Tag + Discriminator(可调用函数) 为 Union 成员打标签，并通过自定义判别函数从输入中提取判别值，从而在验证时选择正确的联合成员。适用于联合成员无法用单一字面量字段区分、需要自定义逻辑提取判别键的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "tag"
  - "validation"
triggers:
  - "联合成员没有统一的字面量判别字段"
  - "需要根据输入内容动态决定判别值"
  - "联合成员包含模型与原始类型的组合"
examples:
  - input: "Union[Annotated[ApplePie, Tag('apple')], Annotated[PumpkinPie, Tag('pumpkin')]] 配合 Discriminator(get_discriminator_value)"
    output: "model_validate({'dessert': {'fruit': 'apple', 'time_to_cook': 60, 'num_ingredients': 8}}) 返回 dessert=ApplePie(...)"
    notes: "判别函数从 fruit/filling 字段提取判别值"
---

# 可调用 Discriminator 的联合类型校验

使用 Annotated + Tag + Discriminator(可调用函数) 为 Union 成员打标签，并通过自定义判别函数从输入中提取判别值，从而在验证时选择正确的联合成员。适用于联合成员无法用单一字面量字段区分、需要自定义逻辑提取判别键的场景。

## Prompt

当 Union 成员无法用单一 Literal 字段区分时，为每个成员用 Annotated[Model, Tag('...')] 打标签，并在 Union 外层用 Annotated[..., Discriminator(callable)] 指定判别函数。判别函数需同时兼容 dict 输入与对象输入：dict 用 .get 提取判别键，对象用 getattr 提取。配置完成后用 model_validate 验证输入能正确路由到对应成员实例。

## Objective

为 Union 类型配置可调用判别器，使验证能正确路由到匹配的成员模型
## Applicable Signals

- 联合成员没有统一的字面量判别字段
- 需要根据输入内容动态决定判别值
- 联合成员包含模型与原始类型的组合

## Contraindications

- 联合成员已有单一 Literal 字段可直接作为判别器
- 仅需简单从左到右尝试校验

## Intervention Moves

- 为每个 Union 成员用 Annotated[Model, Tag('...')] 打标签
- 定义判别函数，兼容 dict 与对象两种输入形态
- 在 Union 外层用 Annotated[..., Discriminator(callable)] 绑定判别函数
- 用 model_validate 验证输入路由到正确成员

## Workflow Steps

- 确认联合成员无法用单一字面量字段区分，需要自定义判别逻辑
- 为每个成员模型添加 Annotated[Model, Tag('标签值')]
- 编写判别函数：dict 输入用 .get 提取判别键，对象输入用 getattr 提取
- 在 Union 外层包裹 Annotated[Union[...], Discriminator(判别函数)]
- 调用 model_validate 验证输入被正确解析为对应成员实例

## Constraints

- 判别函数必须对 dict 与对象两种输入形态都返回判别值
- 每个 Union 成员必须带有唯一 Tag
- Tag 值与判别函数返回值需一致对应

## Cautions

- 判别函数返回 None 或未知值时会导致校验失败
- 成员间字段重叠时需确保判别键能唯一区分

## Output Contract

- 带有 Discriminator 与 Tag 注解的 Union 字段，且 model_validate 能正确返回对应成员实例

## Example Therapist Responses

### Example 1

- Client/Input: Union[Annotated[ApplePie, Tag('apple')], Annotated[PumpkinPie, Tag('pumpkin')]] 配合 Discriminator(get_discriminator_value)
- Therapist/Output: model_validate({'dessert': {'fruit': 'apple', 'time_to_cook': 60, 'num_ingredients': 8}}) 返回 dessert=ApplePie(...)
- Notes: 判别函数从 fruit/filling 字段提取判别值

## Triggers

- 联合成员没有统一的字面量判别字段
- 需要根据输入内容动态决定判别值
- 联合成员包含模型与原始类型的组合

## Examples

### Example 1

Input:

  Union[Annotated[ApplePie, Tag('apple')], Annotated[PumpkinPie, Tag('pumpkin')]] 配合 Discriminator(get_discriminator_value)

Output:

  model_validate({'dessert': {'fruit': 'apple', 'time_to_cook': 60, 'num_ingredients': 8}}) 返回 dessert=ApplePie(...)

Notes:

  判别函数从 fruit/filling 字段提取判别值
