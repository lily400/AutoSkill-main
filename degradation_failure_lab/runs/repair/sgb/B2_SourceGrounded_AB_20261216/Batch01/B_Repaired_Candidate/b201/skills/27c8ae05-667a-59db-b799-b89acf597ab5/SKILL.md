---
id: "27c8ae05-667a-59db-b799-b89acf597ab5"
name: "Pydantic 模型配置应用"
description: "通过 model_config 类属性（ConfigDict 或普通字典）或类参数为 Pydantic BaseModel 设置配置项（如 str_max_length），使校验行为按配置生效；V1 Config 内部类仅作已弃用兼容提示。适用于需要为 BaseModel 定制校验约束的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "模型配置"
  - "校验约束"
  - "BaseModel"
triggers:
  - "需要为 BaseModel 设置校验约束"
  - "需要以字典或类参数方式传入配置"
  - "需要验证模型配置项是否生效"
examples:
  - input: "为模型设置 str_max_length=5 后传入 'abcdef'"
    output: "触发 ValidationError：String should have at most 5 characters [type=string_too_long]"
    notes: "验证配置项已生效"
---

# Pydantic 模型配置应用

通过 model_config 类属性（ConfigDict 或普通字典）或类参数为 Pydantic BaseModel 设置配置项（如 str_max_length），使校验行为按配置生效；V1 Config 内部类仅作已弃用兼容提示。适用于需要为 BaseModel 定制校验约束的场景。

## Prompt

当需要为 Pydantic BaseModel 定制校验约束时，优先选用 Pydantic V2 声明方式——在类体内使用 model_config = ConfigDict(...)（或普通字典）或传入类参数（如 frozen=True）——将配置项应用到模型上，然后实例化模型验证配置是否按预期生效。注意 V1 内部类 Config 在 V2 中虽仍受支持但已弃用，不应作为首选方式。

## Objective

为 Pydantic 模型正确应用配置值以控制校验行为
## Applicable Signals

- 模型需要定制校验约束（如字符串最大长度）
- 调用方希望以类参数或普通字典形式声明配置

## Contraindications

- 配置目标不是 Pydantic 模型
- 需要跨类型统一配置时（应使用 TypeAdapter 配置）
- 配置目标为 Pydantic dataclass 或 @validate_call 装饰器

## Intervention Moves

- 优先选择 V2 配置声明方式：model_config（ConfigDict 或普通字典）或类参数（仅在兼容排查时识别已弃用 V1 Config 类）
- 将配置项（如 str_max_length）应用到目标 BaseModel
- 实例化模型并触发校验以确认配置生效

## Workflow Steps

- 确认目标为 Pydantic BaseModel 且需要定制校验约束
- 优先选择 V2 配置声明方式：model_config（ConfigDict 或普通字典）或类参数（仅在兼容排查时识别已弃用 V1 Config 类）
- 将配置项应用到模型定义
- 实例化模型并传入触发校验的输入
- 检查是否产生预期的校验错误（如 string_too_long）

## Constraints

- Config 内部类在 Pydantic V2 中仍受支持但已弃用，优先使用 model_config = ConfigDict(...)、普通字典或类参数方式
- 配置项需与目标校验行为匹配

## Cautions

- 使用已弃用的 Config 类可能在未来版本中失效
- 配置未生效时需检查声明方式是否被模型正确识别

## Output Contract

- 模型按配置项产生预期校验结果（如超长字符串触发 string_too_long 错误）

## Example Therapist Responses

### Example 1

- Client/Input: 为模型设置 str_max_length=5 后传入 'abcdef'
- Therapist/Output: 触发 ValidationError：String should have at most 5 characters [type=string_too_long]
- Notes: 验证配置项已生效

## Triggers

- 需要为 BaseModel 设置校验约束
- 需要以字典或类参数方式传入配置
- 需要验证模型配置项是否生效

## Examples

### Example 1

Input:

  为模型设置 str_max_length=5 后传入 'abcdef'

Output:

  触发 ValidationError：String should have at most 5 characters [type=string_too_long]

Notes:

  验证配置项已生效
