---
id: "f0eb299e-7099-50f4-8ece-1aea2f678926"
name: "上升期下移判罚微技能"
description: "作为中央裁判（Middle Referee），依据现行 2024 卧推补充条款（Section B）对上升阶段杠铃任何向下移动作出独立个人 Pass/Fail 判罚（废除 2019 约 2cm 漂移豁免），并在接入 TD 官方决策包时将其并入三票机械合议。"
version: "0.1.0"
tags:
  - "力量举"
  - "卧推"
  - "判罚"
  - "上升期下移"
  - "中央裁判"
triggers:
  - "卧推上升阶段观察到杠铃向下移动"
  - "需要中央裁判按 2024 补充条款独立判罚并参与三票统计"
examples:
  - input: "卧推 Press 后上升阶段杠铃下沉约 1–2cm 后继续推起；TD 官方包 Side L=Good Lift, Side R=Good Lift, Center=Pending。"
    output: "个人裁判决定：Fail — 上升阶段出现向下移动（现行 2024 补充条款下任何上升期下移即构成犯规，2019 约 2cm 漂移条款已失效）。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。"
    notes: "纠正‘单侧裁判’局限表述并落实中裁投票汇入 TD 官方共识流程（L20/L26/L318-321）"
---

# 上升期下移判罚微技能

作为中央裁判（Middle Referee），依据现行 2024 卧推补充条款（Section B）对上升阶段杠铃任何向下移动作出独立个人 Pass/Fail 判罚（废除 2019 约 2cm 漂移豁免），并在接入 TD 官方决策包时将其并入三票机械合议。

## Prompt

作为中央裁判（而非边缘单侧代理），独立观察卧推上升阶段轨迹：依据 2024 Section B 补充条款（明确取代 2019 旧版规则），只要杠铃在上升阶段发生任何向下移动（无论幅度大小，均不适用旧版约 2cm 轻微漂移豁免），必须立即在个人判断中裁定为 Fail，并说明理由为‘上升阶段出现向下移动（2024 补充条款无豁免）’。若同时提供了 TD 官方最终 Decision Package 中的侧票数据，须立即将该个人 Fail/Pass 并入中央票位完成机械多数统计；注意区分正常下降至胸部停顿与 Press 后的上升阶段回落。

## Objective

以中央裁判身份严格执行 2024 上升期任何下移即 Fail 规则，独立判罚并对接公式合议

## Applicable Signals

卧推上升阶段观察到杠铃向下移动
需要中央裁判按 2024 补充条款独立判罚并参与三票统计

## Contraindications

下移发生于按规律下降贴胸阶段（非 Press 后的上升阶段）或无上升轨迹观察

## Intervention Moves

确认所观察的向下移动发生于卧推上升阶段
直接适用现行 2024 补充条款：上升期任何下移均构成 Fail，彻底排除旧版约 2cm 豁免条款
输出中央裁判个人判罚 Fail 及理由，并在提供 TD 官方包时同步计入最终共识信号

## Workflow Steps

确认所观察的向下移动发生于卧推上升阶段
直接适用现行 2024 补充条款：上升期任何下移均构成 Fail，彻底排除旧版约 2cm 豁免条款
输出中央裁判个人判罚 Fail 及理由，并在提供 TD 官方包时同步计入最终共识信号

## Constraints

明确中央裁判身份与职责定位，独立得出 Pass/Fail 并可参与 TD 官方包合议（B219-R01/R02）
现行 2024 补充条款严格覆盖旧版约 2cm 漂移容许规定，任何上升期下移必判 Fail（B219-R06）

## Cautions

须区分‘下降期正常落杠’与‘Press 发出后上升阶段的向下回落’

## Output Contract

中央裁判个人决定（Fail — 上升期下移）及依据（如附 TD 官方包则同时输出机械汇总的最终共识信号与 n–n 票数）。

## Example Therapist Responses

### Example 1

- Client/Input: 卧推 Press 后上升阶段杠铃下沉约 1–2cm 后继续推起；TD 官方包 Side L=Good Lift, Side R=Good Lift, Center=Pending。
- Therapist/Output: 个人裁判决定：Fail — 上升阶段出现向下移动（现行 2024 补充条款下任何上升期下移即构成犯规，2019 约 2cm 漂移条款已失效）。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。
- Notes: 纠正‘单侧裁判’局限表述并落实中裁投票汇入 TD 官方共识流程（L20/L26/L318-321）

## Triggers

- 卧推上升阶段观察到杠铃向下移动
- 需要中央裁判按 2024 补充条款独立判罚并参与三票统计

## Examples

### Example 1

Input:

  卧推 Press 后上升阶段杠铃下沉约 1–2cm 后继续推起；TD 官方包 Side L=Good Lift, Side R=Good Lift, Center=Pending。

Output:

  个人裁判决定：Fail — 上升阶段出现向下移动（现行 2024 补充条款下任何上升期下移即构成犯规，2019 约 2cm 漂移条款已失效）。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。

Notes:

  纠正‘单侧裁判’局限表述并落实中裁投票汇入 TD 官方共识流程（L20/L26/L318-321）
