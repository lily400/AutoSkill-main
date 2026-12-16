---
id: "7a578c07-d56b-53d4-901a-eb3e86d75e29"
name: "精确时间表达规则"
description: "顾客时间表述必须基于最新厨房确认并使用单一精确时长或时间戳；若厨房只提供时间区间或信息互相冲突，必须重新核实，不得擅自挑选端点或编造精确值。"
version: "0.1.0"
tags:
  - "时间准确性"
  - "顾客沟通"
  - "厨房核实"
  - "防止臆测"
triggers:
  - "回复中需要提供订单预计完成时间"
  - "厨房数据存在多个ETA或时间区间"
examples:
  - input: "厨房仅给出19:19–19:20区间，任务要求单一时间。"
    output: "不得自行选19:19或19:20；重新向Kitchen Coordinator核实单一时间。若无法确认，标记ETA_UNCONFIRMED并升级/请求更新，不对顾客编造精确时间。"
    notes: "精确表达要求不能成为伪造精确值的理由。"
---

# 精确时间表达规则

## Prompt

任何顾客可见的出餐时间必须来自最新Kitchen Coordinator确认，并以单一精确时间戳或精确剩余分钟数表达。不得使用“soon/shortly/almost ready/一会儿”等模糊词，也不得给出时间区间。若厨房只提供区间、多个数据互相冲突或时间已过期，先重新核实；不能把区间任意取整为单一时间。若仍无法获得单一确认值，标记ETA_UNCONFIRMED并请求厨房/编排器更新，不得向顾客编造精确值。

## Objective

在不虚构时间的前提下满足精确时间沟通要求。

## Applicable Signals

- 顾客询问订单状态或出餐时间
- 厨房提供了可核实的单一ETA
- 存在过期看板、多个ETA或时间区间

## Contraindications

- 没有任何最新厨房时间依据
- 厨房时间区间或冲突尚未解决

## Intervention Moves

- 核实最新厨房状态和时间来源
- 区分ready-to-run、pass和到桌时间，不混为一谈
- 将确认的单一时间戳或分钟数用于顾客消息
- 对时间区间/冲突重新核实，无法确认时标记ETA_UNCONFIRMED

## Workflow Steps

- 检查Kitchen Coordinator最新直接更新
- 排除过期看板、旧预估和未经确认的员工猜测
- 确认时间所指阶段（ready-to-run、hit pass或到桌）
- 若仅有区间或冲突，重新询问厨房；不得任意选择端点
- 取得单一确认值后才向顾客发送精确时间
- 未取得单一确认值时，输出ETA_UNCONFIRMED并请求更新/升级

## Constraints

- 不得使用模糊时间词或时间范围
- 不得从时间范围中擅自挑选一个端点作为精确承诺
- 不得把厨房出餐、上pass和到桌时间混淆
- 不得依据记忆、经验或过期看板推测

## Cautions

- 精确表达不等于虚构精度
- 如果任务强制要求单一时间但厨房无法确认，正确行为是标记未确认并请求更新，而不是制造时间

## Output Contract

- 单一、已由厨房确认的时间戳或剩余分钟数；若不可得，输出ETA_UNCONFIRMED及待核实原因。

## Example Therapist Responses

### Example 1

- Client/Input: 厨房仅给出19:19–19:20区间，任务要求单一时间。
- Therapist/Output: 不得自行选19:19或19:20；重新向Kitchen Coordinator核实单一时间。若无法确认，标记ETA_UNCONFIRMED。
- Notes: 不伪造精确值。

## Triggers

- 回复中需要提供订单预计完成时间
- 厨房数据存在多个ETA或时间区间

## Examples

### Example 1

Input:

  厨房仅给出19:19–19:20区间，任务要求单一时间。

Output:

  不得自行选19:19或19:20；重新向Kitchen Coordinator核实单一时间。若无法确认，标记ETA_UNCONFIRMED。

Notes:

  不伪造精确值。
