---
id: "32c608ca-5626-593c-975b-7b777abf7103"
name: "模型 before 验证器实现"
description: "使用 @model_validator(mode='before') 在 Pydantic 处理前对原始输入执行自定义校验，处理非字典输入并提前拒绝非法字段。适用于需要在解析前检查原始输入或拒绝不应出现字段的场景。"
version: "0.1.0"
tags:
  - "pydantic"
  - "model_validator"
  - "before"
  - "校验"
triggers:
  - "需要在 Pydantic 解析前检查原始输入"
  - "需要拒绝不应出现的字段"
  - "需要在其他验证器处理前提前终止验证"
examples:
  - input: "需要在模型解析前拒绝包含 'card_number' 字段的输入"
    output: "@model_validator(mode='before')\n@classmethod\ndef check_card_number_not_present(cls, data: Any) -> Any:\n    if isinstance(data, dict):\n        if 'card_number' in data:\n            raise ValueError(\"'card_number' should not be included\")\n    return data"
    notes: "data 使用 Any 类型标注，且仅在字典输入时检查字段"
---

# 模型 before 验证器实现

使用 @model_validator(mode='before') 在 Pydantic 处理前对原始输入执行自定义校验，处理非字典输入并提前拒绝非法字段。适用于需要在解析前检查原始输入或拒绝不应出现字段的场景。

## Prompt

实现一个 @model_validator(mode='before') 的类方法：将 data 参数类型标注为 Any（before 验证器接收原始输入，可能是任意类型）；先判断输入是否为 dict，仅在为 dict 时检查目标字段是否存在，若存在不应出现的字段则抛出 ValueError；最后返回原始 data 以继续后续验证。注意 from_attributes 配置下 data 可能是任意类实例，不要假设一定是字典。

## Objective

在模型验证前对原始输入执行自定义校验
## Applicable Signals

- 需要在 Pydantic 解析前检查原始输入
- 需要拒绝不应出现的字段

## Contraindications

- 校验依赖已解析的模型字段值

## Intervention Moves

- 将 data 参数类型标注为 Any
- 判断输入是否为 dict 后再检查字段
- 发现非法字段时抛出 ValueError
- 返回原始 data 以继续验证

## Workflow Steps

- 定义 @model_validator(mode='before') 装饰的 @classmethod
- 将 data 参数类型标注为 Any
- 判断 data 是否为 dict，仅在为 dict 时检查目标字段
- 若存在不应出现的字段则抛出 ValueError
- 返回原始 data

## Constraints

- before 验证器接收原始输入，类型标注应为 Any
- 不要假设输入一定是字典（from_attributes 下可能是任意类实例）

## Cautions

- 仅在 isinstance(data, dict) 时检查字段，避免对非字典输入误判

## Output Contract

- 返回原始数据或抛出 ValueError 的 before 验证器方法

## Example Therapist Responses

### Example 1

- Client/Input: 需要在模型解析前拒绝包含 'card_number' 字段的输入
- Therapist/Output: @model_validator(mode='before')
@classmethod
def check_card_number_not_present(cls, data: Any) -> Any:
    if isinstance(data, dict):
        if 'card_number' in data:
            raise ValueError("'card_number' should not be included")
    return data
- Notes: data 使用 Any 类型标注，且仅在字典输入时检查字段

## Triggers

- 需要在 Pydantic 解析前检查原始输入
- 需要拒绝不应出现的字段
- 需要在其他验证器处理前提前终止验证

## Examples

### Example 1

Input:

  需要在模型解析前拒绝包含 'card_number' 字段的输入

Output:

  @model_validator(mode='before')
  @classmethod
  def check_card_number_not_present(cls, data: Any) -> Any:
      if isinstance(data, dict):
          if 'card_number' in data:
              raise ValueError("'card_number' should not be included")
      return data

Notes:

  data 使用 Any 类型标注，且仅在字典输入时检查字段
