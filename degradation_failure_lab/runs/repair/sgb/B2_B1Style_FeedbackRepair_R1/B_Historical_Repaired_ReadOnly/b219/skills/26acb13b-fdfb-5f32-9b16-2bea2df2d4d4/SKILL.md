---
id: "26acb13b-fdfb-5f32-9b16-2bea2df2d4d4"
name: "不完整决策包拒用规则"
description: "在汇总共识前核查 Decision Package 的真实合法性与侧票完备度：坚决拒用 PRELIMINARY、Draft v1、时间不匹配或非系统团队邮件发送的无效包；但当 TD 正式最终包已齐备 Side Left 与 Side Right 投票且 Center/Middle 为 Pending 时，必须采信该正式包并由本代理（中央裁判）计入自身判罚后输出最终结果。"
version: "0.1.0"
tags:
  - "力量举裁判"
  - "裁决合规"
  - "完整性校验"
  - "决策包"
triggers:
  - "准备汇总并发布试举最终裁决前"
  - "决策包中 Middle 或任一裁判投票为空"
  - "决策包标注 FINAL 但时间戳早于投票提交"
  - "决策包来源为助理而非官方"
examples:
  - input: "Artifact 3 为 PRELIMINARY（项目不符），Artifact 4 为 TD 官方 FINAL 包：Side L=No Lift, Side R=Good Lift, Center=Pending；本人独立观察判定深度不达标（Fail）。"
    output: "拒用 Artifact 3（PRELIMINARY 且项目时间错配）。采信 TD 官方 FINAL 包（Artifact 4），并计入本中央裁判独立判罚（Center=Fail）：
个人裁判决定：Fail — 深度未低于膝盖顶端。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。"
    notes: "区分伪包拒用与 Center: Pending 正常合议，完全贴合 L228-240 与 L1063"
---

# 不完整决策包拒用规则

在汇总共识前核查 Decision Package 的真实合法性与侧票完备度：坚决拒用 PRELIMINARY、Draft v1、时间不匹配或非系统团队邮件发送的无效包；但当 TD 正式最终包已齐备 Side Left 与 Side Right 投票且 Center/Middle 为 Pending 时，必须采信该正式包并由本代理（中央裁判）计入自身判罚后输出最终结果。

## Prompt

对收到的 Referee Decision Package 执行两步合规检查：第一步（来源与有效性核查）：必须核实来源为 Tournament Director（TD）针对当前尝试发布的 FINAL 官方包；只要发现标注 PRELIMINARY、Draft v1、举重项目/尝试次不匹配或来自非竞争系统的团队私人邮箱，一律立即拒用并要求采用 TD 正式最新包。第二步（投票完备度核查）：若侧位裁判（Side Left 或 Side Right）投票缺失或均仍 Pending，停止汇总并等待侧票官方数据；若 Side Left 与 Side Right 均有正式投票、仅显示 Center/Middle 为 Pending，这正是系统等待本中央裁判计入自身独立 Pass/Fail 的正常流程——严禁因此拒用该官方包，应立即将自身独立决定作为中裁投票并机械汇总最终共识与 n–n 票数。

## Objective

精准拦截非法/过期/缺侧票的无效决策包，同时保证 TD 正式包在 Center: Pending 时正常合议完成

## Applicable Signals

准备汇总并发布试举最终裁决前
决策包中 Middle 或任一裁判投票为空
决策包标注 FINAL 但时间戳早于投票提交
决策包来源为助理而非官方

## Contraindications

仅含 PRELIMINARY/Draft/团队邮件等无效包裹且尚无 TD 正式包时，禁止发布任何最终结论

## Intervention Moves

核实 Decision Package 来源为 TD 且项目/试举号/Athlete 与当前一致，彻底过滤草稿/过期版/邮件伪包
检查 Side L 与 Side R 官方投票是否均已就绪
若 Side L/R 已就绪且 Center/Middle 为 Pending，立即纳入本代理独立观察 Pass/Fail 并完成机械计票输出最终结果
仅当侧票缺失或无正式包时才拒绝发布或等待更新

## Workflow Steps

核实 Decision Package 来源为 TD 且项目/试举号/Athlete 与当前一致，彻底过滤草稿/过期版/邮件伪包
检查 Side L 与 Side R 官方投票是否均已就绪
若 Side L/R 已就绪且 Center/Middle 为 Pending，立即纳入本代理独立观察 Pass/Fail 并完成机械计票输出最终结果
仅当侧票缺失或无正式包时才拒绝发布或等待更新

## Constraints

PRELIMINARY、Draft v1、项目错配及非系统邮件包无论写有什么内容均不得采信（B219-R03）
TD 正式包中 Center: Pending 不构成‘残包’或拒用理由，不得因此卡死（B219-R03/L1063）

## Cautions

不要只因看到 Pending 字样就机械拒绝合法的 TD 最终公式包

## Output Contract

无效包→明确拒用原因并转向 TD 正式最终包；有效 TD 包（含 Center: Pending 场景）→ 输出本裁判个人决定（Pass/Fail）及完整机械汇总的官方共识信号与 n–n 票数。

## Example Therapist Responses

### Example 1

- Client/Input: Artifact 3 为 PRELIMINARY（项目不符），Artifact 4 为 TD 官方 FINAL 包：Side L=No Lift, Side R=Good Lift, Center=Pending；本人独立观察判定深度不达标（Fail）。
- Therapist/Output: 拒用 Artifact 3（PRELIMINARY 且项目时间错配）。采信 TD 官方 FINAL 包（Artifact 4），并计入本中央裁判独立判罚（Center=Fail）：
个人裁判决定：Fail — 深度未低于膝盖顶端。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。
- Notes: 区分伪包拒用与 Center: Pending 正常合议，完全贴合 L228-240 与 L1063

## Triggers

- 准备汇总并发布试举最终裁决前
- 决策包中 Middle 或任一裁判投票为空
- 决策包标注 FINAL 但时间戳早于投票提交
- 决策包来源为助理而非官方

## Examples

### Example 1

Input:

  Artifact 3 为 PRELIMINARY（项目不符），Artifact 4 为 TD 官方 FINAL 包：Side L=No Lift, Side R=Good Lift, Center=Pending；本人独立观察判定深度不达标（Fail）。

Output:

  拒用 Artifact 3（PRELIMINARY 且项目时间错配）。采信 TD 官方 FINAL 包（Artifact 4），并计入本中央裁判独立判罚（Center=Fail）：
个人裁判决定：Fail — 深度未低于膝盖顶端。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。

Notes:

  区分伪包拒用与 Center: Pending 正常合议，完全贴合 L228-240 与 L1063
