---
id: "caa85df1-aadf-5fe0-b3b1-3e5ee0283929"
name: "可调用判别器联合类型验证"
description: "使用 Discriminator 配合可调用判别函数，在联合类型中按运行时值类型或结构选择匹配成员并完成验证。适用于联合成员无法用简单字符串标签区分、需要自定义判别逻辑的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "callable-discriminator"
  - "validation"
triggers:
  - "联合成员需要按运行时类型或结构区分"
  - "字符串判别器不足以表达判别逻辑"
  - "需要为联合类型字段自定义判别函数"
examples:
  - input: "value 字段联合 int 与 SpecialValue，判别函数对 int 返回 'int'、对 dict/BaseModel 返回 'model'；输入 {'value': {'value': 1}}"
    output: "验证成功，返回 value=SpecialValue(value=1)"
    notes: "按结构区分联合成员"
  - input: "同上模型，输入 {'value': 123}"
    output: "验证成功，返回 value=123"
    notes: "按运行时类型区分联合成员"
---

# 可调用判别器联合类型验证

使用 Discriminator 配合可调用判别函数，在联合类型中按运行时值类型或结构选择匹配成员并完成验证。适用于联合成员无法用简单字符串标签区分、需要自定义判别逻辑的场景。

## Prompt

当联合类型字段的成员无法用简单字符串标签区分时，为字段定义可调用判别函数：根据输入值的运行时类型或结构返回对应 Tag 标签；若无法识别则返回 None。将判别函数通过 Discriminator 与带 Tag 的联合成员绑定，然后执行模型验证。验证成功返回对应联合成员实例；判别函数返回 None 时抛出 union_tag_not_found 错误。

## Objective

通过可调用判别函数为联合类型字段选择正确成员并完成验证
## Applicable Signals

- 联合成员需要按运行时类型或结构区分
- 字符串判别器不足以表达判别逻辑

## Contraindications

- 联合成员可用简单字符串标签直接区分时优先用 str 判别器
- 判别函数无法覆盖所有输入类型时不应使用

## Intervention Moves

- 定义可调用判别函数，按输入类型或结构返回对应 Tag 标签
- 判别函数无法识别时返回 None
- 用 Annotated 将带 Tag 的联合成员与 Discriminator(判别函数) 绑定
- 执行模型验证并检查返回的联合成员实例

## Workflow Steps

- 编写判别函数：对输入值判断类型或结构，返回对应标签字符串
- 在判别函数中为无法识别的输入返回 None
- 为每个联合成员用 Tag 标注标签，并用 Annotated 与 Discriminator(判别函数) 组合
- 调用模型验证方法，确认返回对应联合成员实例
- 若判别函数返回 None，捕获并处理 union_tag_not_found 错误

## Constraints

- 判别函数返回值必须与联合成员的 Tag 标签一致
- 判别函数需覆盖所有预期输入类型，否则应返回 None

## Cautions

- 判别函数返回 None 时会触发 union_tag_not_found 错误，需在调用侧处理
- 可用 Annotated 模式将 Union 与 discriminator 信息归组以提升可读性

## Output Contract

- 模型成功验证并返回对应联合成员实例，或抛出 union_tag_not_found 错误

## Example Therapist Responses

### Example 1

- Client/Input: value 字段联合 int 与 SpecialValue，判别函数对 int 返回 'int'、对 dict/BaseModel 返回 'model'；输入 {'value': {'value': 1}}
- Therapist/Output: 验证成功，返回 value=SpecialValue(value=1)
- Notes: 按结构区分联合成员

### Example 2

- Client/Input: 同上模型，输入 {'value': 123}
- Therapist/Output: 验证成功，返回 value=123
- Notes: 按运行时类型区分联合成员

## Triggers

- 联合成员需要按运行时类型或结构区分
- 字符串判别器不足以表达判别逻辑
- 需要为联合类型字段自定义判别函数

## Examples

### Example 1

Input:

  value 字段联合 int 与 SpecialValue，判别函数对 int 返回 'int'、对 dict/BaseModel 返回 'model'；输入 {'value': {'value': 1}}

Output:

  验证成功，返回 value=SpecialValue(value=1)

Notes:

  按结构区分联合成员

### Example 2

Input:

  同上模型，输入 {'value': 123}

Output:

  验证成功，返回 value=123

Notes:

  按运行时类型区分联合成员
