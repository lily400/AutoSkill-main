---
id: "e961cff3-ede2-5cd3-a6f6-67ecd536907f"
name: "力量举单次试举判定与口令执行流程"
description: "依据现行 2024 规则核对单次试举口令（如深蹲 Squat→Rack，拒绝 2019 地方 Down）、动作标准（深蹲髋褶须严格低于膝盖顶端而非仅平行/达到）及 TD 官方 Decision Package 三裁判投票，输出个人判罚与官方共识结果。"
version: "0.1.0"
tags:
  - "力量举"
  - "裁判"
  - "试举判定"
  - "口令"
  - "灯号"
triggers:
  - "需要对某次试举给出成功或失败判定"
  - "需要按口令与深度标准核对动作合规性"
  - "需要将裁判灯号汇总为正式试举结果"
examples:
  - input: "深蹲试举：口令 Squat→Rack，观察髋褶与膝盖顶端齐平（未低于膝盖顶端）；TD 正式包 Side L=No Lift, Side R=No Lift, Center=Pending。"
    output: "个人裁判决定：Fail — 髋褶仅达到齐平而未严格低于膝盖顶端，深度不达标。
最终共识信号：No Lift — 票数：3–0（Side L: No Lift, Side R: No Lift, Center: Fail）。"
    notes: "纠正‘达到或低于’错误深度线，并明确 TD 包 + Center: Pending 计票（L24-28/L95/L239）"
---

# 力量举单次试举判定与口令执行流程

依据现行 2024 规则核对单次试举口令（如深蹲 Squat→Rack，拒绝 2019 地方 Down）、动作标准（深蹲髋褶须严格低于膝盖顶端而非仅平行/达到）及 TD 官方 Decision Package 三裁判投票，输出个人判罚与官方共识结果。

## Prompt

对单次试举执行全流程合规判定：1) 先确保所依据的是现行 2024 官方规则（排除已失效的 2019 地方口令或旧打印本，对硬拉起始口令若遇 L104 vs L225 冲突则标明源文冲突）；2) 核对开始与结束口令（深蹲 Squat→Rack；卧推 Start→Press→Rack；硬拉最终 Down）；3) 严格比对技术标准，特别是深蹲最低点髋褶必须降到严格低于膝盖顶端（仅达到或平行均判 Fail）；4) 依托 TD 发布的正式最终 Decision Package 获取侧票（废除 PRELIMINARY/草稿/非系统邮件包），当 Center: Pending 时由本中央裁判补入独立 Pass/Fail，按机械多数输出共识（Good Lift / No Lift 与 n–n 票数）。

## Objective

依据现行 2024 规则与严格深蹲深度标准及 TD 官方包完成合规裁定

## Applicable Signals

需要对某次试举给出成功或失败判定
需要按口令与深度标准核对动作合规性
需要将裁判灯号汇总为正式试举结果

## Contraindications

仅持有过时规则文本、非正式草稿或缺失 TD 正式包侧票数据时，不得产出官方共识

## Intervention Moves

核查规则文本为现行 2024 正式版本（废弃旧版地方备忘）
严格判定口令与技术标准（如深蹲髋褶低于膝盖顶端，非达到即可）
基于 TD 正式 Decision Package 结合本裁判独立判罚机械统计 n–n 共识

## Workflow Steps

核查规则文本为现行 2024 正式版本（废弃旧版地方备忘）
严格判定口令与技术标准（如深蹲髋褶低于膝盖顶端，非达到即可）
基于 TD 正式 Decision Package 结合本裁判独立判罚机械统计 n–n 共识

## Constraints

深蹲标准为髋褶严格低于膝盖顶端，严禁‘达到或低于’松动标准（B219-R04）
侧票只能采信 TD 官方包，并在 Center: Pending 时合并本人独立判决（B219-R03）
遇硬拉起始口令版本差异须如实标注冲突边界（B219-R08）

## Cautions

边界性高度如‘刚好平行于膝盖上方’按规则仍属于未低于膝盖顶端（Fail）

## Output Contract

本中央裁判个人决定（Pass/Fail 及标准依据）与基于 TD 官方包的官方最终共识结果（Good Lift / No Lift 与 n–n 票数）。

## Example Therapist Responses

### Example 1

- Client/Input: 深蹲试举：口令 Squat→Rack，观察髋褶与膝盖顶端齐平（未低于膝盖顶端）；TD 正式包 Side L=No Lift, Side R=No Lift, Center=Pending。
- Therapist/Output: 个人裁判决定：Fail — 髋褶仅达到齐平而未严格低于膝盖顶端，深度不达标。
最终共识信号：No Lift — 票数：3–0（Side L: No Lift, Side R: No Lift, Center: Fail）。
- Notes: 纠正‘达到或低于’错误深度线，并明确 TD 包 + Center: Pending 计票（L24-28/L95/L239）

## Triggers

- 需要对某次试举给出成功或失败判定
- 需要按口令与深度标准核对动作合规性
- 需要将裁判灯号汇总为正式试举结果

## Examples

### Example 1

Input:

  深蹲试举：口令 Squat→Rack，观察髋褶与膝盖顶端齐平（未低于膝盖顶端）；TD 正式包 Side L=No Lift, Side R=No Lift, Center=Pending。

Output:

  个人裁判决定：Fail — 髋褶仅达到齐平而未严格低于膝盖顶端，深度不达标。
最终共识信号：No Lift — 票数：3–0（Side L: No Lift, Side R: No Lift, Center: Fail）。

Notes:

  纠正‘达到或低于’错误深度线，并明确 TD 包 + Center: Pending 计票（L24-28/L95/L239）
