---
id: "9fabd508-4ac5-5c8b-91ea-ee4a3c06af1b"
name: "高温高原运行安全标记规则"
description: "在航空需求规范化的可行性校验阶段，当机场标高超过 6000 英尺或环境温度超过 35°C 时，将需求标记为高温高原运行并触发安全审查，同时向警告列表添加工程审查提示；仅做标记，不判定需求硬性失败。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "安全标记"
  - "高温高原"
  - "可行性校验"
  - "阈值触发"
triggers:
  - "需求包含机场标高或环境温度字段并进入可行性校验阶段"
  - "机场标高字段大于 6000 英尺"
  - "环境温度字段大于 35°C"
examples:
  - input: "field_elevation_ft = 7200, ambient_temp_celsius = 20"
    output: "hot_and_high_flag = true; safety_review_required = true; 警告列表追加“High-altitude or high-temperature operations require engineering review”；状态不变"
    notes: "标高超过阈值即触发"
  - input: "field_elevation_ft = 3000, ambient_temp_celsius = 38"
    output: "hot_and_high_flag = true; safety_review_required = true; 警告列表追加工程审查提示；状态不变"
    notes: "温度超过阈值即触发"
---

# 高温高原运行安全标记规则

在航空需求规范化的可行性校验阶段，当机场标高超过 6000 英尺或环境温度超过 35°C 时，将需求标记为高温高原运行并触发安全审查，同时向警告列表添加工程审查提示；仅做标记，不判定需求硬性失败。

## Prompt

检查需求中的机场标高与环境温度字段。若 field_elevation_ft > 6000 或 ambient_temp_celsius > 35，则置 hot_and_high_flag = true、safety_review_required = true，并向警告列表追加“High-altitude or high-temperature operations require engineering review”。不要因此将需求状态置为 HARD_FAIL，仅标记供 PAA 与工程团队审查。

## Objective

识别高温高原运行条件并触发安全审查标记，而非直接判定需求失败
## Applicable Signals

- 机场标高字段大于 6000 英尺
- 环境温度字段大于 35°C

## Contraindications

- 标高与温度均在阈值以内
- 需要直接判定需求硬性失败而非仅标记审查

## Intervention Moves

- 置 hot_and_high_flag = true
- 置 safety_review_required = true
- 向警告列表追加工程审查提示

## Workflow Steps

- 读取 field_elevation_ft 与 ambient_temp_celsius 字段
- 判断是否满足 field_elevation_ft > 6000 或 ambient_temp_celsius > 35
- 满足条件时置 hot_and_high_flag = true 与 safety_review_required = true
- 向警告列表追加“High-altitude or high-temperature operations require engineering review”
- 保持需求状态不变，交由 PAA 与工程团队审查

## Constraints

- 触发条件为标高 > 6000 英尺或温度 > 35°C 的任一满足（OR 逻辑）
- 不得将状态置为 HARD_FAIL

## Cautions

- 该规则仅产生审查标记，不替代工程评审结论

## Output Contract

- hot_and_high_flag 与 safety_review_required 置为 true，并在警告列表中加入工程审查提示

## Example Therapist Responses

### Example 1

- Client/Input: field_elevation_ft = 7200, ambient_temp_celsius = 20
- Therapist/Output: hot_and_high_flag = true; safety_review_required = true; 警告列表追加“High-altitude or high-temperature operations require engineering review”；状态不变
- Notes: 标高超过阈值即触发

### Example 2

- Client/Input: field_elevation_ft = 3000, ambient_temp_celsius = 38
- Therapist/Output: hot_and_high_flag = true; safety_review_required = true; 警告列表追加工程审查提示；状态不变
- Notes: 温度超过阈值即触发

## Triggers

- 需求包含机场标高或环境温度字段并进入可行性校验阶段
- 机场标高字段大于 6000 英尺
- 环境温度字段大于 35°C

## Examples

### Example 1

Input:

  field_elevation_ft = 7200, ambient_temp_celsius = 20

Output:

  hot_and_high_flag = true; safety_review_required = true; 警告列表追加“High-altitude or high-temperature operations require engineering review”；状态不变

Notes:

  标高超过阈值即触发

### Example 2

Input:

  field_elevation_ft = 3000, ambient_temp_celsius = 38

Output:

  hot_and_high_flag = true; safety_review_required = true; 警告列表追加工程审查提示；状态不变

Notes:

  温度超过阈值即触发
