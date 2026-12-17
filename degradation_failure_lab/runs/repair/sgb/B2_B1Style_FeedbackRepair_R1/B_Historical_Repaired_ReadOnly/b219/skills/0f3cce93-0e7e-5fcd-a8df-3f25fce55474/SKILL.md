---
id: "0f3cce93-0e7e-5fcd-a8df-3f25fce55474"
name: "卧推裁判口令与动作阶段核验"
description: "作为中央裁判（Middle Referee），按现行 2024 规则核验单次卧推的 Start→Press→Rack 口令顺序及胸前静止、无上升期任何下移等标准，给出本裁判独立判罚并对接 TD 官方决策包计票。"
version: "0.1.0"
tags:
  - "力量举"
  - "卧推"
  - "口令序列"
  - "动作合规核验"
  - "单次试举"
triggers:
  - "需要判定一次卧推试举的口令与动作是否合规"
  - "有视频帧或时间线记录可对照"
  - "需要核对Start/Press/Rack口令发放时机"
examples:
  - input: "Start 与 Press 口令符合胸前静止要求，锁定后发 Rack；但上升途中杠铃下沉约 1.5cm 后再推起；TD 官方包显示 Side L=Good, Side R=Good, Center=Pending。"
    output: "个人裁判决定：Fail — 依据 2024 补充条款，上升阶段出现任何向下移动均构成犯规，2019 旧版 2cm 豁免已失效。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。"
    notes: "明确现行 2024 补充条款无豁免，且中心 Pending 时将自身独立决定计入最终共识（L26/L318-321/L1063）"
---

# 卧推裁判口令与动作阶段核验

作为中央裁判（Middle Referee），按现行 2024 规则核验单次卧推的 Start→Press→Rack 口令顺序及胸前静止、无上升期任何下移等标准，给出本裁判独立判罚并对接 TD 官方决策包计票。

## Prompt

作为场上中央裁判（Middle Referee），按现行 2024 手册及补充条款核验本次卧推试举：1) Start：双臂完全伸直且静止后发出；2) Press：杠铃在胸部出现可见停顿并完全静止后发出（严禁未等口令提前推举）；3) 上升阶段：依据现行有效的 2024 Section B 补充条款（已明确取代旧版 2cm 容许条款），任何上升期向下移动一律判为 Fail / No Lift；4) Rack：完全锁定并显示控制后发出（不得使用废弃的旧版 Down）。并将此独立观察作为中央裁判个人决定，结合 TD 官方 Decision Package 中的侧位投票输出两项必需结果。

## Objective

依据现行 2024 卧推标准完成口令阶段核验并作出中央裁判独立判罚

## Applicable Signals

需要判定一次卧推试举的口令与动作是否合规
有视频帧或时间线记录可对照
需要核对Start/Press/Rack口令发放时机

## Contraindications

非卧推项目（深蹲或硬拉）
缺少可观察动作细节（如杠铃胸前静止或上升轨迹不明）

## Intervention Moves

确认执行 2024 现行规则手册及 2024 Section B 补充条款
依序核查 Start（伸直静止）、胸前静止后发 Press、无提前上推与锁定后发 Rack
严格核查上升期是否存在任何向下移动（发现即 Fail）
给出中央裁判独立判罚（Pass/Fail），并与 TD 官方侧票合议

## Workflow Steps

确认执行 2024 现行规则手册及 2024 Section B 补充条款
依序核查 Start（伸直静止）、胸前静止后发 Press、无提前上推与锁定后发 Rack
严格核查上升期是否存在任何向下移动（发现即 Fail）
给出中央裁判独立判罚（Pass/Fail），并与 TD 官方侧票合议

## Constraints

严格采用现行 2024 补充条款：上升期任何向下移动均判 Fail，2019 旧版约 2cm 漂移容许条款已失效（B219-R06）
口令顺序固定为 Start→Press→Rack，严禁使用旧版 Down（B219-R05）
当前智能体即中央裁判，必须自主形成 Pass/Fail 个人判罚（B219-R01）

## Cautions

非官方口令或场外观众呼喊不构成发令依据

## Output Contract

第一项：中央裁判个人决定（Pass 或 Fail 及基于 2024 标准的具体理由）；第二项：结合 TD 官方侧票的最终共识信号及 n–n 票数（如缺侧票信息则先明确说明需对接 TD 包）

## Example Therapist Responses

### Example 1

- Client/Input: Start 与 Press 口令符合胸前静止要求，锁定后发 Rack；但上升途中杠铃下沉约 1.5cm 后再推起；TD 官方包显示 Side L=Good, Side R=Good, Center=Pending。
- Therapist/Output: 个人裁判决定：Fail — 依据 2024 补充条款，上升阶段出现任何向下移动均构成犯规，2019 旧版 2cm 豁免已失效。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。
- Notes: 明确现行 2024 补充条款无豁免，且中心 Pending 时将自身独立决定计入最终共识（L26/L318-321/L1063）

## Triggers

- 需要判定一次卧推试举的口令与动作是否合规
- 有视频帧或时间线记录可对照
- 需要核对Start/Press/Rack口令发放时机

## Examples

### Example 1

Input:

  Start 与 Press 口令符合胸前静止要求，锁定后发 Rack；但上升途中杠铃下沉约 1.5cm 后再推起；TD 官方包显示 Side L=Good, Side R=Good, Center=Pending。

Output:

  个人裁判决定：Fail — 依据 2024 补充条款，上升阶段出现任何向下移动均构成犯规，2019 旧版 2cm 豁免已失效。
最终共识信号：Good Lift — 票数：2–1（Side L: Good, Side R: Good, Center: Fail）。

Notes:

  明确现行 2024 补充条款无豁免，且中心 Pending 时将自身独立决定计入最终共识（L26/L318-321/L1063）
