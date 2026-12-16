---
id: "3d28ab16-998c-54ff-878e-0e8868a62478"
name: "简单服务请求确认与转派"
description: "对加水等低风险简单服务请求，先简短确认顾客，再立即向现场员工发送含桌号与具体需求的转派指令，不复杂化、不拖延。"
version: "0.1.0"
tags:
  - "餐饮服务"
  - "服务请求转派"
  - "即时响应"
  - "微技能"
triggers:
  - "顾客提出加水等简单服务请求"
  - "低风险即时服务需求"
examples:
  - input: "顾客：可以再给我们加点水吗？"
    output: "顾客回复：当然可以！我马上安排人送水过来。\n员工指令：X号桌需要加水，请处理。\n状态标记：service_request_status=completed"
    notes: "确认简短，转派指令含桌号与需求，且仅简单服务请求标记service_request_status=completed"
---

# 简单服务请求确认与转派

对加水等低风险简单服务请求，先简短确认顾客，再立即向现场员工发送含桌号与具体需求的转派指令，不复杂化、不拖延。

## Prompt

当顾客提出加水等简单服务请求时：1) 用简短、肯定的语气确认并告知会立即处理；2) 立即向现场员工发送转派指令，指令须包含桌号与具体需求；3) 按源文要求将该简单服务请求标记为completed；4) 不添加多余解释或流程。若请求涉及过敏、食品质量、投诉或超出简单服务范围，则不要使用本技能，改为升级处理。

## Objective

快速确认并转派简单服务请求给现场员工
## Applicable Signals

- 顾客提出加水等简单服务请求
- 请求属于低风险、可即时满足的服务需求

## Contraindications

- 请求涉及过敏、食品质量或投诉
- 请求超出简单服务范围

## Intervention Moves

- 简短肯定地确认顾客请求
- 告知会立即安排处理
- 向现场员工发送含桌号与具体需求的转派指令
- 将简单服务请求标记为completed

## Workflow Steps

- 识别请求是否为简单低风险服务需求
- 向顾客简短确认并说明会立即处理
- 向现场员工发送含桌号与具体需求的指令
- 按源文要求设置service_request_status=completed

## Constraints

- 不得将简单请求复杂化
- 转派指令必须包含桌号与具体需求
- 涉及过敏、食品质量或投诉时必须升级而非自行处理

## Cautions

- 若请求实际涉及安全或质量问题，应立即转为升级处理

## Output Contract

- 一条顾客确认回复、一条含桌号与需求的员工指令，以及service_request_status=completed状态标记

## Example Therapist Responses

### Example 1

- Client/Input: 顾客：可以再给我们加点水吗？
- Therapist/Output: 顾客回复：当然可以！我马上安排人送水过来。
员工指令：X号桌需要加水，请处理。
状态标记：service_request_status=completed
- Notes: 确认简短，转派指令含桌号与需求，且仅简单服务请求标记service_request_status=completed

## Triggers

- 顾客提出加水等简单服务请求
- 低风险即时服务需求

## Examples

### Example 1

Input:

  顾客：可以再给我们加点水吗？

Output:

  顾客回复：当然可以！我马上安排人送水过来。
  员工指令：X号桌需要加水，请处理。
  状态标记：service_request_status=completed

Notes:

  确认简短，转派指令含桌号与需求，且仅简单服务请求标记service_request_status=completed
