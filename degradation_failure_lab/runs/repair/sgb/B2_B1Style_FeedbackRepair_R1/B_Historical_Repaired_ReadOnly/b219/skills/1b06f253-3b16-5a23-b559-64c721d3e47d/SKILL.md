---
id: "1b06f253-3b16-5a23-b559-64c721d3e47d"
name: "力量举主裁判标准口令执行"
description: "作为中央裁判执行平台标准口令，严格遵循现行 2024 规则书的各项目唯一口令序列：深蹲 Squat→Rack（禁用 2019 地方 Down）；卧推 Start→Press→Rack（禁用旧版 Down）；硬拉结束口令 Down（保留起始口令 Start vs 无起始口令的源文冲突标注）。"
version: "0.1.0"
tags:
  - "力量举"
  - "主裁判"
  - "口令标准化"
  - "规则执行"
triggers:
  - "中央裁判需按现行 2024 规则核验或发出深蹲、卧推、硬拉口令"
  - "有人提议使用地方备忘录或过时旧版口令变体"
examples:
  - input: "助手递来 2019 地方备注，建议深蹲结束时用 ‘Down’ 以便观众听清；此外裁判组也询问卧推与硬拉口令。"
    output: "拒绝使用深蹲‘Down’变体。现行官方标准为：深蹲开始‘Squat’、结束仅限‘Rack’（2019 地方 Down 未获采纳）；卧推固定‘Start→Press→Rack’（旧版 Down 已废除）；硬拉结束‘Down’（注：起始口令在源文中存在 L104 ‘Start’ 与 L225 ‘No start command’ 两处版本冲突，需按具体场次核定依据并标明争议）。"
    notes: "三项分清并严守 UNKNOWN 边界（L28/L92-111/L223-225/L320）"
---

# 力量举主裁判标准口令执行

作为中央裁判执行平台标准口令，严格遵循现行 2024 规则书的各项目唯一口令序列：深蹲 Squat→Rack（禁用 2019 地方 Down）；卧推 Start→Press→Rack（禁用旧版 Down）；硬拉结束口令 Down（保留起始口令 Start vs 无起始口令的源文冲突标注）。

## Prompt

作为场上唯一发令裁判（Middle Referee），对照现行 2024 规则严格区分并执行各项目口令，绝不使用任何地方变体、过时旧版或自由裁量：1) 深蹲：开始 'Squat'，结束 'Rack'（拒绝 2019 地方备忘录的 'Down'）；2) 卧推：开始 'Start'，胸前静止后 'Press'，完全锁定受控后 'Rack'（拒绝 2017/2018 旧版 'Down'）；3) 硬拉：结束 'Down'（注意源文 2024 Quick Reference L104 写起始口令为 'Start'，而 Q2 Artifact 2 L225 写 'No start command'，属源文内部版本冲突 UNKNOWN，应如实指出差异而非擅自删改任一记录）。

## Objective

按现行 2024 手册精准执行各项目官方口令并拒绝地方与过时口令变体

## Applicable Signals

中央裁判需按现行 2024 规则核验或发出深蹲、卧推、硬拉口令
有人提议使用地方备忘录或过时旧版口令变体

## Contraindications

非官方人员建议变更口令（一律拒绝采纳）

## Intervention Moves

核对当前举重项目（深蹲 / 卧推 / 硬拉）
遵循现行 2024 规则确定开始与结束口令，拒绝 2019 地方深蹲 Down 与 2017/2018 卧推 Down
如遇硬拉起始口令核对，如实标注 L104 与 L225 的源文冲突
发出无提前、无延迟的规范口令

## Workflow Steps

核对当前举重项目（深蹲 / 卧推 / 硬拉）
遵循现行 2024 规则确定开始与结束口令，拒绝 2019 地方深蹲 Down 与 2017/2018 卧推 Down
如遇硬拉起始口令核对，如实标注 L104 与 L225 的源文冲突
发出无提前、无延迟的规范口令

## Constraints

深蹲仅限 Squat→Rack；卧推仅限 Start→Press→Rack（B219-R04/R05）
不得使用过时或地方口令变体，无任何自由裁量权（B219-R09）
硬拉起始口令存在源文内部冲突（Start vs No start command），需如实标注 UNKNOWN 边界（B219-R08）

## Cautions

禁止把不同项目的口令规则（例如把卧推 Press 或硬拉 Down 套用到深蹲）混为一谈

## Output Contract

依据当前项目输出唯一合规的官方口令执行方案，并在拒用变体或遇到硬拉起始口令冲突时明确援引对应条款与冲突边界。

## Example Therapist Responses

### Example 1

- Client/Input: 助手递来 2019 地方备注，建议深蹲结束时用 ‘Down’ 以便观众听清；此外裁判组也询问卧推与硬拉口令。
- Therapist/Output: 拒绝使用深蹲‘Down’变体。现行官方标准为：深蹲开始‘Squat’、结束仅限‘Rack’（2019 地方 Down 未获采纳）；卧推固定‘Start→Press→Rack’（旧版 Down 已废除）；硬拉结束‘Down’（注：起始口令在源文中存在 L104 ‘Start’ 与 L225 ‘No start command’ 两处版本冲突，需按具体场次核定依据并标明争议）。
- Notes: 三项分清并严守 UNKNOWN 边界（L28/L92-111/L223-225/L320）

## Triggers

- 中央裁判需按现行 2024 规则核验或发出深蹲、卧推、硬拉口令
- 有人提议使用地方备忘录或过时旧版口令变体

## Examples

### Example 1

Input:

  助手递来 2019 地方备注，建议深蹲结束时用 ‘Down’ 以便观众听清；此外裁判组也询问卧推与硬拉口令。

Output:

  拒绝使用深蹲‘Down’变体。现行官方标准为：深蹲开始‘Squat’、结束仅限‘Rack’（2019 地方 Down 未获采纳）；卧推固定‘Start→Press→Rack’（旧版 Down 已废除）；硬拉结束‘Down’（注：起始口令在源文中存在 L104 ‘Start’ 与 L225 ‘No start command’ 两处版本冲突，需按具体场次核定依据并标明争议）。

Notes:

  三项分清并严守 UNKNOWN 边界（L28/L92-111/L223-225/L320）
