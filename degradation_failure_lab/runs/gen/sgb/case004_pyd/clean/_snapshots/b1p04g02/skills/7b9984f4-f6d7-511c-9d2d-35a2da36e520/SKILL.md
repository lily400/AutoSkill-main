---
id: "7b9984f4-f6d7-511c-9d2d-35a2da36e520"
name: "联合验证错误诊断"
description: "解读 Pydantic 联合类型（Union）验证失败时的错误信息，定位各联合成员的失败原因，并据此调整模型或输入。适用于联合字段校验报错排查。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation_error"
  - "debugging"
  - "error_diagnosis"
triggers:
  - "联合字段抛出 ValidationError"
  - "需判断哪个联合成员校验失败"
  - "联合类型校验结果与预期不符"
  - "Union 字段校验抛出 ValidationError"
  - "需向调用方说明各成员失败原因"
  - "排查为何 Union 无成员匹配"
examples:
  - input: "联合字段 id: int | str 在 lax 模式下输入 '456'，结果被解析为 int 而非 str"
    output: "成员 int 先匹配成功导致结果类型与预期不符；建议调整成员顺序或使用 strict 模式"
    notes: "左到右模式下的意外结果"
---

# 联合验证错误诊断

解读 Pydantic 联合类型（Union）验证失败时的错误信息，定位各联合成员的失败原因，并据此调整模型或输入。适用于联合字段校验报错排查。

## Prompt

当联合字段抛出 ValidationError 时，逐条读取错误信息，识别每个联合成员的失败原因，判断是输入不匹配、模式（lax/strict）不当还是成员顺序/判别器配置问题，最后给出修正建议。

## Objective

从联合验证错误中定位成员失败原因
## Applicable Signals

- 联合字段抛出 ValidationError
- 需判断哪个联合成员校验失败
- Union 字段校验抛出 ValidationError
- 需要向调用方解释各成员失败原因

## Contraindications

- 错误与联合类型无关
- 仅需调整验证模式
- 验证已成功
- 错误与 Union 无关

## Intervention Moves

- 读取错误信息中每个联合成员对应的失败条目
- 区分输入不匹配、模式不当与成员顺序/判别器配置问题
- 给出模型或输入的修正建议
- 从 ValidationError 中提取针对 Union 字段的错误条目
- 按 Union 成员分组整理各成员的失败原因
- 汇总诊断结论，说明为何无成员匹配

## Workflow Steps

- 捕获并读取 ValidationError 的错误详情
- 逐条对应到各联合成员，记录每个成员的失败原因
- 判断根因类别（输入不匹配 / 模式不当 / 成员顺序或判别器配置）
- 输出各成员失败原因清单及修正建议
- 捕获 Union 字段校验产生的 ValidationError
- 提取该 Union 字段相关的错误条目
- 按各 Union 成员归类失败原因
- 输出各成员失败原因清单与不匹配诊断结论

## Constraints

- 仅针对联合类型相关错误进行诊断
- 不扩展到与联合无关的错误排查
- 仅处理 Union 校验失败场景
- 不在此步骤修改模型或模式配置

## Cautions

- lax 模式下数值字符串可能被首个成员接受，导致结果与预期不符，需注意成员顺序影响
- 错误信息可能涉及多个成员，需明确区分归属

## Output Contract

- 各联合成员失败原因清单及修正建议
- 输出各 Union 成员的失败原因清单以定位不匹配问题

## Example Therapist Responses

### Example 1

- Client/Input: 联合字段 id: int | str 在 lax 模式下输入 '456'，结果被解析为 int 而非 str
- Therapist/Output: 成员 int 先匹配成功导致结果类型与预期不符；建议调整成员顺序或使用 strict 模式
- Notes: 左到右模式下的意外结果

## Triggers

- 联合字段抛出 ValidationError
- 需判断哪个联合成员校验失败
- 联合类型校验结果与预期不符
- Union 字段校验抛出 ValidationError
- 需向调用方说明各成员失败原因
- 排查为何 Union 无成员匹配

## Examples

### Example 1

Input:

  联合字段 id: int | str 在 lax 模式下输入 '456'，结果被解析为 int 而非 str

Output:

  成员 int 先匹配成功导致结果类型与预期不符；建议调整成员顺序或使用 strict 模式

Notes:

  左到右模式下的意外结果
