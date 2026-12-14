---
id: "910eee1c-cd6f-5c7e-b68e-dd1623e18fcf"
name: "Spider 级设置覆盖约束"
description: "在允许 Spider 定义自身设置以覆盖项目设置的同时，约束其可覆盖范围：禁止按 Spider 定义 pre-crawler 设置，且多 Spider 同进程运行时 reactor 设置不应按 Spider 差异化。用于为单个 Spider 定义自定义设置或同进程运行多个 Spider 的配置场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "settings"
  - "spider"
  - "guardrail"
  - "reactor"
  - "pre-crawler"
triggers:
  - "为单个 Spider 定义自定义设置"
  - "同一进程运行多个 Spider"
  - "Spider 设置与项目设置冲突需确定覆盖范围"
examples:
  - input: "为单个 Spider 设置 LOG_LEVEL 以覆盖项目设置。"
    output: "LOG_LEVEL 非 pre-crawler 或 reactor 设置，可放入 Spider 级设置覆盖项目设置。"
    notes: "普通日志设置可安全按 Spider 覆盖。"
  - input: "尝试在 Spider 中定义 pre-crawler 设置。"
    output: "不允许，pre-crawler 设置不能按 Spider 定义，应保留在项目级或命令行级。"
    notes: "违反约束需回退到项目级配置。"
---

# Spider 级设置覆盖约束

在允许 Spider 定义自身设置以覆盖项目设置的同时，约束其可覆盖范围：禁止按 Spider 定义 pre-crawler 设置，且多 Spider 同进程运行时 reactor 设置不应按 Spider 差异化。用于为单个 Spider 定义自定义设置或同进程运行多个 Spider 的配置场景。

## Prompt

当需要为单个 Spider 定义自定义设置时，先确认该设置不属于 pre-crawler 设置；若同一进程运行多个 Spider，再确认 reactor 设置在各 Spider 间保持一致。仅将可安全覆盖的设置放入 Spider 级设置，其余保留在项目级或命令行级。

## Objective

约束 Spider 级设置的可覆盖范围，避免破坏预爬取与 reactor 行为
## Applicable Signals

- Spider 需要覆盖项目级设置
- 多个 Spider 在同一进程中运行
- 待设置项可能影响预爬取或 reactor 行为

## Contraindications

- 仅使用项目级或命令行级设置时无需应用本约束

## Intervention Moves

- 识别待覆盖设置是否属于 pre-crawler 设置
- 识别待覆盖设置是否属于 reactor 设置
- 将 pre-crawler 设置保留在项目级或命令行级
- 多 Spider 同进程时统一 reactor 设置取值

## Workflow Steps

- 确认待覆盖设置项及其作用范围。
- 若为 pre-crawler 设置，禁止放入 Spider 级设置，改由项目级或命令行级配置。
- 若为 reactor 设置且同进程运行多个 Spider，确保各 Spider 取值一致。
- 其余设置可放入 Spider 级设置以覆盖项目设置。

## Constraints

- pre-crawler 设置不能按 Spider 定义。
- 多 Spider 同进程运行时 reactor 设置不应按 Spider 差异化。

## Cautions

- Spider 级设置会覆盖项目级设置，覆盖前需确认作用范围。
- 违反本约束可能破坏预爬取或 reactor 行为。

## Output Contract

- 确认 Spider 设置未触碰 pre-crawler 与 reactor 限制，并给出可安全放入 Spider 级设置的项清单。

## Example Therapist Responses

### Example 1

- Client/Input: 为单个 Spider 设置 LOG_LEVEL 以覆盖项目设置。
- Therapist/Output: LOG_LEVEL 非 pre-crawler 或 reactor 设置，可放入 Spider 级设置覆盖项目设置。
- Notes: 普通日志设置可安全按 Spider 覆盖。

### Example 2

- Client/Input: 尝试在 Spider 中定义 pre-crawler 设置。
- Therapist/Output: 不允许，pre-crawler 设置不能按 Spider 定义，应保留在项目级或命令行级。
- Notes: 违反约束需回退到项目级配置。

## Triggers

- 为单个 Spider 定义自定义设置
- 同一进程运行多个 Spider
- Spider 设置与项目设置冲突需确定覆盖范围

## Examples

### Example 1

Input:

  为单个 Spider 设置 LOG_LEVEL 以覆盖项目设置。

Output:

  LOG_LEVEL 非 pre-crawler 或 reactor 设置，可放入 Spider 级设置覆盖项目设置。

Notes:

  普通日志设置可安全按 Spider 覆盖。

### Example 2

Input:

  尝试在 Spider 中定义 pre-crawler 设置。

Output:

  不允许，pre-crawler 设置不能按 Spider 定义，应保留在项目级或命令行级。

Notes:

  违反约束需回退到项目级配置。
