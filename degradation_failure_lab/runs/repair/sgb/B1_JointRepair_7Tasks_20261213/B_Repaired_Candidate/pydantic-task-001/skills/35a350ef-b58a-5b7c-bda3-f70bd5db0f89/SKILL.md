---
id: "35a350ef-b58a-5b7c-bda3-f70bd5db0f89"
name: "Pydantic 验证器执行顺序控制"
description: "依据验证器类型与声明顺序确定多个验证器的执行次序，避免依赖错乱。适用于同一字段或模型存在多个验证器、且校验结果依赖执行先后时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validators"
  - "ordering"
  - "验证器编排"
triggers:
  - "同一字段或模型存在多个验证器"
  - "校验结果依赖验证器执行先后"
---

# Pydantic 验证器执行顺序控制

依据验证器类型与声明顺序确定多个验证器的执行次序，避免依赖错乱。适用于同一字段或模型存在多个验证器、且校验结果依赖执行先后时。

## Prompt

当同一字段或模型存在多个验证器时，先识别每个验证器的类型（field 的 before/after/plain/wrap，model 的 before/after/wrap）与声明顺序，再据此推断实际执行次序，并给出顺序说明或调整方案。若仅存在单个验证器，无需使用本技能。

## Objective

明确并控制多个验证器的执行顺序
## Applicable Signals

- 同一字段或模型存在多个验证器
- 校验结果依赖验证器执行先后

## Contraindications

- 仅存在单个验证器

## Intervention Moves

- 识别每个验证器的类型（field before/after/plain/wrap、model before/after/wrap）
- 结合声明顺序推断实际执行次序
- 给出顺序说明或调整方案

## Workflow Steps

- 列出同一字段或模型上的全部验证器及其类型
- 按类型与声明顺序推断执行次序
- 输出顺序说明或调整方案

## Constraints

- 仅在存在多个验证器且顺序影响结果时使用

## Cautions

- 不同验证器类型（before/after/plain/wrap）的执行时机不同，需分别对待

## Output Contract

- 给出验证器执行顺序说明或调整方案

## Triggers

- 同一字段或模型存在多个验证器
- 校验结果依赖验证器执行先后

同一字段使用 `Annotated` 时，before 与 wrap 校验器从右向左启动，after 校验器随后从左向右运行。wrap 的 handler 运行其包裹的校验链，回调中 handler 之后的语句在 handler 返回时继续。
