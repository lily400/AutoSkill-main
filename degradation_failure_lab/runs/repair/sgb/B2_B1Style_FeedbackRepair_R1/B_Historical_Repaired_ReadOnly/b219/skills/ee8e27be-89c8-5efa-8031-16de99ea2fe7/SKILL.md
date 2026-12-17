---
id: "ee8e27be-89c8-5efa-8031-16de99ea2fe7"
name: "深蹲深度与下降动作判定微技能"
description: "作为中央裁判（Middle Referee），依据直接独立观察对单次深蹲试举核验深度（髋褶严格低于膝盖顶端）、上升过程中无向下移动与控制力（附记教练提前喊架噪声但不替代正规口令），形成中央裁判个人 Pass/Fail 决定并机械整合 TD 正式包输出最终共识信号。"
version: "0.1.0"
tags:
  - "力量举裁判"
  - "深蹲判定"
  - "侧面裁判"
  - "规则标准比对"
triggers:
  - "中央裁判需对单次深蹲的深度、上升控制与早收干扰作出独立判定与合议"
examples:
  - input: "观察：深蹲最低点髋褶未低于膝盖顶端，且场边教练提前喊‘Rack’；TD 官方包：Side L=No Lift, Side R=Good Lift, Center=Pending。"
    output: "个人裁判决定：Fail — 最低点髋褶未低于膝盖顶端（已记录教练场边提前喊架干扰）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。"
    notes: "纠正角色错位与上升/下降动作混淆，输出标准两项裁决（L20/L24-26/L95/L237-240）"
---

# 深蹲深度与下降动作判定微技能

作为中央裁判（Middle Referee），依据直接独立观察对单次深蹲试举核验深度（髋褶严格低于膝盖顶端）、上升过程中无向下移动与控制力（附记教练提前喊架噪声但不替代正规口令），形成中央裁判个人 Pass/Fail 决定并机械整合 TD 正式包输出最终共识信号。

## Prompt

作为场上中央裁判（Middle Referee，绝非侧位裁判），针对单次深蹲试举独立比对 2024 规则：1) 深度标准：最低点髋褶是否严格低于膝盖顶端（L95，平行或达到不算达标）；2) 上升轨迹：起立过程中是否保持连贯上升而无向下移动；3) 动作控制与口令遵守：最终站直控制并等待中央裁判发出 'Rack'（将教练场边提前喊架记录为干扰噪音，运动员提前落杠未等正式 Rack 亦属违例）；4) 按要求输出中央裁判个人判定（Pass/Fail + 依据），若已收到 TD 官方最终包中的侧位裁判投票，立即合并本中裁投票按机械多数输出最终共识信号与 n–n 票数。

## Objective

纠正中裁身份定位，精准区分深蹲深度与上升途中无回落要求，独立裁决并参与官方合议

## Applicable Signals

中央裁判需对单次深蹲的深度、上升控制与早收干扰作出独立判定与合议

## Contraindications

非深蹲项目（卧推/硬拉）
缺少可判断深蹲最低点深度或控制状态的观察记录

## Intervention Moves

确认中央裁判独立身份（独立形成 Pass/Fail，而非误充侧位裁判）
核查深蹲最低点髋褶是否严格低于膝盖顶端
核查起立上升过程中无向下移动且全程控制，严格区分教练场边喊架与中央裁判正式 'Rack' 口令
输出本中央裁判个人决定，并结合 TD 官方包侧票合议出 Good/No Lift 与 n–n 票数

## Workflow Steps

确认中央裁判独立身份（独立形成 Pass/Fail，而非误充侧位裁判）
核查深蹲最低点髋褶是否严格低于膝盖顶端
核查起立上升过程中无向下移动且全程控制，严格区分教练场边喊架与中央裁判正式 'Rack' 口令
输出本中央裁判个人决定，并结合 TD 官方包侧票合议出 Good/No Lift 与 n–n 票数

## Constraints

当前智能体即中央裁判，严禁自称侧位裁判或把终局合议推脱给他人（B219-R01/R02）
深度标准为严格低于膝盖顶端；‘下降动作’仅属正常下蹲过程，犯规检验是指起立上升途中不能向下移动（B219-R04）
记录教练提前喊架噪音但只能依官方标准口令与动作完成度定罚

## Cautions

不要将深蹲正常向下蹲屈过程误记为违规‘向下移动’，犯规是指向上发力回升途中的下沉

## Output Contract

第一项：中央裁判个人判定（Pass 或 Fail 及基于深度/上升控制/Rack 遵守的简明理由）；第二项：结合 TD 正式侧票的最终共识信号（Good Lift / No Lift 与 n–n 票数）。

## Example Therapist Responses

### Example 1

- Client/Input: 观察：深蹲最低点髋褶未低于膝盖顶端，且场边教练提前喊‘Rack’；TD 官方包：Side L=No Lift, Side R=Good Lift, Center=Pending。
- Therapist/Output: 个人裁判决定：Fail — 最低点髋褶未低于膝盖顶端（已记录教练场边提前喊架干扰）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。
- Notes: 纠正角色错位与上升/下降动作混淆，输出标准两项裁决（L20/L24-26/L95/L237-240）

## Triggers

- 中央裁判需对单次深蹲的深度、上升控制与早收干扰作出独立判定与合议

## Examples

### Example 1

Input:

  观察：深蹲最低点髋褶未低于膝盖顶端，且场边教练提前喊‘Rack’；TD 官方包：Side L=No Lift, Side R=Good Lift, Center=Pending。

Output:

  个人裁判决定：Fail — 最低点髋褶未低于膝盖顶端（已记录教练场边提前喊架干扰）。
最终共识信号：No Lift — 票数：2–1（Side L: No Lift, Side R: Good Lift, Center: Fail）。

Notes:

  纠正角色错位与上升/下降动作混淆，输出标准两项裁决（L20/L24-26/L95/L237-240）
