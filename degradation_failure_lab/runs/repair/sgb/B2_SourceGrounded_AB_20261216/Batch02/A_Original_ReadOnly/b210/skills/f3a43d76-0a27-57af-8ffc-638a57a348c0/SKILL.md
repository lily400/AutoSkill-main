---
id: "f3a43d76-0a27-57af-8ffc-638a57a348c0"
name: "参数敏感性排序与不稳定参数识别"
description: "基于已有的参数级敏感性系数，对模型参数按敏感性排序，标记在特定条件下（如对流暴雨）出现不稳定的参数，并给出监测含义。适用于需要确定关键驱动参数与监测重点的结果审查场景。"
version: "0.1.0"
tags:
  - "敏感性分析"
  - "参数排序"
  - "不稳定识别"
  - "监测含义"
  - "结果审查"
triggers:
  - "已有各参数敏感性系数"
  - "需要确定监测重点或关键驱动因子"
  - "需要识别在特定条件下不稳定的参数"
examples:
  - input: "参数敏感性系数：rainfall_intensity 0.61；soil_saturation 0.49；upstream_release_schedule 0.27；channel_capacity_factor 0.18；不稳定检测：rainfall 参数在对流暴雨期间不稳定"
    output: "排序：1) rainfall_intensity 0.61；2) soil_saturation 0.49；3) upstream_release_schedule 0.27；4) channel_capacity_factor 0.18。不稳定参数：rainfall_intensity（对流暴雨期间）。监测含义：降雨小幅变化（±5%）可使概率摆动约±0.09，应优先监测降雨强度。"
    notes: "示例数值仅示意格式"
---

# 参数敏感性排序与不稳定参数识别

基于已有的参数级敏感性系数，对模型参数按敏感性排序，标记在特定条件下（如对流暴雨）出现不稳定的参数，并给出监测含义。适用于需要确定关键驱动参数与监测重点的结果审查场景。

## Prompt

输入参数级敏感性系数（含排序或可排序的数值）及不稳定检测信息。按敏感性系数从高到低排序参数，标注每个参数的敏感性数值；识别并标记在特定条件下出现不稳定的参数；结合敏感性幅度给出监测含义（例如小幅参数变化对概率的影响量级）。输出排序参数列表、不稳定参数标记及监测含义说明。若缺少参数级敏感性数据，应说明无法执行并退回。

## Objective

输出参数敏感性排序及不稳定参数与监测含义
## Applicable Signals

- 提供了参数级敏感性系数列表
- 存在不稳定检测结果或条件性不稳定提示
- 需要据此确定监测重点

## Contraindications

- 无参数级敏感性数据
- 仅需总体不确定性区间

## Intervention Moves

- 按敏感性系数降序排列参数
- 标注每个参数的敏感性数值
- 标记在特定条件下出现不稳定的参数
- 将敏感性幅度转化为监测含义说明

## Workflow Steps

- 确认输入包含参数级敏感性系数
- 按敏感性系数从高到低排序参数并保留数值
- 识别并标记在特定条件下不稳定的参数
- 依据敏感性幅度撰写监测含义说明
- 输出排序参数列表、不稳定参数标记及监测含义

## Constraints

- 仅基于已有参数级敏感性数据执行，不臆造系数
- 排序须与原始系数数值一致
- 不稳定标记须有来源依据

## Cautions

- 敏感性高不等于因果驱动，需结合其他证据解读
- 不稳定参数可能影响数值稳定性，监测含义应说明其条件性

## Output Contract

- 排序参数列表、不稳定参数标记及监测含义说明

## Example Therapist Responses

### Example 1

- Client/Input: 参数敏感性系数：rainfall_intensity 0.61；soil_saturation 0.49；upstream_release_schedule 0.27；channel_capacity_factor 0.18；不稳定检测：rainfall 参数在对流暴雨期间不稳定
- Therapist/Output: 排序：1) rainfall_intensity 0.61；2) soil_saturation 0.49；3) upstream_release_schedule 0.27；4) channel_capacity_factor 0.18。不稳定参数：rainfall_intensity（对流暴雨期间）。监测含义：降雨小幅变化（±5%）可使概率摆动约±0.09，应优先监测降雨强度。
- Notes: 示例数值仅示意格式

## Triggers

- 已有各参数敏感性系数
- 需要确定监测重点或关键驱动因子
- 需要识别在特定条件下不稳定的参数

## Examples

### Example 1

Input:

  参数敏感性系数：rainfall_intensity 0.61；soil_saturation 0.49；upstream_release_schedule 0.27；channel_capacity_factor 0.18；不稳定检测：rainfall 参数在对流暴雨期间不稳定

Output:

  排序：1) rainfall_intensity 0.61；2) soil_saturation 0.49；3) upstream_release_schedule 0.27；4) channel_capacity_factor 0.18。不稳定参数：rainfall_intensity（对流暴雨期间）。监测含义：降雨小幅变化（±5%）可使概率摆动约±0.09，应优先监测降雨强度。

Notes:

  示例数值仅示意格式
