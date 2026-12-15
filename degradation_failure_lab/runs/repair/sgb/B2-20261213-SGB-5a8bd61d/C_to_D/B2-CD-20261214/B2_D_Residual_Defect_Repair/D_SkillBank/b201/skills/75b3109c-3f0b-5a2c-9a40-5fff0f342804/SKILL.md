---
id: "75b3109c-3f0b-5a2c-9a40-5fff0f342804"
name: "标准库类型配置传播"
description: "当 Pydantic 模型嵌套 stdlib 类型（dataclass、TypedDict）时，将父模型配置传播到子类型，除非子类型自带配置；用于嵌套结构配置继承场景。"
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

当 Pydantic 模型嵌套 stdlib 类型（dataclass、TypedDict）时，将父模型配置传播到子类型，除非子类型自带配置；用于嵌套结构配置继承场景。

## Prompt

在定义或审查含嵌套 stdlib 类型（dataclass、TypedDict）的 Pydantic 模型时，确认父模型的 model_config 会传播到这些子类型。先检查子类型是否已显式设置自身配置：若已设置，则保留子类型配置、不覆盖；若未设置，则依赖父模型配置传播。可用源文的字典构造示例检查配置传播。标准库 dataclass 或 TypedDict 可通过 with_config 或 __pydantic_config__ 声明自有配置。若父级设置 str_to_lower=True，未配置的标准库 dataclass 可继承该设置。若子级显式设置 str_to_lower=False，则遵守子级配置，保留输入大小写。

## Objective

确保嵌套 stdlib 类型继承父模型配置
## Applicable Signals

- 父模型通过 ConfigDict 设置了配置项
- 字段类型为 dataclass 或 TypedDict
- 子类型未显式声明自身配置

## Contraindications

- 子类型已显式设置自身配置（应保留其配置）
- 嵌套类型不是 stdlib 类型（dataclass、TypedDict）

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

- 不得覆盖子类型已显式设置的配置
- 仅适用于 stdlib 类型（dataclass、TypedDict）的配置传播

## Cautions

- 子类型自带配置时传播不生效，需以子类型配置为准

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
