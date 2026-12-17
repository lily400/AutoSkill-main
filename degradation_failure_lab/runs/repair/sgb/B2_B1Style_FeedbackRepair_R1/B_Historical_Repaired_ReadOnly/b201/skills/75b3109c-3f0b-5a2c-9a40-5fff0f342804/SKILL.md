---
id: "75b3109c-3f0b-5a2c-9a40-5fff0f342804"
name: "标准库类型配置传播"
description: "当 Pydantic 模型嵌套未自带配置的 stdlib 类型（dataclass、TypedDict）并从字典/原始输入校验构造时，父模型配置会传播到子类型；子类型若已设 __pydantic_config__/@with_config 则不传播。对已构造 stdlib 实例的重校验传播源文未作规定（UNKNOWN 边界）。"
version: "0.1.0"
tags:
  - "pydantic"
  - "config"
  - "dataclass"
  - "typeddict"
  - "嵌套配置"
triggers:
  - "模型字段包含 dataclass 或 TypedDict"
  - "希望子类型沿用父模型配置"
  - "嵌套结构中出现配置未生效的疑问"
examples:
  - input: "父模型设置 model_config = ConfigDict(str_to_lower=True)，字段为未设配置的 dataclass 类型，传入 {'name': 'JOHN'}"
    output: "子类型实例化后 name 被转为小写，体现父配置传播"
    notes: "子类型若自带配置则不传播"
---

# 标准库类型配置传播

当 Pydantic 模型嵌套未自带配置的 stdlib 类型（dataclass、TypedDict）并从字典/原始输入校验构造时，父模型配置会传播到子类型；子类型若已设 __pydantic_config__/@with_config 则不传播。对已构造 stdlib 实例的重校验传播源文未作规定（UNKNOWN 边界）。

## Prompt

在通过父 Pydantic 模型从字典/原始输入数据（如 {'name': 'JOHN'}）校验构造含嵌套 stdlib 类型（dataclass、TypedDict）的实例时，确认父模型的 model_config 会传播到未自带配置的子类型。先检查子类型是否已显式设置自身配置（__pydantic_config__ 或 @with_config）：若已设置，则保留子类型配置、不覆盖、不传播；若未设置，则从字典输入构造时应用父模型配置传播。边界说明：冻结源文仅演示字典输入构造，未对传入已构造好的 dataclass/TypedDict 实例时的传播或重校验规则作出规定（UNKNOWN），禁止将该规则外推至已有实例。

## Objective

确保嵌套 stdlib 类型继承父模型配置
## Applicable Signals

- 父模型通过 ConfigDict 设置了配置项
- 字段类型为 stdlib dataclass 或 TypedDict，且输入为字典/原始数据待父模型校验构造
- 子类型未显式声明自身配置

## Contraindications

- 子类型已显式设置自身配置（__pydantic_config__ 或 @with_config，应保留其配置，不接受传播）
- 嵌套类型实为 Pydantic 模型或 Pydantic dataclass（各自保留配置边界，不传播）
- 需判定传入已构造好的 stdlib 实例是否重校验/传播（冻结源文未规定，属 UNKNOWN 边界）

## Intervention Moves

- 检查子类型是否已有自身配置
- 子类型无配置时依赖父模型配置传播
- 实例化嵌套结构验证配置生效

## Workflow Steps

- 识别父模型中嵌套的 stdlib 类型字段
- 检查该子类型是否已设置自身配置
- 若未设置，确认父模型配置会传播到子类型
- 实例化嵌套结构，验证子类型字段应用了父配置

## Constraints

- 不得覆盖子类型已显式设置的配置（__pydantic_config__ 或 @with_config）
- 仅在冻结源文支持的字典/原始输入校验构造场景下适用；已有实例传播行为在冻结源文中未规定（UNKNOWN），不得臆断生效

## Cautions

- 子类型自带配置时传播不生效，需以子类型配置为准
- 切勿将字典输入下的传播现象直接外推为对已构造 dataclass 实例的重校验规则

## Output Contract

- 嵌套 stdlib 类型实例化时应用父模型配置

## Example Therapist Responses

### Example 1

- Client/Input: 父模型设置 model_config = ConfigDict(str_to_lower=True)，字段为未设配置的 dataclass 类型，传入 {'name': 'JOHN'}
- Therapist/Output: 子类型实例化后 name 被转为小写，体现父配置传播
- Notes: 子类型若自带配置则不传播

## Triggers

- 模型字段包含 dataclass 或 TypedDict
- 希望子类型沿用父模型配置
- 嵌套结构中出现配置未生效的疑问

## Examples

### Example 1

Input:

  父模型设置 model_config = ConfigDict(str_to_lower=True)，字段为未设配置的 dataclass 类型，传入 {'name': 'JOHN'}

Output:

  子类型实例化后 name 被转为小写，体现父配置传播

Notes:

  子类型若自带配置则不传播
