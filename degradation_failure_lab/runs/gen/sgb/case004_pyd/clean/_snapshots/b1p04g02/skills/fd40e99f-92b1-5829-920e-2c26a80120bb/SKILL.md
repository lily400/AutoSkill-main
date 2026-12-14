---
id: "fd40e99f-92b1-5829-920e-2c26a80120bb"
name: "判别联合建模"
description: "使用 discriminator（含 str 判别字段、callable Discriminator、嵌套判别）构建判别联合，实现按标签高效且明确的类型分派。适用于各候选类型存在可区分标签字段、需要避免联合验证歧义或性能问题的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "判别联合"
  - "discriminator"
  - "类型分派"
  - "验证建模"
triggers:
  - "各候选类型有可区分的标签字段"
  - "需要避免联合验证的歧义或性能问题"
  - "多态输入需要按标签进行类型分派"
examples:
  - input: "data = {'x': {'x': {'x': 'a'}}}"
    output: "DiscriminatedModel.model_validate(data).model_dump() 返回 {'x': {'x': {'x': 'a'}}}"
    notes: "嵌套判别结构在有效数据下正确分派与序列化"
---

# 判别联合建模

使用 discriminator（含 str 判别字段、callable Discriminator、嵌套判别）构建判别联合，实现按标签高效且明确的类型分派。适用于各候选类型存在可区分标签字段、需要避免联合验证歧义或性能问题的场景。

## Prompt

为多态输入建立基于判别字段的精确类型分派：确认各候选类型存在可靠判别字段，使用 discriminator 构建判别联合模型，必要时支持 str 判别字段、callable Discriminator 与嵌套判别，并验证有效数据能被正确分派与序列化。

## Objective

为多态输入建立基于判别字段的精确类型分派
## Applicable Signals

- 各候选类型有可区分的标签字段
- 需要避免联合验证的歧义或性能问题
- 存在嵌套多态结构需要逐层分派

## Contraindications

- 候选类型之间没有可靠判别字段
- 仅需简单二选一且无标签

## Intervention Moves

- 识别并确认判别字段
- 使用 discriminator 定义判别联合模型
- 对嵌套结构逐层设置判别
- 用有效数据验证分派与序列化结果

## Workflow Steps

- 确认各候选类型存在稳定且唯一的判别字段
- 使用 discriminator 构建判别联合模型定义
- 按需支持 str 判别字段、callable Discriminator 或嵌套判别
- 用有效数据执行 model_validate 并检查 model_dump 输出符合预期

## Constraints

- 判别字段必须在各候选类型中可靠区分
- 判别联合仅要求一个成员有效，需确保分派明确

## Cautions

- 无可靠判别字段时不应强行使用判别联合
- 嵌套判别需保证每层判别字段一致可用

## Output Contract

- 带 discriminator 的判别联合模型定义，且有效数据能被正确分派与序列化

## Example Therapist Responses

### Example 1

- Client/Input: data = {'x': {'x': {'x': 'a'}}}
- Therapist/Output: DiscriminatedModel.model_validate(data).model_dump() 返回 {'x': {'x': {'x': 'a'}}}
- Notes: 嵌套判别结构在有效数据下正确分派与序列化

## Triggers

- 各候选类型有可区分的标签字段
- 需要避免联合验证的歧义或性能问题
- 多态输入需要按标签进行类型分派

## Examples

### Example 1

Input:

  data = {'x': {'x': {'x': 'a'}}}

Output:

  DiscriminatedModel.model_validate(data).model_dump() 返回 {'x': {'x': {'x': 'a'}}}

Notes:

  嵌套判别结构在有效数据下正确分派与序列化
