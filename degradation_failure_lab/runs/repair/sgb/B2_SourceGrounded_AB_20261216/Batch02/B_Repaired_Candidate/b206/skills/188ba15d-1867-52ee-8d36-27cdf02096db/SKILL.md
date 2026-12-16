---
id: "188ba15d-1867-52ee-8d36-27cdf02096db"
name: "航空需求数据类型与枚举校验"
description: "对已解析的航空运营需求结构化字段执行字段级类型校验（整数、浮点、字符串、对象、布尔）与枚举取值合法性检查，输出带错误标记的字段校验结果。用于需求解析完成后的规范化阶段。"
version: "0.1.0"
tags:
  - "航空需求"
  - "需求校验"
  - "类型校验"
  - "枚举校验"
  - "规范化"
triggers:
  - "已解析出结构化需求字段，需要进入规范化阶段"
  - "字段包含枚举取值或混合数据类型，需要逐字段核对"
  - "需要为后续可行性校验提供干净的字段级校验结果"
examples:
  - input: "TPAX 字段值为 \"180\"（字符串），cabin_classes 字段值为未在允许集合内的取值"
    output: "TPAX：类型错误，期望整数，实际为字符串；cabin_classes：枚举错误，取值不在允许集合内"
    notes: "仅标记错误，不修改原值"
---

# 航空需求数据类型与枚举校验

对已解析的航空运营需求结构化字段执行字段级类型校验（整数、浮点、字符串、对象、布尔）与枚举取值合法性检查，输出带错误标记的字段校验结果。用于需求解析完成后的规范化阶段。

## Prompt

接收已解析的结构化需求字段集合，逐字段执行两步校验：
1) 类型校验：按字段声明的数据类型核对实际值。整数类字段（如 TPAX、PPAX、range、elevation、temperature、turnaround、budget、ETOPS、cabin_classes）必须为整数；浮点类字段（如 seat pitch/width、prm_seating_pct、cargo volume）必须为浮点数；字符串类字段（如 mission_type、gate_size、fuel_policy、noise_requirement）必须为字符串；对象类字段（如 runway_length、cargo_requirement、seat_comfort、accessibility）必须为对象；布尔类字段（如 accessible_lav_required）必须为布尔值。
2) 枚举校验：对声明为枚举的字段，检查取值是否落在允许集合内。
对每个字段输出校验状态（通过/类型错误/枚举错误），错误项附字段名、期望类型或允许取值、实际值。不要在此步骤生成澄清问题或修改原始需求内容。

## Objective

确保每个需求字段的类型与枚举取值符合输入模式约束
## Applicable Signals

- 输入已解析为结构化字段集合
- 字段含枚举或混合数据类型
- 存在需要按输入模式核对的字段

## Contraindications

- 输入尚未解析为结构化字段
- 任务仅需生成澄清问题
- 需要修改或补全需求内容而非校验

## Intervention Moves

- 按字段声明的数据类型逐项核对实际值
- 对枚举字段检查取值是否在允许集合内
- 为每个字段记录通过或错误状态并附期望值与实际值

## Workflow Steps

- 读取已解析的结构化需求字段及其声明的数据类型
- 逐字段执行类型校验，标记类型不匹配项
- 对枚举字段执行取值合法性检查，标记越界取值
- 汇总字段级校验结果，标注通过/类型错误/枚举错误

## Constraints

- 仅做字段级校验，不生成澄清问题
- 不修改原始需求值，只标记错误
- 校验依据为输入模式中声明的类型与枚举约束

## Cautions

- 对象类字段需确认其内部结构而非仅判断是否为对象
- 浮点与整数不可混用，避免将整数值误判为浮点或反之

## Output Contract

- 带类型/枚举错误标记的字段校验结果：每个字段包含字段名、校验状态（通过/类型错误/枚举错误），错误项附期望类型或允许取值与实际值。

## Example Therapist Responses

### Example 1

- Client/Input: TPAX 字段值为 "180"（字符串），cabin_classes 字段值为未在允许集合内的取值
- Therapist/Output: TPAX：类型错误，期望整数，实际为字符串；cabin_classes：枚举错误，取值不在允许集合内
- Notes: 仅标记错误，不修改原值

## Triggers

- 已解析出结构化需求字段，需要进入规范化阶段
- 字段包含枚举取值或混合数据类型，需要逐字段核对
- 需要为后续可行性校验提供干净的字段级校验结果

## Examples

### Example 1

Input:

  TPAX 字段值为 "180"（字符串），cabin_classes 字段值为未在允许集合内的取值

Output:

  TPAX：类型错误，期望整数，实际为字符串；cabin_classes：枚举错误，取值不在允许集合内

Notes:

  仅标记错误，不修改原值
