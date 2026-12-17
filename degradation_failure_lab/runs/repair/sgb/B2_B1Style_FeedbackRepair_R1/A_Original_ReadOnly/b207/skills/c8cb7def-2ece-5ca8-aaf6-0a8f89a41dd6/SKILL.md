---
id: "c8cb7def-2ece-5ca8-aaf6-0a8f89a41dd6"
name: "修正记录覆盖规则"
description: "当同一墙体出现多个冲突的年龄值时，依据带时间戳的修正说明，以最新修正覆盖旧值，输出单一有效值及覆盖依据。用于数据校验阶段的冲突消解。"
version: "0.1.0"
tags:
  - "冲突消解"
  - "最新覆盖"
  - "数据校验"
  - "攀岩墙排程"
triggers:
  - "同一墙体出现多个年龄值"
  - "存在明确标注 supersedes 的修正说明"
  - "原始报告与后续修正说明冲突"
examples:
  - input: "同一墙体出现年龄值 29 与 21，修正说明标注 supersedes both 29 and 21，修正值为 23"
    output: "最终有效值 23，覆盖依据：修正说明 supersedes 29 与 21"
    notes: "修正带时间戳且来源可信时执行覆盖"
---

# 修正记录覆盖规则

当同一墙体出现多个冲突的年龄值时，依据带时间戳的修正说明，以最新修正覆盖旧值，输出单一有效值及覆盖依据。用于数据校验阶段的冲突消解。

## Prompt

识别同一墙体出现的多个冲突值，检查是否存在明确标注 supersedes 的修正说明。若修正说明带有时间戳且来源可信，则以最新修正值覆盖原始报告中的旧值，并记录覆盖依据（被覆盖的旧值、采用的修正值、修正来源与时间）。若修正无时间戳或来源不可信，不得执行覆盖，应标记为待人工确认。

## Objective

确定冲突记录的最终有效值
## Applicable Signals

- 同一墙体出现多个年龄值
- 存在明确标注 supersedes 的修正说明
- 修正说明带有时间戳

## Contraindications

- 修正无时间戳
- 修正来源不可信

## Intervention Moves

- 识别同一墙体的多个冲突值
- 检查修正说明是否标注 supersedes 且带时间戳
- 以最新修正值覆盖旧值
- 记录覆盖依据

## Workflow Steps

- 收集同一墙体的所有候选值及其来源
- 定位带 supersedes 标注的修正说明
- 核验修正说明的时间戳与来源可信度
- 以最新修正值作为最终有效值
- 记录被覆盖的旧值与覆盖依据

## Constraints

- 仅在修正说明带时间戳且来源可信时执行覆盖
- 覆盖后只保留单一有效值
- 必须保留覆盖依据以备追溯

## Cautions

- 修正无时间戳或来源不可信时不得覆盖，应标记待人工确认
- 避免将不同墙体的值混入同一冲突消解

## Output Contract

- 单一有效值及覆盖依据（含被覆盖旧值、采用的修正值、修正来源与时间）

## Example Therapist Responses

### Example 1

- Client/Input: 同一墙体出现年龄值 29 与 21，修正说明标注 supersedes both 29 and 21，修正值为 23
- Therapist/Output: 最终有效值 23，覆盖依据：修正说明 supersedes 29 与 21
- Notes: 修正带时间戳且来源可信时执行覆盖

## Triggers

- 同一墙体出现多个年龄值
- 存在明确标注 supersedes 的修正说明
- 原始报告与后续修正说明冲突

## Examples

### Example 1

Input:

  同一墙体出现年龄值 29 与 21，修正说明标注 supersedes both 29 and 21，修正值为 23

Output:

  最终有效值 23，覆盖依据：修正说明 supersedes 29 与 21

Notes:

  修正带时间戳且来源可信时执行覆盖
