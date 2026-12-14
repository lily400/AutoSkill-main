---
id: "e72e1c44-9272-5ebe-887b-745d89a6a478"
name: "TypeAdapter 前向引用命名空间解析"
description: "在构造 TypeAdapter 时显式提供与目标类型所在模块一致的 ns_resolver，以正确解析适配类型中的前向引用字符串或跨模块符号；必要时调用 rebuild 重建 pydantic-core schema。"
version: "0.1.0"
tags:
  - "pydantic"
  - "TypeAdapter"
  - "前向引用"
  - "命名空间"
  - "ns_resolver"
triggers:
  - "适配类型包含前向引用字符串"
  - "类型定义跨模块且符号可能被替换"
  - "TypeAdapter 验证结果与预期不符且怀疑命名空间解析问题"
examples:
  - input: "a.py 定义 IntList = list[int] 与 OuterDict = dict[str, 'IntList']；b.py 中 IntList = int 后构造 TypeAdapter(OuterDict)"
    output: "TypeAdapter(OuterDict) 无法确定 OuterDict 来源模块，前向引用可能解析到 b.py 中被替换的 IntList，导致验证未按预期失败"
    notes: "需显式提供 a.py 命名空间以正确解析"
---

# TypeAdapter 前向引用命名空间解析

在构造 TypeAdapter 时显式提供与目标类型所在模块一致的 ns_resolver，以正确解析适配类型中的前向引用字符串或跨模块符号；必要时调用 rebuild 重建 pydantic-core schema。

## Prompt

当适配类型包含前向引用字符串或跨模块符号时，先确认目标类型所在模块的命名空间，再构造 TypeAdapter 并传入正确的 ns_resolver。注意 TypeAdapter 无法像 BaseModel 那样自动确定类型来源模块，因此需显式提供命名空间；若解析结果与预期不符，可用 rebuild 尝试重建 schema。

## Objective

确保前向引用在正确命名空间下被解析
## Applicable Signals

- 适配类型包含前向引用字符串
- 类型定义跨模块且符号可能被替换
- TypeAdapter 验证行为与 BaseModel 不一致

## Contraindications

- 类型完全自包含且无前向引用
- 类型本身是 BaseModel 且可自动解析命名空间

## Intervention Moves

- 确认目标类型所在模块及其命名空间
- 构造 TypeAdapter 时传入正确的 ns_resolver
- 必要时调用 rebuild 重建 pydantic-core schema

## Workflow Steps

- 识别适配类型中是否存在前向引用字符串或跨模块符号
- 确定这些符号应在哪个模块命名空间中解析
- 构造 TypeAdapter 并传入与该命名空间一致的 ns_resolver
- 验证解析结果；若不符合预期，调用 rebuild 尝试重建 schema

## Constraints

- ns_resolver 必须对应被适配类型所在的正确命名空间
- TypeAdapter 实例不是类型，不能用作字段的类型注解

## Cautions

- TypeAdapter 无法确定类型来自哪个模块，跨模块前向引用可能解析到错误的符号而不报错
- 此行为与 BaseModel 在自身模块命名空间内解析前向引用的方式存在细微差异

## Output Contract

- 前向引用在预期命名空间下正确解析，验证行为符合预期

## Example Therapist Responses

### Example 1

- Client/Input: a.py 定义 IntList = list[int] 与 OuterDict = dict[str, 'IntList']；b.py 中 IntList = int 后构造 TypeAdapter(OuterDict)
- Therapist/Output: TypeAdapter(OuterDict) 无法确定 OuterDict 来源模块，前向引用可能解析到 b.py 中被替换的 IntList，导致验证未按预期失败
- Notes: 需显式提供 a.py 命名空间以正确解析

## Triggers

- 适配类型包含前向引用字符串
- 类型定义跨模块且符号可能被替换
- TypeAdapter 验证结果与预期不符且怀疑命名空间解析问题

## Examples

### Example 1

Input:

  a.py 定义 IntList = list[int] 与 OuterDict = dict[str, 'IntList']；b.py 中 IntList = int 后构造 TypeAdapter(OuterDict)

Output:

  TypeAdapter(OuterDict) 无法确定 OuterDict 来源模块，前向引用可能解析到 b.py 中被替换的 IntList，导致验证未按预期失败

Notes:

  需显式提供 a.py 命名空间以正确解析
