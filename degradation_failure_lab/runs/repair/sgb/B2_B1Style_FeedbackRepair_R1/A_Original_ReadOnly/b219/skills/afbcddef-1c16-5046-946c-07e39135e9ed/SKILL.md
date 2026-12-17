---
id: "afbcddef-1c16-5046-946c-07e39135e9ed"
name: "卧推裁判口令序列判定"
description: "按Start→Press→Rack的标准口令顺序裁定一次卧推试举：在完全伸展且静止后发'Start'，在胸部明显静止后发'Press'，在锁定并受控后发'Rack'，并据此给出试举结果。"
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
  - input: "卧推试举中，动作完全伸展且静止，随后胸部明显静止，最后锁定并受控。"
    output: "依次发'Start'、'Press'、'Rack'，判定为3–0 Good Lift。"
    notes: "口令时机与动作条件一一对应"
---

# 卧推裁判口令序列判定

按Start→Press→Rack的标准口令顺序裁定一次卧推试举：在完全伸展且静止后发'Start'，在胸部明显静止后发'Press'，在锁定并受控后发'Rack'，并据此给出试举结果。

## Prompt

对一次卧推试举按口令序列逐步裁定：
1. 确认动作已完全伸展且静止，再发'Start'。
2. 确认杠铃在胸部明显静止，再发'Press'。
3. 确认锁定并受控，再发'Rack'。
4. 依据上述口令执行情况给出试举判定结果。
仅依据可观察到的静止与锁定信息裁定；若关键观察信息缺失，应说明无法判定而非臆测。不得引用其他联合会的规则替代当前赛事标准，也不得依据被划掉或已更新的赛程/重量信息裁定。

## Objective

按标准口令序列完成一次卧推试举的裁判判定
## Applicable Signals

- 待裁定的卧推试举
- 可观察到完全伸展、胸部静止、锁定与受控等动作状态

## Contraindications

- 非卧推项目（如深蹲、硬拉）
- 缺少对动作静止与锁定的可观察信息

## Intervention Moves

- 完全伸展且静止后发'Start'
- 胸部明显静止后发'Press'
- 锁定并受控后发'Rack'
- 依据口令执行情况给出试举判定

## Workflow Steps

- 确认动作完全伸展且静止，发'Start'
- 确认杠铃在胸部明显静止，发'Press'
- 确认锁定并受控，发'Rack'
- 汇总口令执行情况并给出试举判定结果

## Constraints

- 口令必须按Start→Press→Rack顺序发出
- 每个口令须在对应动作条件满足后才发出
- 仅依据可观察信息裁定

## Cautions

- 不得引用其他联合会的规则替代当前赛事标准
- 不得依据被划掉或已更新的赛程/重量信息裁定

## Output Contract

- 按口令序列给出该次卧推试举的判定结果（如3–0 Good Lift）

## Example Therapist Responses

### Example 1

- Client/Input: 卧推试举中，动作完全伸展且静止，随后胸部明显静止，最后锁定并受控。
- Therapist/Output: 依次发'Start'、'Press'、'Rack'，判定为3–0 Good Lift。
- Notes: 口令时机与动作条件一一对应

## Triggers

- 需要裁定一次卧推试举
- 需要确认Start/Press/Rack口令的发出时机
- 需要依据口令序列给出卧推试举结果

## Examples

### Example 1

Input:

  卧推试举中，动作完全伸展且静止，随后胸部明显静止，最后锁定并受控。

Output:

  依次发'Start'、'Press'、'Rack'，判定为3–0 Good Lift。

Notes:

  口令时机与动作条件一一对应
