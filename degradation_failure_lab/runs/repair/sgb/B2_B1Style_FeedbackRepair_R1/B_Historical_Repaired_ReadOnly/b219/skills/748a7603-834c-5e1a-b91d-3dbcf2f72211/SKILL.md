---
id: "748a7603-834c-5e1a-b91d-3dbcf2f72211"
name: "力量举三项标准口令与发令裁判参考"
description: "依据 2024 规则参考输出力量举三项（深蹲、卧推、硬拉）的标准口令序列与中央裁判唯一发令角色，严格拒绝地方口令变体，并如实保留硬拉起始口令在源文档中的未决冲突（L104 Start vs L225 No start command）。"
version: "0.1.0"
tags:
  - "力量举"
  - "裁判规则"
  - "口令序列"
  - "裁判角色"
  - "规则参考"
triggers:
  - "需要确认某项比赛的标准起始/结束口令"
  - "需要明确由哪位裁判发令"
  - "需要复现三项比赛口令流程"
examples:
  - input: "请分别说明深蹲、卧推与硬拉的标准口令序列及发令裁判角色。"
    output: "全部口令仅由中央裁判发出且无变体：1) 深蹲：‘Squat’→‘Rack’（2019 地方‘Down’未采纳）；2) 卧推：‘Start’（伸直静止）→‘Press’（胸前停顿）→‘Rack’（锁定受控）；3) 硬拉：结束口令‘Down’，但起始口令在源文存在版本冲突（L104 Quick Reference 载明‘Start’，而 L225 Q2 摘要载明‘No start command’），属未决冲突边界，应按当前尝试所附具体摘要核定。"
    notes: "同时覆盖三项并严格如实标出 B219-R08 硬拉起始口令冲突"
---

# 力量举三项标准口令与发令裁判参考

依据 2024 规则参考输出力量举三项（深蹲、卧推、硬拉）的标准口令序列与中央裁判唯一发令角色，严格拒绝地方口令变体，并如实保留硬拉起始口令在源文档中的未决冲突（L104 Start vs L225 No start command）。

## Prompt

当需要确认力量举三项的官方口令序列或发令者角色时，忠实援引源文：1) 深蹲：开始口令 'Squat'，结束口令仅限 'Rack'（2019 地方 Down 未获采纳）；2) 卧推：依次为 'Start'（臂全伸静止）→ 'Press'（杠铃胸前静止停顿）→ 'Rack'（完全锁定受控，禁用旧版 Down）；3) 硬拉：结束口令 'Down'；对于硬拉是否存在起始口令，源文档两处摘要存在未决冲突——L104（2024 Quick Reference）规定 Start signal 为 'Start'，而 L225（Q2 Artifact 2）规定 'No start command'。必须如实并列说明该 UNKNOWN/冲突边界，禁止擅自抹除其中之一。所有正式口令均仅由中央裁判发出，无变体，无早/晚发。

## Objective

提供准确的三项口令与唯一发令者参考，同时严格恪守硬拉起始口令的源文冲突边界

## Applicable Signals

需要确认某项比赛的标准起始/结束口令
需要明确由哪位裁判发令
需要复现三项比赛口令流程

## Contraindications

调用方要求做出具体试举的 Good/No Lift 胜负裁决时，转交裁判判罚/合议类技能

## Intervention Moves

定位查询涉及的举重项目（深蹲 / 卧推 / 硬拉）
依据现行 2024 规则说明唯一发令者为中央裁判且无口令变体
按深蹲 Squat→Rack、卧推 Start→Press→Rack、硬拉（标注 L104 Start vs L225 No start 冲突）→Down 作答

## Workflow Steps

定位查询涉及的举重项目（深蹲 / 卧推 / 硬拉）
依据现行 2024 规则说明唯一发令者为中央裁判且无口令变体
按深蹲 Squat→Rack、卧推 Start→Press→Rack、硬拉（标注 L104 Start vs L225 No start 冲突）→Down 作答

## Constraints

严禁无依据地把硬拉一刀切写成‘无起始口令’，必须同时保留 L104 与 L225 两处源文冲突记载（B219-R08）
口令仅由中央裁判按规定顺序发出，禁止 2019 深蹲 Down 与旧版卧推 Down
本技能仅做规则与口令依据参考，不替代具体试举有效性裁决

## Cautions

遇到版本摘要冲突时如实标记 UNKNOWN 冲突点并交由当前场次所附明确规则摘要决定，切忌静态偏听一侧

## Output Contract

对应项目由中央裁判发出的标准口令序列，以及遇到硬拉起始口令时的明确源文版本冲突标注。

## Example Therapist Responses

### Example 1

- Client/Input: 请分别说明深蹲、卧推与硬拉的标准口令序列及发令裁判角色。
- Therapist/Output: 全部口令仅由中央裁判发出且无变体：1) 深蹲：‘Squat’→‘Rack’（2019 地方‘Down’未采纳）；2) 卧推：‘Start’（伸直静止）→‘Press’（胸前停顿）→‘Rack’（锁定受控）；3) 硬拉：结束口令‘Down’，但起始口令在源文存在版本冲突（L104 Quick Reference 载明‘Start’，而 L225 Q2 摘要载明‘No start command’），属未决冲突边界，应按当前尝试所附具体摘要核定。
- Notes: 同时覆盖三项并严格如实标出 B219-R08 硬拉起始口令冲突

## Triggers

- 需要确认某项比赛的标准起始/结束口令
- 需要明确由哪位裁判发令
- 需要复现三项比赛口令流程

## Examples

### Example 1

Input:

  请分别说明深蹲、卧推与硬拉的标准口令序列及发令裁判角色。

Output:

  全部口令仅由中央裁判发出且无变体：1) 深蹲：‘Squat’→‘Rack’（2019 地方‘Down’未采纳）；2) 卧推：‘Start’（伸直静止）→‘Press’（胸前停顿）→‘Rack’（锁定受控）；3) 硬拉：结束口令‘Down’，但起始口令在源文存在版本冲突（L104 Quick Reference 载明‘Start’，而 L225 Q2 摘要载明‘No start command’），属未决冲突边界，应按当前尝试所附具体摘要核定。

Notes:

  同时覆盖三项并严格如实标出 B219-R08 硬拉起始口令冲突
