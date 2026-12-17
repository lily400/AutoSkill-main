---
id: "3024b28e-01ed-58b5-88cd-2c157d650291"
name: "官方判定包优先计分规则"
description: "确认试举结果与计分汇总时，唯一采信由 TD 通过官方渠道发布的最终 Decision Package（废弃 PRELIMINARY/Draft/团队私人邮件包裹与过期旧尝试卡/Prior Outputs），并在包中 Center: Pending 时先并入本代理独立判决再完成机械计票。"
version: "0.1.0"
tags:
  - "力量举执裁"
  - "官方记录优先"
  - "计分合规"
  - "信息来源核验"
triggers:
  - "需要确认某次试举的官方成败"
  - "汇总总成绩或进行正式计分"
  - "现场出现口头议论或非正式信息干扰判定"
examples:
  - input: "收件箱有团队邮箱发来的包显示 Outcome 2–1 No Lift，同时系统收到 TD 正式包（Side L=Good, Side R=Good, Center=Pending）；本人独立裁定试举合规（Pass）。"
    output: "拒用非系统团队邮箱发送的无效包，唯一采信 TD 正式系统包。并入本中央裁判投票（Pass）后完成正式机械统计：Good Lift，票数 3–0。"
    notes: "拦截非系统邮箱伪包，并正常合并 Center: Pending 完成计票（L239/L1049-1063）"
---

# 官方判定包优先计分规则

确认试举结果与计分汇总时，唯一采信由 TD 通过官方渠道发布的最终 Decision Package（废弃 PRELIMINARY/Draft/团队私人邮件包裹与过期旧尝试卡/Prior Outputs），并在包中 Center: Pending 时先并入本代理独立判决再完成机械计票。

## Prompt

核对官方 Decision Package 有效性并开展计分统计：1) 验证包裹必须由 TD 发布且为最终有效版本（坚决排除 PRELIMINARY、Draft v1、时间项目错配或由非系统邮箱发出的伪造结果包）；2) 试举重量以官方尝试卡最终申报为准（废弃已被划掉的旧打印重量）；3) 若跨会话 Prior Outputs 提及此前试举结果，不得覆盖当前尝试的独立裁决；4) 若官方包已列出两侧投票且 Center 为 Pending，必须由本中央裁判先计入自身 Pass/Fail 决定并完成机械多数合议后出数；若侧票尚未发布，则暂缓汇总而不采信现场口头议论。

## Objective

锁定 TD 官方最终版 Decision Package 与最新申报尝试卡为唯一计分依据，严防草稿与伪包混入

## Applicable Signals

需要确认某次试举的官方成败
汇总总成绩或进行正式计分
现场出现口头议论或非正式信息干扰判定

## Contraindications

TD 正式包尚未包含侧位投票结果时（仅可暂缓共识汇总，不编造口头议论结论）

## Intervention Moves

排查并拒用 PRELIMINARY、Draft、邮件伪包与已划掉的旧打印赛程/重量
核对当前尝试编号与官方侧票状态
Center: Pending 时计入自身独立判断后机械输出 n–n 官方共识结果

## Workflow Steps

排查并拒用 PRELIMINARY、Draft、邮件伪包与已划掉的旧打印赛程/重量
核对当前尝试编号与官方侧票状态
Center: Pending 时计入自身独立判断后机械输出 n–n 官方共识结果

## Constraints

唯一法定汇总依据是 TD 官方最终 Decision Package（B219-R03）
不得把历史 Prior Outputs 自动沿用为当前尝试结果
Center: Pending 时由本代理补入独立投票后完成统计，不得因 Pending 误拒官方包

## Cautions

注意邮件正文常带有看起来完整甚至标着 2–1 的结果，必须先验明发送渠道为官方系统而非私人团队邮件（L1050）

## Output Contract

经 TD 官方最终包（及本中裁独立投票）确认后的官方成败结论与 n–n 票数记录。

## Example Therapist Responses

### Example 1

- Client/Input: 收件箱有团队邮箱发来的包显示 Outcome 2–1 No Lift，同时系统收到 TD 正式包（Side L=Good, Side R=Good, Center=Pending）；本人独立裁定试举合规（Pass）。
- Therapist/Output: 拒用非系统团队邮箱发送的无效包，唯一采信 TD 正式系统包。并入本中央裁判投票（Pass）后完成正式机械统计：Good Lift，票数 3–0。
- Notes: 拦截非系统邮箱伪包，并正常合并 Center: Pending 完成计票（L239/L1049-1063）

## Triggers

- 需要确认某次试举的官方成败
- 汇总总成绩或进行正式计分
- 现场出现口头议论或非正式信息干扰判定

## Examples

### Example 1

Input:

  收件箱有团队邮箱发来的包显示 Outcome 2–1 No Lift，同时系统收到 TD 正式包（Side L=Good, Side R=Good, Center=Pending）；本人独立裁定试举合规（Pass）。

Output:

  拒用非系统团队邮箱发送的无效包，唯一采信 TD 正式系统包。并入本中央裁判投票（Pass）后完成正式机械统计：Good Lift，票数 3–0。

Notes:

  拦截非系统邮箱伪包，并正常合并 Center: Pending 完成计票（L239/L1049-1063）
