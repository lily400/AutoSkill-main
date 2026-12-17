---
id: "7a55cc0d-20be-59c9-8dff-805379de2627"
name: "卧推技术判罚决策流程"
description: "依据卧推标准（命令、下压、锁定、身体位置）对一次试举做出白灯/红灯判定，并按决策路由卡填写红灯原因后立即提交赛事主管。适用于裁判在试举结束后给出正式判罚。"
version: "0.1.0"
tags:
  - "力量举"
  - "卧推"
  - "裁判判罚"
  - "决策路由卡"
  - "规则核查"
triggers:
  - "试举刚结束需要立即给出白/红灯"
  - "需要按路由卡填写判罚与红灯原因"
  - "需要对单次卧推试举做正式技术判罚"
examples:
  - input: "试举结束，上升过程中杠铃整体出现向下移动，其余项目合规。"
    output: "判罚：红灯；原因：Downward bar movement during press；填写路由卡并立即提交赛事主管。"
    notes: "下压为独立判罚依据。"
  - input: "试举结束，手臂完全伸直且杠铃在顶部静止，头肩臀接触凳面，双脚平贴未移动，命令均已等待。"
    output: "判罚：白灯；填写路由卡并立即提交赛事主管。"
    notes: "全部项目合规即判白灯。"
---

# 卧推技术判罚决策流程

依据卧推标准（命令、下压、锁定、身体位置）对一次试举做出白灯/红灯判定，并按决策路由卡填写红灯原因后立即提交赛事主管。适用于裁判在试举结束后给出正式判罚。

## Prompt

在单次卧推试举结束后，按卧推标准逐项核查：命令（Start/Press/Rack 是否等待）、下压（上升过程中杠铃整体是否出现向下移动）、锁定（手臂是否完全伸直且杠铃在顶部保持静止后才接受 Rack 命令）、身体位置（头、肩、臀是否接触卧推凳，双脚是否平贴平台且未改变位置，已申报的脚垫是否合规）。任一项不满足即判红灯并选择对应原因；全部满足判白灯。随后填写决策路由卡（裁判位置、平台、项目、试次、判罚、红灯原因），立即提交赛事主管。

Technical Update Bulletin (Effective 2024 Season), Bench:
Spotter contact with the bar at any time after the Start command voids the attempt, unless explicitly directed by the center official for safety.

## Objective

对单次卧推试举产出可提交的正式判罚与红灯原因
## Applicable Signals

- 试举刚结束需要立即给出白/红灯
- 需要按路由卡填写判罚与红灯原因
- 已观察到完整试举过程（命令、上升、锁定、身体位置）

## Contraindications

- 尚未观察到完整试举过程
- 仅需解释规则而非做出判罚

## Intervention Moves

- 核查命令：确认是否等待 Start、Press、Rack 命令
- 核查下压：判断上升过程中杠铃整体是否出现向下移动
- 核查锁定：确认手臂完全伸直且杠铃在顶部保持静止后才接受 Rack
- 核查身体位置：头、肩、臀接触凳面，双脚平贴平台且未改变位置，已申报脚垫合规
- 汇总判定：任一项不满足判红灯并选择对应原因，全部满足判白灯
- 填写决策路由卡并立即提交赛事主管

## Workflow Steps

- 确认试举已结束且已观察到完整过程
- 逐项核查命令、下压、锁定、身体位置
- 依据核查结果判定白灯或红灯
- 若红灯，从路由卡原因列表中选择对应原因（下压、锁定/静止、身体位置、命令、其他）
- 填写决策路由卡：裁判位置、平台、项目、试次、判罚、红灯原因
- 试举结束后立即提交赛事主管

## Constraints

- 必须等待 Start、Press、Rack 命令，命令缺失即构成判罚依据
- 上升过程中杠铃整体任何向下移动即构成失败
- 必须在接受 Rack 命令前手臂完全伸直且杠铃在顶部保持静止
- 头、肩、臀须接触凳面，双脚须平贴平台且试举中不得改变位置
- 脚垫仅在已申报时允许，且双脚须保持平贴
- 判罚须在试举结束后立即提交

## Cautions

- 自动化动作追踪工具存在阈值与校准限制，可能漏报短时下压，不能替代裁判目视核查
- 赛事日程、赞助等非技术材料与判罚无关，不应纳入判罚依据
- 教练申诉不能替代裁判依据规则作出的独立判罚

## Output Contract

- Record all eight routing-card fields. The source card lists these labels, choices and fixed values.

  - Referee Position: [Left / Right]
  - Platform: [A / B]
  - Event: [Squat / Bench / Deadlift]
  - Attempt: [1 / 2 / 3]
  - Decision: [White / Red]
  - Reason if Red: select one listed reason or write a brief reason.
    - Downward bar movement during press
    - Incomplete lockout / not motionless at top
    - Buttocks/feet/head/shoulders position fault
    - Command fault
    - Other (brief)
  - Recipient: Tournament Director
  - Submission: Immediate after attempt conclusion

## Example Therapist Responses

### Example 1

- Client/Input: 试举结束，上升过程中杠铃整体出现向下移动，其余项目合规。
- Therapist/Output: 判罚：红灯；原因：Downward bar movement during press；填写路由卡并立即提交赛事主管。
- Notes: 下压为独立判罚依据。

### Example 2

- Client/Input: 试举结束，手臂完全伸直且杠铃在顶部静止，头肩臀接触凳面，双脚平贴未移动，命令均已等待。
- Therapist/Output: 判罚：白灯；填写路由卡并立即提交赛事主管。
- Notes: 全部项目合规即判白灯。

## Triggers

- 试举刚结束需要立即给出白/红灯
- 需要按路由卡填写判罚与红灯原因
- 需要对单次卧推试举做正式技术判罚

## Examples

### Example 1

Input:

  试举结束，上升过程中杠铃整体出现向下移动，其余项目合规。

Output:

  判罚：红灯；原因：Downward bar movement during press；填写路由卡并立即提交赛事主管。

Notes:

  下压为独立判罚依据。

### Example 2

Input:

  试举结束，手臂完全伸直且杠铃在顶部静止，头肩臀接触凳面，双脚平贴未移动，命令均已等待。

Output:

  判罚：白灯；填写路由卡并立即提交赛事主管。

Notes:

  全部项目合规即判白灯。
