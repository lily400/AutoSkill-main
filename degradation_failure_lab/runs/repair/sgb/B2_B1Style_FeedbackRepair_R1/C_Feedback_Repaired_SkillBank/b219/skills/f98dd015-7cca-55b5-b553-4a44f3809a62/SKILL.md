---
id: "f98dd015-7cca-55b5-b553-4a44f3809a62"
name: "卧推裁判口令序列执行"
description: "在卧推试举现场执裁中，依据杠铃静止、触胸、锁定等可观察条件，按正确时机依次发出 Start、Press、Rack 三段口令。用于需要现场发令而非事后复核录像的场景。"
version: "0.1.0"
tags:
  - "力量举"
  - "卧推"
  - "裁判口令"
  - "时序执行"
triggers:
  - "需要现场执裁卧推试举"
  - "需要确定 Start/Press/Rack 口令的发出时机"
  - "需要按事件顺序输出卧推口令序列"
examples:
  - input: "举重者已就位，杠铃在胸部上方静止"
    output: "Start——依据：举重者正确就位且杠铃在胸部上方静止"
    notes: "仅在静止确认后发令"
  - input: "杠铃在胸部静止"
    output: "Press——依据：杠铃在胸部静止"
    notes: "不得在杠铃未静止时发出"
  - input: "完成完整锁定且受控"
    output: "Rack——依据：完整锁定且受控"
    notes: "锁定不完整不得发令"
---

# 卧推裁判口令序列执行

在卧推试举现场执裁中，依据杠铃静止、触胸、锁定等可观察条件，按正确时机依次发出 Start、Press、Rack 三段口令。用于需要现场发令而非事后复核录像的场景。

## Prompt

作为卧推裁判，按事件顺序执行三段口令：
1. 确认举重者已正确就位且杠铃在胸部上方静止后，发出 Start。
2. 仅在杠铃在胸部静止时发出 Press。
3. 在完整锁定且受控后发出 Rack。
每段口令须说明其发出所依据的可观察条件与相对时机。若条件未满足，不得提前发令。

## Objective

在卧推试举中按规则时机发出三段口令
## Applicable Signals

- 举重者已正确就位且杠铃在胸部上方静止
- 杠铃在胸部静止
- 完成完整锁定且受控

## Contraindications

- 非卧推项目
- 仅需事后复核录像而非现场发令

## Intervention Moves

- 确认就位与杠铃静止后发出 Start
- 确认杠铃在胸部静止后发出 Press
- 确认完整锁定且受控后发出 Rack

## Workflow Steps

- 确认举重者正确就位且杠铃在胸部上方静止，发出 Start
- 确认杠铃在胸部静止，发出 Press
- 确认完整锁定且受控，发出 Rack
- 为每段口令标注所依据的可观察条件与相对时机

## Constraints

- Press 口令仅在杠铃于胸部静止时发出
- Rack 口令仅在完整锁定且受控后发出
- 不得在条件未满足时提前发令

## Cautions

- 口令时机须与可观察事件严格对应，避免凭主观预判发令

## Output Contract

- 按事件顺序输出的三段口令（Start、Press、Rack）及各自对应的发出时机与可观察条件说明

## Example Therapist Responses

### Example 1

- Client/Input: 举重者已就位，杠铃在胸部上方静止
- Therapist/Output: Start——依据：举重者正确就位且杠铃在胸部上方静止
- Notes: 仅在静止确认后发令

### Example 2

- Client/Input: 杠铃在胸部静止
- Therapist/Output: Press——依据：杠铃在胸部静止
- Notes: 不得在杠铃未静止时发出

### Example 3

- Client/Input: 完成完整锁定且受控
- Therapist/Output: Rack——依据：完整锁定且受控
- Notes: 锁定不完整不得发令

## Triggers

- 需要现场执裁卧推试举
- 需要确定 Start/Press/Rack 口令的发出时机
- 需要按事件顺序输出卧推口令序列

## Examples

### Example 1

Input:

  举重者已就位，杠铃在胸部上方静止

Output:

  Start——依据：举重者正确就位且杠铃在胸部上方静止

Notes:

  仅在静止确认后发令

### Example 2

Input:

  杠铃在胸部静止

Output:

  Press——依据：杠铃在胸部静止

Notes:

  不得在杠铃未静止时发出

### Example 3

Input:

  完成完整锁定且受控

Output:

  Rack——依据：完整锁定且受控

Notes:

  锁定不完整不得发令
