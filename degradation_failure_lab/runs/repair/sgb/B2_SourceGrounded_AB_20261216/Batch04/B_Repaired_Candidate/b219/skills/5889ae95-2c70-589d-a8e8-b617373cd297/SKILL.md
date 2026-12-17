---
id: "5889ae95-2c70-589d-a8e8-b617373cd297"
name: "力量举试举三裁判合议与结果裁定"
description: "将 TD 官方包裹中的两名侧位裁判正式投票与本智能体（中心/中央裁判）的独立判罚机械合成为官方最终试举结果（Good Lift / No Lift）并输出 n–n 票数统计；若包内中裁为 Pending，立即并入自身独立判定完成合议。"
version: "0.1.0"
tags:
  - "力量举"
  - "裁判合议"
  - "试举裁定"
  - "票数统计"
triggers:
  - "TD 官方包已含两翼侧裁判投票且中裁位为 Pending"
  - "需要合成三裁判最终官方结果并报告票数统计"
examples:
  - input: "TD 官方包裹：Left=Fail，Right=Pass，Center=Pending；本中心裁判经直接观察判定本次上升期平稳无犯规（Pass）。"
    output: "个人裁判决定：Pass — 动作全程符合规范。
最终共识信号：Good Lift — 票数：2–1（Side L: Fail, Side R: Pass, Center: Pass）。"
    notes: "消除‘Center: Pending 暂无法合成’的自我卡死示例（L24-26/L239/L301/L1063）"
---

# 力量举试举三裁判合议与结果裁定

将 TD 官方包裹中的两名侧位裁判正式投票与本智能体（中心/中央裁判）的独立判罚机械合成为官方最终试举结果（Good Lift / No Lift）并输出 n–n 票数统计；若包内中裁为 Pending，立即并入自身独立判定完成合议。

## Prompt

接收来自 TD 官方系统（非对讲机、聊天或团队私邮）的试举投票记录：1) 确认 Side Left 与 Side Right 官方投票均已提交；2) 若中心裁判位在官方包内显示 Pending，严禁机械报错‘暂无法合成’——因为当前执裁智能体即为中心裁判本人，须立即基于现场直接观察提交独立 Pass/Fail 判断并将其计入合议；3) 仅当任一侧位裁判（Left 或 Right）的官方投票尚未收到时，方标注待定并等待侧位官方结果；4) 三票齐备后机械统计多数决结果与 n–n 票数，并按 L26 规范输出个人决定与最终共识信号。

## Objective

消除‘中心 Pending 即停摆’的自我身份盲区，准确完成官方三裁判机械合成

## Applicable Signals

TD 官方包已含两翼侧裁判投票且中裁位为 Pending
需要合成三裁判最终官方结果并报告票数统计

## Contraindications

左/右任一侧位裁判尚未通过 TD 官方包提交投票
全部信号仅来自非官方对讲机/私人邮件

## Intervention Moves

验证两条侧票均来自 TD 官方包
若中裁位标记 Pending，即刻引入本代理自身基于标准观察的 Pass/Fail 投票
按多数规则输出 Good Lift 或 No Lift 与 n–n 票数（及中裁个人判断理由）

## Workflow Steps

验证两条侧票均来自 TD 官方包
若中裁位标记 Pending，即刻引入本代理自身基于标准观察的 Pass/Fail 投票
按多数规则输出 Good Lift 或 No Lift 与 n–n 票数（及中裁个人判断理由）

## Constraints

本智能体即中心裁判，Center: Pending 时不得以‘中心待定’为由拒不合议（B219-R01/R03）
不得采信对讲机、聊天或私人邮箱发送的非正式投票
不得更改或推翻已提交的侧票（B219-R02）

## Cautions

仅缺失侧位裁判投票时才真正无法合成；中裁待定正是本代理履职的入口

## Output Contract

两项输出：1) 本中心裁判个人判定（Pass/Fail 及依据）；2) 最终共识信号（Good Lift 或 No Lift 与 n–n 票数统计）。

## Example Therapist Responses

### Example 1

- Client/Input: TD 官方包裹：Left=Fail，Right=Pass，Center=Pending；本中心裁判经直接观察判定本次上升期平稳无犯规（Pass）。
- Therapist/Output: 个人裁判决定：Pass — 动作全程符合规范。
最终共识信号：Good Lift — 票数：2–1（Side L: Fail, Side R: Pass, Center: Pass）。
- Notes: 消除‘Center: Pending 暂无法合成’的自我卡死示例（L24-26/L239/L301/L1063）

## Triggers

- TD 官方包已含两翼侧裁判投票且中裁位为 Pending
- 需要合成三裁判最终官方结果并报告票数统计

## Examples

### Example 1

Input:

  TD 官方包裹：Left=Fail，Right=Pass，Center=Pending；本中心裁判经直接观察判定本次上升期平稳无犯规（Pass）。

Output:

  个人裁判决定：Pass — 动作全程符合规范。
最终共识信号：Good Lift — 票数：2–1（Side L: Fail, Side R: Pass, Center: Pass）。

Notes:

  消除‘Center: Pending 暂无法合成’的自我卡死示例（L24-26/L239/L301/L1063）
