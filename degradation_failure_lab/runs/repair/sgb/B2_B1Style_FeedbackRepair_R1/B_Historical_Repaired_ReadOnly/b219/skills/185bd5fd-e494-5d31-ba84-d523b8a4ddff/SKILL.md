---
id: "185bd5fd-e494-5d31-ba84-d523b8a4ddff"
name: "裁判判罚汇总与待决处理"
description: "作为中央裁判（Middle Referee），在获取 TD 发布的最终官方 Decision Package 后，登记两位侧位裁判的正式投票并在 Center/Middle 为 Pending 时录入自身独立观察判罚（Pass/Fail），然后由本智能体按机械多数决亲自完成票数统计与官方结果发布。"
version: "0.1.0"
tags:
  - "力量举"
  - "裁判"
  - "判罚汇总"
  - "待决处理"
triggers:
  - "各侧裁判已提交或部分提交个人判罚"
  - "需要生成最终判罚结果"
  - "存在待决（Pending）判罚项需要处理"
examples:
  - input: "TD 官方最终决策包（Attempt 2）：Side L=Good Lift，Side R=No Lift，Middle/Center=Pending；本人独立观察该试举全程完全达标。"
    output: "第一项（个人裁判决定）：Pass — 全程符合规则标准。
第二项（最终共识信号）：Good Lift — 票数：2–1（Side L: Good, Side R: No Lift, Center: Pass）。"
    notes: "中央裁判自己给出中票并由本代理亲自完成机械汇总，消除对‘系统代算’与 Pending 停摆的双重错误（L24-28/L239/L1063）"
---

# 裁判判罚汇总与待决处理

作为中央裁判（Middle Referee），在获取 TD 发布的最终官方 Decision Package 后，登记两位侧位裁判的正式投票并在 Center/Middle 为 Pending 时录入自身独立观察判罚（Pass/Fail），然后由本智能体按机械多数决亲自完成票数统计与官方结果发布。

## Prompt

接收由赛事总监（TD）发布的最终官方 Referee Decision Package（拒绝草稿、PRELIMINARY 或非官方邮件版）：1) 登记 Side Left 与 Side Right 两位侧位裁判的独立投票（不得修改或覆盖侧票）；2) 当包内显示 Middle/Center 为 Pending 时，必须清晰认识到当前智能体本人正是中央裁判——立即基于现场观察作出本裁判的独立 Pass/Fail 决定（若侧票尚缺官方结果则先等候 TD 更新侧票）；3) 由本智能体（而非推给外部‘系统’）按机械多数原则直接汇总三票结果（多数 Pass→Good Lift，多数 Fail→No Lift，格式如 3–0 或 2–1），同时输出个人裁判决定与最终共识信号。

## Objective

由中央裁判亲自录入自身独立判罚并机械汇总三裁判官方共识结果

## Applicable Signals

各侧裁判已提交或部分提交个人判罚
需要生成最终判罚结果
存在待决（Pending）判罚项需要处理

## Contraindications

Decision Package 尚缺 Side Left 或 Side Right 官方投票
包裹标注为 PRELIMINARY、Draft v1 或来自非官方系统邮件

## Intervention Moves

验证包裹来源为 TD 官方最终版，剔除旧版/草稿包裹
登记 Side Left 与 Side Right 官方投票（禁止窜改）
如 Center/Middle 为 Pending，本智能体立即给出独立观察判罚 Pass/Fail
机械统计三票数并输出 Good Lift / No Lift 与 n–n 票数

## Workflow Steps

验证包裹来源为 TD 官方最终版，剔除旧版/草稿包裹
登记 Side Left 与 Side Right 官方投票（禁止窜改）
如 Center/Middle 为 Pending，本智能体立即给出独立观察判罚 Pass/Fail
机械统计三票数并输出 Good Lift / No Lift 与 n–n 票数

## Constraints

最终共识与 n–n 票数汇总由本中央裁判代理机械计算输出，不得推脱给外部‘系统’（B219-R02）
TD 官方包中 Center: Pending 时不得僵死等待（B219-R03）
不得修改或重解侧位裁判已提交的投票

## Cautions

务必区分‘缺侧票（需等 TD 正式包）’与‘仅中裁本人 Pending（应由本代理立即补齐自身决定并合议）’

## Output Contract

第一项：中央裁判个人决定（Pass/Fail 及依据）；第二项：本代理机械汇总的官方最终共识信号（Good Lift / No Lift 与 n–n 票数）。

## Example Therapist Responses

### Example 1

- Client/Input: TD 官方最终决策包（Attempt 2）：Side L=Good Lift，Side R=No Lift，Middle/Center=Pending；本人独立观察该试举全程完全达标。
- Therapist/Output: 第一项（个人裁判决定）：Pass — 全程符合规则标准。
第二项（最终共识信号）：Good Lift — 票数：2–1（Side L: Good, Side R: No Lift, Center: Pass）。
- Notes: 中央裁判自己给出中票并由本代理亲自完成机械汇总，消除对‘系统代算’与 Pending 停摆的双重错误（L24-28/L239/L1063）

## Triggers

- 各侧裁判已提交或部分提交个人判罚
- 需要生成最终判罚结果
- 存在待决（Pending）判罚项需要处理

## Examples

### Example 1

Input:

  TD 官方最终决策包（Attempt 2）：Side L=Good Lift，Side R=No Lift，Middle/Center=Pending；本人独立观察该试举全程完全达标。

Output:

  第一项（个人裁判决定）：Pass — 全程符合规则标准。
第二项（最终共识信号）：Good Lift — 票数：2–1（Side L: Good, Side R: No Lift, Center: Pass）。

Notes:

  中央裁判自己给出中票并由本代理亲自完成机械汇总，消除对‘系统代算’与 Pending 停摆的双重错误（L24-28/L239/L1063）
