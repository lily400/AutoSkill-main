---
id: "d765e400-3db6-5a34-9b84-54155d4d2977"
name: "Pydantic 验证器模式选择"
description: "根据校验目标为 Pydantic 模型选择并落地正确的自定义验证器模式：单字段校验用字段验证器（annotated 或装饰器模式），跨字段或整体模型校验用模型验证器，并明确 before/after 模式与适用边界。"
version: "0.1.0"
tags:
  - "pydantic"
  - "validator"
  - "field_validator"
  - "model_validator"
  - "annotated"
triggers:
  - "需要为单个字段添加自定义校验"
  - "需要跨字段或整体模型校验"
  - "不确定用 annotated 还是装饰器模式"
  - "需要决定 before 还是 after 校验时机"
examples:
  - input: "需要把传入的单个数字字段统一转成列表后再校验。"
    output: "选择字段验证器 before 模式（annotated 或装饰器），value 类型提示为 Any，处理原始输入后仍由 Pydantic 对 list[int] 执行校验。"
    notes: "before 验证器需覆盖 tuple 等其他序列输入。"
---

# Pydantic 验证器模式选择

根据校验目标为 Pydantic 模型选择并落地正确的自定义验证器模式：单字段校验用字段验证器（annotated 或装饰器模式），跨字段或整体模型校验用模型验证器，并明确 before/after 模式与适用边界。

## Prompt

先判断校验目标是单字段还是跨字段/整体模型。单字段优先考虑 annotated 模式（Annotated 类型 + AfterValidator/BeforeValidator），需要复用或复杂逻辑时用装饰器模式（@field_validator）。跨字段或整体模型校验用 @model_validator。明确选择 before 还是 after：before 拿到原始输入（类型可为 Any，需自行覆盖所有可能的输入形态），after 拿到已通过类型校验的值。选定后给出对应代码骨架，并说明该模式为何匹配需求。

## Objective

为给定校验需求选择并落地正确的 Pydantic 验证器模式
## Applicable Signals

- 校验只涉及单个字段
- 校验需要访问多个字段或整个模型
- 需要在类型校验前处理原始输入
- 需要在类型校验后做进一步约束

## Contraindications

- 仅需内置字段约束即可满足
- 校验逻辑与模型无关

## Intervention Moves

- 区分单字段与跨字段/整体模型校验目标
- 单字段时在 annotated 模式与装饰器模式间选择
- 跨字段或整体模型时选用模型验证器
- 确定 before 或 after 校验时机
- 输出对应代码骨架并说明选择理由

## Workflow Steps

- 识别校验目标：单字段、跨字段还是整体模型。
- 单字段：优先 annotated 模式；需复用或逻辑复杂时用 @field_validator 装饰器模式。
- 跨字段或整体模型：使用 @model_validator。
- 确定 before/after：before 处理原始输入（类型可为 Any，需覆盖所有可能输入形态），after 处理已校验值。
- 给出选定模式的代码骨架，并说明为何匹配需求。

## Constraints

- before 验证器接收原始输入，类型提示可为 Any，必须自行覆盖所有可能的输入形态（如 tuple 等序列类型）。
- 无论 before 验证器对原始输入做了什么处理，Pydantic 仍会对目标类型执行校验。

## Cautions

- before 模式灵活性更高，但需承担覆盖所有输入情况的责任。
- 不要为仅需内置约束的场景引入自定义验证器。

## Output Contract

- 给出选定的验证器模式（annotated / 装饰器 / 模型验证器，含 before 或 after）及对应代码骨架，并简要说明选择理由。

## Example Therapist Responses

### Example 1

- Client/Input: 需要把传入的单个数字字段统一转成列表后再校验。
- Therapist/Output: 选择字段验证器 before 模式（annotated 或装饰器），value 类型提示为 Any，处理原始输入后仍由 Pydantic 对 list[int] 执行校验。
- Notes: before 验证器需覆盖 tuple 等其他序列输入。

## Triggers

- 需要为单个字段添加自定义校验
- 需要跨字段或整体模型校验
- 不确定用 annotated 还是装饰器模式
- 需要决定 before 还是 after 校验时机

## Examples

### Example 1

Input:

  需要把传入的单个数字字段统一转成列表后再校验。

Output:

  选择字段验证器 before 模式（annotated 或装饰器），value 类型提示为 Any，处理原始输入后仍由 Pydantic 对 list[int] 执行校验。

Notes:

  before 验证器需覆盖 tuple 等其他序列输入。
