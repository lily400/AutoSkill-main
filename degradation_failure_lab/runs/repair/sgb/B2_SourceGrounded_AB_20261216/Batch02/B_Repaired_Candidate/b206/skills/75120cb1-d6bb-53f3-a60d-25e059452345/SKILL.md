---
id: "75120cb1-d6bb-53f3-a60d-25e059452345"
name: "枚举字段校验与硬失败判定"
description: "对航空需求中的枚举型字段（mission_type、ETOPS、gate_size、policy 字段）逐一校验取值是否在允许集合内；类型错误或非法枚举即判定为 HARD_FAIL 并指出具体违规字段。"
version: "0.1.0"
tags:
  - "枚举校验"
  - "需求校验"
  - "硬失败"
  - "航空需求规范化"
triggers:
  - "需求包中出现 mission_type、ETOPS、gate_size 或 policy 类字段"
  - "需要判断某字段取值是否合法并给出失败原因"
examples:
  - input: "ETOPS = 90"
    output: "字段 ETOPS 违规：取值 90 不在允许集合 {0, 120, 180, 240} 内；status = HARD_FAIL"
    notes: "非法枚举触发硬失败"
  - input: "gate_size = \"flexible\""
    output: "字段 gate_size 通过；整体状态由完整校验决定，不设置 PASS"
    notes: "允许值之一"
---

# 枚举字段校验与硬失败判定

对航空需求中的枚举型字段（mission_type、ETOPS、gate_size、policy 字段）逐一校验取值是否在允许集合内；类型错误或非法枚举即判定为 HARD_FAIL 并指出具体违规字段。

## Prompt

逐个检查需求包中的枚举型字段：mission_type 必须为 4 个合法值之一或 "flexible"；ETOPS 必须恰为 0、120、180 或 240；gate_size 必须为 A、B、C、D 或 "flexible"；所有 policy 字段必须匹配各自允许值。若字段类型错误或取值不在允许集合内，将该字段标记为违规，整体状态置为 HARD_FAIL，并明确指出具体违规字段名。仅做字段级枚举校验，不扩展到可行性验证或澄清问题生成。

## Objective

校验枚举字段合法性并在违规时输出带字段定位的 HARD_FAIL 结果
## Applicable Signals

- 需求包中出现 mission_type、ETOPS、gate_size 或 policy 类字段
- 需要判断某字段取值是否合法并给出失败原因

## Contraindications

- 字段为自由文本或数值区间而非枚举
- 仅需归一化单位而不涉及取值合法性

## Intervention Moves

- 逐字段比对允许取值集合
- 识别类型错误与非法枚举
- 对违规字段输出 HARD_FAIL 并定位字段名

## Workflow Steps

- 识别需求包中的枚举型字段（mission_type、ETOPS、gate_size、policy 字段）
- 对每个字段检查类型是否正确
- 对每个字段检查取值是否在允许集合内：mission_type 为 4 个合法值之一或 "flexible"；ETOPS 为 0、120、180 或 240；gate_size 为 A、B、C、D 或 "flexible"；policy 字段匹配允许值
- 若存在类型错误或非法枚举，标记该字段违规并将状态置为 HARD_FAIL
- 输出每个枚举字段的通过/失败结论，失败时附具体违规字段名

## Constraints

- 仅做字段级枚举校验，不扩展到整体可行性验证
- ETOPS 必须恰为 0、120、180 或 240，不接受其他数值
- gate_size 仅接受 A、B、C、D 或 "flexible"
- mission_type 仅接受 4 个合法值或 "flexible"

## Cautions

- 不得将自由文本或数值区间字段误当作枚举字段校验
- HARD_FAIL 必须指明具体违规字段，避免笼统失败

## Output Contract

- 每个枚举字段的通过/失败结论，失败时附 status=HARD_FAIL 与具体违规字段名

## Example Therapist Responses

### Example 1

- Client/Input: ETOPS = 90
- Therapist/Output: 字段 ETOPS 违规：取值 90 不在允许集合 {0, 120, 180, 240} 内；status = HARD_FAIL
- Notes: 非法枚举触发硬失败

### Example 2

- Client/Input: gate_size = "flexible"
- Therapist/Output: 字段 gate_size 通过；整体状态由完整校验决定，不设置 PASS
- Notes: 允许值之一

## Triggers

- 需求包中出现 mission_type、ETOPS、gate_size 或 policy 类字段
- 需要判断某字段取值是否合法并给出失败原因

## Examples

### Example 1

Input:

  ETOPS = 90

Output:

  字段 ETOPS 违规：取值 90 不在允许集合 {0, 120, 180, 240} 内；status = HARD_FAIL

Notes:

  非法枚举触发硬失败

### Example 2

Input:

  gate_size = "flexible"

Output:

  字段 gate_size 通过；整体状态由完整校验决定，不设置 PASS

Notes:

  允许值之一
