---
id: "e0d9bda7-7a9b-5305-a67d-d1143298e1a4"
name: "get_default_value 默认值获取"
description: "通过 TypeAdapter.get_default_value 获取被包装类型的默认值，支持 strict 与 context 参数控制解析；适用于需要判断类型是否存在默认值并取得该值的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "默认值"
  - "配置解析"
triggers:
  - "需要判断被包装类型是否存在默认值"
  - "需要以 strict 或 context 参数控制默认值解析"
  - "需要在配置解析阶段取得类型默认值"
examples:
  - input: "adapter.get_default_value()"
    output: "Some[T] 或 None"
    notes: "未指定 strict 与 context 时使用默认 None"
---

# get_default_value 默认值获取

通过 TypeAdapter.get_default_value 获取被包装类型的默认值，支持 strict 与 context 参数控制解析；适用于需要判断类型是否存在默认值并取得该值的场景。

## Prompt

使用 TypeAdapter 的 get_default_value 获取被包装类型的默认值。按需传入 strict（是否严格检查类型）与 context（传给校验器的附加上下文），两者默认均为 None。根据返回结果判断：返回 Some[T] 表示存在默认值，返回 None 表示无默认值。仅用于默认值获取，不要在此步骤中执行验证或序列化。

## Objective

返回被包装类型的默认值（Some 包装或 None）
## Applicable Signals

- 需要判断类型是否存在默认值
- 需要以 strict 或 context 控制默认值解析

## Contraindications

- 类型无默认值语义或无需默认值

## Intervention Moves

- 调用 get_default_value，按需设置 strict 与 context
- 检查返回值是否为 Some 包装以判定默认值存在性

## Workflow Steps

- 确认被包装类型具备默认值语义
- 调用 get_default_value，按需传入 strict 与 context
- 解析返回值：Some[T] 表示存在默认值，None 表示无默认值

## Constraints

- strict 与 context 均为可选参数，默认 None
- 仅执行默认值获取，不混入验证或序列化步骤

## Cautions

- 返回 None 表示无默认值，而非默认值为 None，需区分二者

## Output Contract

- 返回 Some[T]（存在默认值）或 None（无默认值）

## Example Therapist Responses

### Example 1

- Client/Input: adapter.get_default_value()
- Therapist/Output: Some[T] 或 None
- Notes: 未指定 strict 与 context 时使用默认 None

## Triggers

- 需要判断被包装类型是否存在默认值
- 需要以 strict 或 context 参数控制默认值解析
- 需要在配置解析阶段取得类型默认值

## Examples

### Example 1

Input:

  adapter.get_default_value()

Output:

  Some[T] 或 None

Notes:

  未指定 strict 与 context 时使用默认 None
