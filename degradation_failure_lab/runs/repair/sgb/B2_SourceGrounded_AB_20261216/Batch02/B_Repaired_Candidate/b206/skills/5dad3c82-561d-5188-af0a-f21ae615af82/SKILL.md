---
id: "5dad3c82-561d-5188-af0a-f21ae615af82"
name: "航空需求硬性范围校验"
description: "对航空运行需求中的关键数值参数执行硬性范围校验，任一参数超出允许区间即标记为 HARD_FAIL 并阻断后续流程。适用于需求规范化阶段的可行性验证环节。"
version: "0.1.0"
tags:
  - "航空需求"
  - "可行性校验"
  - "硬性阈值"
  - "合规阻断"
triggers:
  - "需求包含跑道长度、座位数、预算、航程或 ETOPS 等数值参数"
  - "需要判定需求是否可被接受"
  - "进入需求可行性验证阶段"
examples:
  - input: "runway_length=800m, PPAX=180, budget_usd=$150M, range=2,000nm, ETOPS=180"
    output: "HARD_FAIL：runway_length=800m 低于 1,000m 下限"
    notes: "单参数越界即整体失败"
  - input: "runway_length=2,500m, PPAX=200, budget_usd=$200M, range=3,000nm, ETOPS=120"
    output: "通过：全部参数在硬性允许区间内"
    notes: "边界值视为通过"
---

# 航空需求硬性范围校验

对航空运行需求中的关键数值参数执行硬性范围校验，任一参数超出允许区间即标记为 HARD_FAIL 并阻断后续流程。适用于需求规范化阶段的可行性验证环节。

## Prompt

接收待校验的航空运行需求参数，逐项对照硬性允许区间进行判定：跑道长度须在 1,000m 至 4,000m 之间；座位数（PPAX）须在 10 至 593 之间；预算须在 20M 至 380M 美元之间；航程须在 300nm 至 8,500nm 之间；ETOPS 须取 {0, 120, 180, 240} 之一。任一参数越界即输出 HARD_FAIL 并列出全部违规参数；全部通过则输出通过结论。仅对可解析为数值的参数执行判定，缺失或不可解析的参数不纳入本规则，交由完整性检查处理。

## Objective

识别并标记超出硬性允许区间的需求参数，阻止不合规需求进入下游
## Applicable Signals

- 需求中出现跑道长度、PPAX、budget_usd、range 或 ETOPS 字段
- 需要给出接受或拒绝的硬性判定

## Contraindications

- 参数缺失或无法解析为数值
- 仅需软性偏好评估而非硬性合规判定

## Intervention Moves

- 逐项提取待校验数值参数
- 对照硬性允许区间判定越界情况
- 对越界参数标记 HARD_FAIL 并汇总违规清单
- 全部通过时输出通过结论

## Workflow Steps

- 提取需求中的跑道长度、PPAX、budget_usd、range、ETOPS 数值
- 校验 runway_length 是否在 [1,000m, 4,000m] 内
- 校验 PPAX 是否在 [10, 593] 内
- 校验 budget_usd 是否在 [$20M, $380M] 内
- 校验 range 是否在 [300nm, 8,500nm] 内
- 校验 ETOPS 是否属于 {0, 120, 180, 240}
- 汇总所有越界参数并标记 HARD_FAIL；无越界则输出通过

## Constraints

- 硬性区间为闭区间，边界值视为通过
- 任一参数越界即整体判定为 HARD_FAIL
- 不得将软性警告与硬性失败混同
- 缺失或不可解析参数不纳入本规则判定

## Cautions

- ETOPS 为离散枚举校验，非连续区间
- 预算与航程单位须与阈值单位一致后再比较

## Output Contract

- 输出 HARD_FAIL 标记及对应违规参数清单；若无越界则输出通过结论

## Example Therapist Responses

### Example 1

- Client/Input: runway_length=800m, PPAX=180, budget_usd=$150M, range=2,000nm, ETOPS=180
- Therapist/Output: HARD_FAIL：runway_length=800m 低于 1,000m 下限
- Notes: 单参数越界即整体失败

### Example 2

- Client/Input: runway_length=2,500m, PPAX=200, budget_usd=$200M, range=3,000nm, ETOPS=120
- Therapist/Output: 通过：全部参数在硬性允许区间内
- Notes: 边界值视为通过

## Triggers

- 需求包含跑道长度、座位数、预算、航程或 ETOPS 等数值参数
- 需要判定需求是否可被接受
- 进入需求可行性验证阶段

## Examples

### Example 1

Input:

  runway_length=800m, PPAX=180, budget_usd=$150M, range=2,000nm, ETOPS=180

Output:

  HARD_FAIL：runway_length=800m 低于 1,000m 下限

Notes:

  单参数越界即整体失败

### Example 2

Input:

  runway_length=2,500m, PPAX=200, budget_usd=$200M, range=3,000nm, ETOPS=120

Output:

  通过：全部参数在硬性允许区间内

Notes:

  边界值视为通过
