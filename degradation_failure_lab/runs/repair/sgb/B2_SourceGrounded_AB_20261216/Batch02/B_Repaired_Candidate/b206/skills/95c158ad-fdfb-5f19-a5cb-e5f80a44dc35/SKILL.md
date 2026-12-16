---
id: "95c158ad-fdfb-5f19-a5cb-e5f80a44dc35"
name: "需求逻辑一致性校验"
description: "对已解析并完成单位归一化的航空运营需求执行逻辑一致性检查：验证货币换算结果、高温高原标志与海拔/温度条件的一致性，并确认每条硬性违规记录都包含参数、提供值与要求范围。用于生成验证需求包前的质量把关。"
version: "0.1.0"
tags:
  - "航空需求"
  - "需求验证"
  - "逻辑一致性"
  - "数据校验"
  - "质量把关"
triggers:
  - "需求已完成单位归一化并准备生成验证包"
  - "需求数据中存在货币换算结果需要核对"
  - "需求数据中存在高温高原标志字段"
  - "存在硬性违规列表需要核查完整性"
examples:
  - input: "货币换算：原始金额 850 EUR，2024-12-31 汇率 0.85 EUR/USD，换算后金额 1300"
    output: "不一致项：换算后金额字段，期望 1000 USD（850 / 0.85），实际 1300"
    notes: "按 换算后金额 = 原始金额 / 汇率 校验"
  - input: "hot_and_high_flag 为真，海拔 5000，温度 30"
    output: "不一致项：hot_and_high_flag 字段，海拔未 > 6000 且温度未 > 35，标志与条件不符"
    notes: "高温高原标志需满足海拔或温度任一条件"
  - input: "硬性违规记录仅含 parameter 与 provided_value"
    output: "缺失项：硬性违规记录缺少 required_range 字段"
    notes: "每条硬性违规须含参数、提供值与要求范围"
---

# 需求逻辑一致性校验

对已解析并完成单位归一化的航空运营需求执行逻辑一致性检查：验证货币换算结果、高温高原标志与海拔/温度条件的一致性，并确认每条硬性违规记录都包含参数、提供值与要求范围。用于生成验证需求包前的质量把关。

## Prompt

在需求数据已完成解析与单位归一化后执行本校验。逐项检查：1) 若执行过货币换算，验证 换算后金额 = 原始金额 / 汇率；2) 若 hot_and_high_flag 为真，验证 海拔 > 6000 或 温度 > 35；3) 若存在硬性违规列表，逐条确认包含 parameter、provided_value、required_range 三个字段。对每条不一致或缺失记录，标明字段名与问题类型，输出逻辑校验结果清单。仅做数据内部一致性校验，不生成澄清问题，不生成最终需求包。

## Objective

在输出前发现并标记需求数据中的逻辑不一致与不完整违规记录
## Applicable Signals

- 需求字段已解析且单位已归一化
- 存在货币换算或高温高原标志字段
- 存在硬性违规列表需要核查

## Contraindications

- 原始输入尚未解析或字段缺失严重
- 仅需生成澄清问题而不做数据校验
- 需求尚未完成单位归一化

## Intervention Moves

- 核对货币换算：换算后金额 = 原始金额 / 汇率
- 核对高温高原标志：海拔 > 6000 或 温度 > 35
- 逐条核查硬性违规记录是否含 parameter、provided_value、required_range
- 记录每条不一致项的字段名与问题类型

## Workflow Steps

- 确认输入需求已完成解析与单位归一化
- 若执行过货币换算，验证 换算后金额 = 原始金额 / 汇率
- 若 hot_and_high_flag 为真，验证 海拔 > 6000 或 温度 > 35
- 若存在硬性违规列表，逐条确认包含 parameter、provided_value、required_range
- 汇总所有不一致与缺失项，标明对应字段与问题类型
- 输出逻辑校验结果清单

## Constraints

- 仅在需求已完成单位归一化后执行
- 校验规则须严格按给定公式与阈值判断，不得自行放宽
- 硬性违规记录必须同时具备参数、提供值与要求范围三项
- 本技能不生成澄清问题，也不生成最终验证需求包

## Cautions

- 字段缺失严重时不应强行校验，应先回到解析环节
- 高温高原标志为假时无需触发海拔/温度条件校验
- 未执行货币换算时跳过换算校验，避免误报

## Output Contract

- 逻辑校验结果清单，逐条标明不一致或缺失项及其对应字段与问题类型；无问题时明确说明校验通过。

## Example Therapist Responses

### Example 1

- Client/Input: 货币换算：原始金额 850 EUR，2024-12-31 汇率 0.85 EUR/USD，换算后金额 1300
- Therapist/Output: 不一致项：换算后金额字段，期望 1000 USD（850 / 0.85），实际 1300
- Notes: 按 换算后金额 = 原始金额 / 汇率 校验

### Example 2

- Client/Input: hot_and_high_flag 为真，海拔 5000，温度 30
- Therapist/Output: 不一致项：hot_and_high_flag 字段，海拔未 > 6000 且温度未 > 35，标志与条件不符
- Notes: 高温高原标志需满足海拔或温度任一条件

### Example 3

- Client/Input: 硬性违规记录仅含 parameter 与 provided_value
- Therapist/Output: 缺失项：硬性违规记录缺少 required_range 字段
- Notes: 每条硬性违规须含参数、提供值与要求范围

## Triggers

- 需求已完成单位归一化并准备生成验证包
- 需求数据中存在货币换算结果需要核对
- 需求数据中存在高温高原标志字段
- 存在硬性违规列表需要核查完整性

## Examples

### Example 1

Input:

  货币换算：原始金额 850 EUR，2024-12-31 汇率 0.85 EUR/USD，换算后金额 1300

Output:

  不一致项：换算后金额字段，期望 1000 USD（850 / 0.85），实际 1300

Notes:

  按 换算后金额 = 原始金额 / 汇率 校验

### Example 2

Input:

  hot_and_high_flag 为真，海拔 5000，温度 30

Output:

  不一致项：hot_and_high_flag 字段，海拔未 > 6000 且温度未 > 35，标志与条件不符

Notes:

  高温高原标志需满足海拔或温度任一条件

### Example 3

Input:

  硬性违规记录仅含 parameter 与 provided_value

Output:

  缺失项：硬性违规记录缺少 required_range 字段

Notes:

  每条硬性违规须含参数、提供值与要求范围
