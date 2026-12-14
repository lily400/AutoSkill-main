---
id: "61c28c52-db0b-5e86-ae0f-d3df29beb6bd"
name: "字段校验器读取已校验数据"
description: "在 Pydantic 字段校验器中通过 ValidationInfo.data 访问已校验的其他字段，实现基于先前字段值的字段级跨字段校验，可作为 after 模型校验器的替代方案。"
version: "0.1.0"
tags:
  - "pydantic"
  - "field_validator"
  - "ValidationInfo"
  - "cross_field_validation"
triggers:
  - "字段校验需要引用已校验的其他字段"
  - "希望用字段校验器替代 after 模型校验器"
---

# 字段校验器读取已校验数据

在 Pydantic 字段校验器中通过 ValidationInfo.data 访问已校验的其他字段，实现基于先前字段值的字段级跨字段校验，可作为 after 模型校验器的替代方案。

## Prompt

当字段校验需要引用已校验的其他字段时，在字段校验器函数签名中追加 ValidationInfo 参数，通过 info.data 读取先前已校验字段值并据此完成校验；若校验不涉及其他字段或需要整体模型级后处理，则改用其他方式。

## Objective

在字段校验阶段利用已校验数据完成跨字段校验
## Applicable Signals

- 字段校验逻辑依赖同一模型中先前已校验的字段值
- 希望避免编写 after 模型校验器而改用字段级校验

## Contraindications

- 校验不涉及其他字段
- 需要整体模型级后处理逻辑

## Intervention Moves

- 在字段校验器可调用对象中增加 ValidationInfo 参数
- 通过 info.data 读取已校验的先前字段值
- 基于读取到的数据执行校验并返回结果

## Workflow Steps

- 确认当前校验需要引用其他已校验字段
- 在字段校验器函数签名中加入 ValidationInfo 参数
- 使用 info.data 属性获取已校验数据
- 基于该数据完成校验并返回校验结果

## Constraints

- 仅对字段校验器使用 data 属性访问已校验数据
- data 中仅包含在字段顺序上先于当前字段的已校验数据

## Cautions

- 若校验逻辑需要整体模型后处理，应改用模型校验器而非字段校验器

## Output Contract

- 字段校验器通过 info.data 读取先前字段并返回校验结果

## Triggers

- 字段校验需要引用已校验的其他字段
- 希望用字段校验器替代 after 模型校验器
