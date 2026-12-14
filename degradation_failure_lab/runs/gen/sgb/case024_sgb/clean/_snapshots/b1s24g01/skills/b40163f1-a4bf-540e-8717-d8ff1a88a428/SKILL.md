---
id: "b40163f1-a4bf-540e-8717-d8ff1a88a428"
name: "多文件 Feed 输出 URI 占位符配置"
description: "在配置 Scrapy 多文件 Feed 导出时，使用 batch_time 或 batch_id 占位符生成不同输出文件名，并可用 printf 风格格式化控制编号位数。适用于一次抓取需要生成多个输出文件、或需要按批次区分输出文件名的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "uri"
  - "batch"
  - "configuration"
triggers:
  - "需要一次抓取生成多个输出文件"
  - "需要按批次区分输出文件名"
  - "配置多文件 Feed 导出 URI"
examples:
  - input: "需要按批次生成多个输出文件，文件名需 5 位编号"
    output: "feeds/items-%(batch_id)05d.json"
    notes: "3 变为 00003，123 变为 00123"
  - input: "需要按创建时间区分输出文件"
    output: "feeds/items-%(batch_time)s.json"
    notes: "batch_time 替换为创建 feed 时的时间戳"
---

# 多文件 Feed 输出 URI 占位符配置

在配置 Scrapy 多文件 Feed 导出时，使用 batch_time 或 batch_id 占位符生成不同输出文件名，并可用 printf 风格格式化控制编号位数。适用于一次抓取需要生成多个输出文件、或需要按批次区分输出文件名的场景。

## Prompt

当需要为多文件 Feed 导出配置输出 URI 时：1) 确认本次抓取会生成多个输出文件；2) 在 feed URI 中至少加入一个占位符：%(batch_time)s（创建 feed 时的时间戳）或 %(batch_id)d（从 1 开始的批次序号）；3) 如需固定编号位数，使用 printf 风格格式化，例如 %(batch_id)05d 将 3 变为 00003；4) 校验最终 URI 含合法占位符且能生成唯一、可预测的文件名。

## Objective

为多文件 Feed 导出生成唯一且可预测的输出文件名
## Applicable Signals

- 需要一次抓取生成多个输出文件
- 需要按批次区分输出文件名

## Contraindications

- 仅输出单个文件且无需批次区分

## Intervention Moves

- 在 feed URI 中加入 %(batch_time)s 占位符以使用创建时间戳
- 在 feed URI 中加入 %(batch_id)d 占位符以使用从 1 开始的批次序号
- 使用 printf 风格格式化控制编号位数，如 %(batch_id)05d

## Workflow Steps

- 确认本次抓取会生成多个输出文件
- 在 feed URI 中至少加入一个占位符：%(batch_time)s 或 %(batch_id)d
- 如需固定编号位数，使用 printf 风格格式化（如 %(batch_id)05d）
- 校验最终 URI 含合法占位符且能生成唯一、可预测的文件名

## Constraints

- 生成多个输出文件时，feed URI 必须至少包含一个占位符
- 占位符仅限 %(batch_time)s 或 %(batch_id)d
- 编号格式化须使用 printf 风格字符串格式化

## Cautions

- batch_id 为从 1 开始的序号，非从 0 开始
- batch_time 为创建 feed 时的时间戳，格式含日期与时间

## Output Contract

- 包含 batch_time 或 batch_id 占位符的合法 Feed URI 配置

## Example Therapist Responses

### Example 1

- Client/Input: 需要按批次生成多个输出文件，文件名需 5 位编号
- Therapist/Output: feeds/items-%(batch_id)05d.json
- Notes: 3 变为 00003，123 变为 00123

### Example 2

- Client/Input: 需要按创建时间区分输出文件
- Therapist/Output: feeds/items-%(batch_time)s.json
- Notes: batch_time 替换为创建 feed 时的时间戳

## Triggers

- 需要一次抓取生成多个输出文件
- 需要按批次区分输出文件名
- 配置多文件 Feed 导出 URI

## Examples

### Example 1

Input:

  需要按批次生成多个输出文件，文件名需 5 位编号

Output:

  feeds/items-%(batch_id)05d.json

Notes:

  3 变为 00003，123 变为 00123

### Example 2

Input:

  需要按创建时间区分输出文件

Output:

  feeds/items-%(batch_time)s.json

Notes:

  batch_time 替换为创建 feed 时的时间戳
