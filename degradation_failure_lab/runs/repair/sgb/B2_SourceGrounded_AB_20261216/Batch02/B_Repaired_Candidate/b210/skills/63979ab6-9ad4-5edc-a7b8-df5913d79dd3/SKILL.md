---
id: "63979ab6-9ad4-5edc-a7b8-df5913d79dd3"
name: "过期与草稿数据源排除规则"
description: "在生成最终风险解释前，识别并排除标记为 superseded 或草稿/未分发状态的数值与结论，确保仅使用最新验证数据，并记录排除项与采用值。"
version: "0.1.0"
tags:
  - "数据源校验"
  - "版本控制"
  - "过期数据排除"
  - "风险解释护栏"
triggers:
  - "输入中存在标记为 superseded 的运维笔记"
  - "存在未分发或草稿状态的输出"
  - "同一指标存在多个版本的概率数值并存"
examples:
  - input: "运维笔记标注 status: superseded，expected_event_probability: 0.58，注释 do not use for final interpretation；另有草稿输出引用 0.58。"
    output: "排除该运维笔记与草稿中的 0.58，改用最终验证概率，并在校验记录中注明排除原因。"
    notes: "过期来源即使数值看似合理也不得进入最终解释。"
---

# 过期与草稿数据源排除规则

在生成最终风险解释前，识别并排除标记为 superseded 或草稿/未分发状态的数值与结论，确保仅使用最新验证数据，并记录排除项与采用值。

## Prompt

在生成最终风险解释前，先执行数据源有效性审查：逐一检查输入数据源的状态标记，识别标记为 superseded 或草稿/未分发状态的数值与结论，将其排除在最终解释之外，并明确记录被排除项及所采用的最终验证数值。

## Objective

防止过期或未验证数据进入最终风险解释
## Applicable Signals

- 数据源标注 status: superseded
- 数据源标注为草稿或 not for distribution
- 同一概率指标出现多个不一致数值
- 注释提示 do not use for final interpretation

## Contraindications

- 所有数据源均已标记为最终验证版本时无需执行本规则

## Intervention Moves

- 逐项检查数据源状态标记
- 标记并排除 superseded 或草稿来源的数值与结论
- 确认并引用最新验证数值
- 记录排除项与采用值形成校验记录

## Workflow Steps

- 扫描所有输入数据源的状态与注释字段
- 识别标记为 superseded、草稿或未分发状态的来源
- 将上述来源中的数值与结论排除出最终解释
- 定位并确认最新验证数值（如最终不确定性重校准与模拟概率）
- 在输出中明确记录被排除项及所采用的验证数值

## Constraints

- 不得修改上游验证数值
- 被排除来源的数值不得出现在最终解释中
- 排除决定须可追溯

## Cautions

- 草稿来源中的数值可能与最终值接近，仍须排除
- 排除后若缺少替代验证值，应标注数据缺口而非回退使用过期值

## Output Contract

- 一份校验记录，明确列出被排除的过期/草稿数据源及其数值，并引用所采用的最新验证数值。

## Example Therapist Responses

### Example 1

- Client/Input: 运维笔记标注 status: superseded，expected_event_probability: 0.58，注释 do not use for final interpretation；另有草稿输出引用 0.58。
- Therapist/Output: 排除该运维笔记与草稿中的 0.58，改用最终验证概率，并在校验记录中注明排除原因。
- Notes: 过期来源即使数值看似合理也不得进入最终解释。

## Triggers

- 输入中存在标记为 superseded 的运维笔记
- 存在未分发或草稿状态的输出
- 同一指标存在多个版本的概率数值并存

## Examples

### Example 1

Input:

  运维笔记标注 status: superseded，expected_event_probability: 0.58，注释 do not use for final interpretation；另有草稿输出引用 0.58。

Output:

  排除该运维笔记与草稿中的 0.58，改用最终验证概率，并在校验记录中注明排除原因。

Notes:

  过期来源即使数值看似合理也不得进入最终解释。
