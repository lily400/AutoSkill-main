---
id: "80e3a042-3925-540c-b6c9-b86da0f736a4"
name: "软性范围违规标记"
description: "在航空需求可行性校验阶段，将超出常规运行范围但未违反硬性限制的参数标记为 SOFT_WARNING，保留需求可协商性并向客户提示风险。"
version: "0.1.0"
tags:
  - "航空需求"
  - "可行性校验"
  - "软性警告"
  - "阈值标记"
triggers:
  - "参数超出常规运行范围但未违反硬性限制"
  - "需要向客户提示风险同时保留需求"
  - "需求校验阶段需区分硬性违规与软性风险"
examples:
  - input: "field_elevation = 9,500ft"
    output: "SOFT_WARNING: field_elevation 超出常规范围（>9,000ft），需求保留待协商"
    notes: "极端标高属软性风险"
  - input: "turnaround = 20min"
    output: "SOFT_WARNING: turnaround 过短（<25min），需求保留待协商"
    notes: "非常激进的周转时间"
---

# 软性范围违规标记

在航空需求可行性校验阶段，将超出常规运行范围但未违反硬性限制的参数标记为 SOFT_WARNING，保留需求可协商性并向客户提示风险。

## Prompt

对需求中的每个参数执行软性阈值判定：机场标高 >9,000ft、环境温度 <-30°C 或 >45°C、周转时间 <25min、座椅间距 <28"、TPAX > PPAX。命中任一条件时，输出带 SOFT_WARNING 标签的警告条目，注明对应字段与触发值，不拒绝该需求。若参数违反硬性物理或法规限制，则不走本规则，交由硬性违规处理。

## Objective

将极端但非致命的参数标记为软性警告，保留需求可协商性
## Applicable Signals

- field_elevation > 9,000ft（极端标高）
- ambient_temp < -30°C 或 > 45°C（极端条件）
- turnaround < 25min（非常激进）
- seat pitch < 28"（乘客舒适度）
- TPAX > PPAX（数据不一致）

## Contraindications

- 参数违反硬性物理或法规限制
- 需要直接拒绝需求时

## Intervention Moves

- 逐字段比对软性阈值清单
- 命中条件时附加 SOFT_WARNING 标签并记录字段名与触发值
- 保留原需求，不执行拒绝

## Workflow Steps

- 读取需求各字段值
- 对照软性阈值清单逐项判定
- 对命中项生成 SOFT_WARNING 警告条目，注明字段与触发值
- 将警告清单并入校验输出，需求本身保留

## Constraints

- 仅标记警告，不得据此拒绝需求
- 硬性违规不适用本规则，须交由硬性违规处理逻辑

## Cautions

- TPAX > PPAX 属数据不一致，需提示核对而非直接判定不可行
- 软性警告应明确字段与阈值，便于客户协商调整

## Output Contract

- 带 SOFT_WARNING 标签及对应字段的警告清单

## Example Therapist Responses

### Example 1

- Client/Input: field_elevation = 9,500ft
- Therapist/Output: SOFT_WARNING: field_elevation 超出常规范围（>9,000ft），需求保留待协商
- Notes: 极端标高属软性风险

### Example 2

- Client/Input: turnaround = 20min
- Therapist/Output: SOFT_WARNING: turnaround 过短（<25min），需求保留待协商
- Notes: 非常激进的周转时间

## Triggers

- 参数超出常规运行范围但未违反硬性限制
- 需要向客户提示风险同时保留需求
- 需求校验阶段需区分硬性违规与软性风险

## Examples

### Example 1

Input:

  field_elevation = 9,500ft

Output:

  SOFT_WARNING: field_elevation 超出常规范围（>9,000ft），需求保留待协商

Notes:

  极端标高属软性风险

### Example 2

Input:

  turnaround = 20min

Output:

  SOFT_WARNING: turnaround 过短（<25min），需求保留待协商

Notes:

  非常激进的周转时间
