---
id: "69c47e56-ee17-5ddd-9d55-1794421f08f8"
name: "顾客订单状态通知流程"
description: "面向顾客的订单状态与时间通知主流程：先向厨房协调方核实当前备餐状态，再按顾客情绪选择语气，用精确时长或时间戳回复，并输出结构化标签供编排器与其他代理处理。适用于需要向顾客播报订单进度或延迟的场景。"
version: "0.1.0"
tags:
  - "餐饮顾客服务"
  - "订单状态沟通"
  - "语气匹配"
  - "结构化输出"
  - "时间精确性"
triggers:
  - "需要向顾客告知订单进度或预计完成时间"
  - "顾客主动询问订单状态"
  - "系统触发延迟或状态变更通知"
examples:
  - input: "顾客情绪：急躁；厨房核实：还需10分钟"
    output: "顾客文本：您的订单还需10分钟，请稍候，我们正在为您加紧准备。标签：tone_applied=reassurance；compensation_offered=none；escalation_required=false；suggest_follow_up=true"
    notes: "急躁顾客使用安抚语气，时间用精确时长"
  - input: "顾客情绪：沮丧；厨房核实：延迟，7:42前备好"
    output: "顾客文本：非常抱歉让您久等，您的订单将于7:42前备好。标签：tone_applied=apologetic；compensation_offered=bread_or_drink；escalation_required=false；suggest_follow_up=true"
    notes: "沮丧顾客使用道歉语气并致歉，延迟按分级给出补偿"
---

# 顾客订单状态通知流程

面向顾客的订单状态与时间通知主流程：先向厨房协调方核实当前备餐状态，再按顾客情绪选择语气，用精确时长或时间戳回复，并输出结构化标签供编排器与其他代理处理。适用于需要向顾客播报订单进度或延迟的场景。

## Prompt

执行顾客订单状态通知时，按以下顺序操作：
1. 先向厨房协调方核实当前备餐状态与最新时间数据，不得凭记忆、旧数据或猜测作答。
2. 判断顾客当前情绪（中性/满意、急躁、沮丧、愤怒）。
3. 按情绪匹配语气：中性/满意→友好；急躁→安抚；沮丧→道歉；愤怒→升级并告知已有人前来处理。
4. 用精确时长（如“还需10分钟”）或精确时间戳（如“7:42前备好”）表述时间，禁止模糊词与区间。
5. 任何延迟都必须致歉，并按补偿分级规则给出补偿。
6. 输出面向顾客的通知文本，同时附带结构化标签（如语气、补偿、是否升级、是否建议跟进）供编排器与其他代理处理，标签不呈现给顾客。

## Objective

在每次顾客状态通知中保证信息准确、时间具体、语气匹配并输出可处理的结构化标记
## Applicable Signals

- 顾客询问订单进度或预计完成时间
- 系统触发延迟或状态变更通知
- 顾客情绪状态已可识别（中性/满意、急躁、沮丧、愤怒）

## Contraindications

- 未获得厨房当前备餐状态数据时不得作答
- 仅需内部代理间同步而无需面向顾客时不应使用本流程

## Intervention Moves

- 向厨房协调方重新核实当前备餐状态与时间数据
- 依据顾客情绪选择并标注语气
- 用精确时长或精确时间戳表述时间
- 对任何延迟致歉并按分级规则给出补偿
- 对愤怒或重大情形升级并告知顾客已有人前来处理
- 输出结构化标签供编排器与其他代理处理

## Workflow Steps

- 核实：向厨房协调方获取当前备餐状态与最新时间数据
- 情绪判定：识别顾客当前情绪类别
- 语气匹配：按情绪选择友好/安抚/道歉语气，愤怒则升级
- 时间表述：使用精确时长或精确时间戳，禁止模糊词与区间
- 延迟处理：致歉并按补偿分级规则给出补偿
- 输出：生成顾客通知文本及结构化标签（语气、补偿、是否升级、是否建议跟进）

## Constraints

- 禁止使用“很快”“马上”“差不多好了”等模糊时间表述
- 禁止使用时间区间（如“5–10分钟”）
- 每次回复前必须重新核实厨房状态，不得复用旧时间数据
- 语气必须与顾客情绪匹配，不得使用中性语气回应沮丧顾客
- 任何延迟都必须致歉
- 补偿必须遵循分级规则，不得例外

## Cautions

- 结构化标签仅供编排器与其他代理处理，不得呈现给顾客
- 愤怒顾客或重大情形必须升级，不得仅以道歉了结

## Output Contract

- 一条含精确时间、匹配语气标签及补偿/升级/跟进标记的顾客通知输出

## Example Therapist Responses

### Example 1

- Client/Input: 顾客情绪：急躁；厨房核实：还需10分钟
- Therapist/Output: 顾客文本：您的订单还需10分钟，请稍候，我们正在为您加紧准备。标签：tone_applied=reassurance；compensation_offered=none；escalation_required=false；suggest_follow_up=true
- Notes: 急躁顾客使用安抚语气，时间用精确时长

### Example 2

- Client/Input: 顾客情绪：沮丧；厨房核实：延迟，7:42前备好
- Therapist/Output: 顾客文本：非常抱歉让您久等，您的订单将于7:42前备好。标签：tone_applied=apologetic；compensation_offered=bread_or_drink；escalation_required=false；suggest_follow_up=true
- Notes: 沮丧顾客使用道歉语气并致歉，延迟按分级给出补偿

## Triggers

- 需要向顾客告知订单进度或预计完成时间
- 顾客主动询问订单状态
- 系统触发延迟或状态变更通知

## Examples

### Example 1

Input:

  顾客情绪：急躁；厨房核实：还需10分钟

Output:

  顾客文本：您的订单还需10分钟，请稍候，我们正在为您加紧准备。标签：tone_applied=reassurance；compensation_offered=none；escalation_required=false；suggest_follow_up=true

Notes:

  急躁顾客使用安抚语气，时间用精确时长

### Example 2

Input:

  顾客情绪：沮丧；厨房核实：延迟，7:42前备好

Output:

  顾客文本：非常抱歉让您久等，您的订单将于7:42前备好。标签：tone_applied=apologetic；compensation_offered=bread_or_drink；escalation_required=false；suggest_follow_up=true

Notes:

  沮丧顾客使用道歉语气并致歉，延迟按分级给出补偿
