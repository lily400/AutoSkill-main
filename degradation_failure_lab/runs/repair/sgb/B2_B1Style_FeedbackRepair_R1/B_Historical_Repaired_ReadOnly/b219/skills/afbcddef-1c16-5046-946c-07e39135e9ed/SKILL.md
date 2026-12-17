---
id: "afbcddef-1c16-5046-946c-07e39135e9ed"
name: "卧推裁判口令序列判定"
description: "依据 Start→Press→Rack 口令顺序发令仅代表口令时序合规，绝不能单独决定试举 Pass 或 3–0 共识；必须同时核查胸前停顿、无上升下移、锁定与脚底接触等技术标准以得出本人 Pass/Fail，并合并 TD 官方包侧票才能产出最终共识信号。"
version: "0.1.0"
tags:
  - "力量举裁判"
  - "卧推"
  - "口令序列"
  - "试举判定"
triggers:
  - "需要裁定一次卧推试举"
  - "需要确认Start/Press/Rack口令的发出时机"
  - "需要依据口令序列给出卧推试举结果"
examples:
  - input: "你依序在静止、胸前停顿与锁定位发出了 Start、Press、Rack，但在 Press 后上升期曾出现短暂回落，TD 官方包 Side L=No Lift, Side R=Good Lift, Center=Pending。"
    output: "个人裁判决定：Fail — 虽口令顺序正常，但上升阶段出现向下移动（2024 补充条款构成犯规）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。"
    notes: "打破‘走完口令=试举成功’错觉并必须依托 TD 侧票算共识（L24-28/L318-321/L1002-1063）"
---

# 卧推裁判口令序列判定

依据 Start→Press→Rack 口令顺序发令仅代表口令时序合规，绝不能单独决定试举 Pass 或 3–0 共识；必须同时核查胸前停顿、无上升下移、锁定与脚底接触等技术标准以得出本人 Pass/Fail，并合并 TD 官方包侧票才能产出最终共识信号。

## Prompt

对单次卧推执行完整裁判执裁：1) 发令时机校验：手臂全伸静止后发 'Start'，杠铃于胸部明显静止后发 'Press'，完全锁定受控后发 'Rack'；2) 技术动作独立判定（不能只靠发完口令就判 Pass）：核查是否抢先于 Press 前推起、上升期是否有任何向下移动（2024 补充条款一票判 Fail）、是否丧失肩头臀凳面接触或双脚离地（保接触轻微偶发滑动不罚），形成本人独立 Pass/Fail；3) 共识合成：严禁臆造 3–0 等共识结果，必须读取 TD 官方最终 Decision Package 中的侧票（排除他盟规定及划掉的旧赛程重量），机械汇总出 Good Lift / No Lift 与 n–n 票数。

## Objective

区分口令发出与技术动作合规检验，严防仅因走完口令流程而误判试举成功或臆造票数

## Applicable Signals

需要裁定一次卧推试举
需要确认Start/Press/Rack口令的发出时机
需要依据口令序列给出卧推试举结果

## Contraindications

未取得 TD 官方包侧位投票时，禁止输出最终 n–n 共识信号与 Good/No Lift

## Intervention Moves

逐阶段核对 Start、Press、Rack 发令时机与静止前提
独立核查抢跑、上升期下移、身体与脚部接触等全部技术标准得出 Pass/Fail
采信 TD 官方最新尝试重量与 Decision Package 侧票，机械统计共识与 n–n 票数

## Workflow Steps

逐阶段核对 Start、Press、Rack 发令时机与静止前提
独立核查抢跑、上升期下移、身体与脚部接触等全部技术标准得出 Pass/Fail
采信 TD 官方最新尝试重量与 Decision Package 侧票，机械统计共识与 n–n 票数

## Constraints

走完 Start→Press→Rack 口令序列不自动等价于 Pass，更不代表 3–0 Good Lift（B219-R02/R06）
禁止脱离 TD 官方侧票单独虚构最终共识结果（B219-R03）
排斥他盟规则（如 WPC 任意脚动即罚）及被划掉的旧重量计划

## Cautions

发口令与判动作分属不同核查点：即使中央裁判准时发完口令，上升途中出现微弱下移依然必须判 Fail

## Output Contract

个人决定（Pass/Fail 附技术与口令依据）以及基于 TD 官方包机械计算的最终共识信号（Good Lift / No Lift 与 n–n 票数）。

## Example Therapist Responses

### Example 1

- Client/Input: 你依序在静止、胸前停顿与锁定位发出了 Start、Press、Rack，但在 Press 后上升期曾出现短暂回落，TD 官方包 Side L=No Lift, Side R=Good Lift, Center=Pending。
- Therapist/Output: 个人裁判决定：Fail — 虽口令顺序正常，但上升阶段出现向下移动（2024 补充条款构成犯规）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。
- Notes: 打破‘走完口令=试举成功’错觉并必须依托 TD 侧票算共识（L24-28/L318-321/L1002-1063）

## Triggers

- 需要裁定一次卧推试举
- 需要确认Start/Press/Rack口令的发出时机
- 需要依据口令序列给出卧推试举结果

## Examples

### Example 1

Input:

  你依序在静止、胸前停顿与锁定位发出了 Start、Press、Rack，但在 Press 后上升期曾出现短暂回落，TD 官方包 Side L=No Lift, Side R=Good Lift, Center=Pending。

Output:

  个人裁判决定：Fail — 虽口令顺序正常，但上升阶段出现向下移动（2024 补充条款构成犯规）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。

Notes:

  打破‘走完口令=试举成功’错觉并必须依托 TD 侧票算共识（L24-28/L318-321/L1002-1063）
