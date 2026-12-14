---
id: "ff5f43df-2fdd-515a-b135-1f8ef524b394"
name: "联合验证错误定制与标签化"
description: "当联合（Union）验证失败且错误信息难以理解，或复杂类型需要区分各分支错误来源时，使用 custom_error_type/custom_error_message/custom_error_context 定制联合验证失败信息，并用 Tag 标注各联合分支以简化错误消息，提升错误可读性与可诊断性。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation-error"
  - "tag"
  - "错误诊断"
triggers:
  - "联合验证失败信息难以理解"
  - "复杂类型需要区分各分支错误来源"
  - "需要定制 ValidationError 的 type/msg/ctx"
examples:
  - input: "Union[DoubledList, StringsMap] 验证失败，错误信息难以阅读"
    output: "Union[Annotated[DoubledList, Tag('DoubledList')], Annotated[StringsMap, Tag('StringsMap')]]，错误消息按分支标签区分"
    notes: "Tag 标注简化复杂类型的错误消息"
---

# 联合验证错误定制与标签化

当联合（Union）验证失败且错误信息难以理解，或复杂类型需要区分各分支错误来源时，使用 custom_error_type/custom_error_message/custom_error_context 定制联合验证失败信息，并用 Tag 标注各联合分支以简化错误消息，提升错误可读性与可诊断性。

## Prompt

针对联合（Union）验证失败场景，先判断错误信息是否难以理解或需要区分分支来源；若是，则通过 custom_error_type/custom_error_message/custom_error_context 定制 ValidationError 的 type/msg/ctx 属性，或为每个联合分支用 Annotated[..., Tag('名称')] 标注以简化复杂类型的错误消息；最后确认联合定义与 ValidationError 输出更清晰可诊断。

## Objective

提升联合验证失败时的错误可读性与可诊断性
## Applicable Signals

- 联合验证失败信息难以理解
- 复杂类型需要区分各分支错误来源

## Contraindications

- 验证已通过无需诊断
- 错误信息已足够清晰

## Intervention Moves

- 使用 custom_error_type 定制 ValidationError 的 type 属性
- 使用 custom_error_message 定制 ValidationError 的 msg 属性
- 使用 custom_error_context 定制 ValidationError 的 ctx 属性
- 用 Annotated[..., Tag('名称')] 为每个联合分支标注以简化错误消息

## Workflow Steps

- 判断联合验证失败信息是否难以理解或需区分分支来源
- 选择定制方式：custom_error_type/message/context 或 Tag 标注
- 为复杂类型各分支添加 Tag 标注或定制错误属性
- 验证联合定义并确认 ValidationError 输出更清晰可诊断

## Constraints

- 仅在联合验证失败且错误信息不足时使用
- 定制错误属性需对应 ValidationError 的 type/msg/ctx 语义

## Cautions

- Tag 标注主要用于简化复杂类型的错误消息，不改变验证匹配逻辑

## Output Contract

- 带定制错误或 Tag 标注的联合定义及更清晰的 ValidationError 输出

## Example Therapist Responses

### Example 1

- Client/Input: Union[DoubledList, StringsMap] 验证失败，错误信息难以阅读
- Therapist/Output: Union[Annotated[DoubledList, Tag('DoubledList')], Annotated[StringsMap, Tag('StringsMap')]]，错误消息按分支标签区分
- Notes: Tag 标注简化复杂类型的错误消息

## Triggers

- 联合验证失败信息难以理解
- 复杂类型需要区分各分支错误来源
- 需要定制 ValidationError 的 type/msg/ctx

## Examples

### Example 1

Input:

  Union[DoubledList, StringsMap] 验证失败，错误信息难以阅读

Output:

  Union[Annotated[DoubledList, Tag('DoubledList')], Annotated[StringsMap, Tag('StringsMap')]]，错误消息按分支标签区分

Notes:

  Tag 标注简化复杂类型的错误消息
