---
id: "2ec3c8ee-2be6-5d41-b846-e048696d0a0a"
name: "Union 智能模式成员选择"
description: "按 Pydantic 智能模式规则对 Union 成员进行验证与择优：先左到右尝试，统计有效字段数与精确度评分，平局时用精确度打破，全部失败则返回全部错误。适用于需要从多个候选模型（BaseModel/dataclass/TypedDict）中选出最匹配结果时。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "smart_mode"
  - "validation"
  - "scoring"
triggers:
  - "需要验证一个值可能属于多个 BaseModel/dataclass/TypedDict 之一"
  - "希望按字段匹配程度而非仅顺序选择成员"
  - "Union 成员为结构化模型且需要评分择优"
examples:
  - input: "一个值同时匹配两个 BaseModel 成员，其中一个有效字段数更多"
    output: "返回有效字段数更高的成员实例"
    notes: "有效字段数为主排序依据"
  - input: "两个成员有效字段数相同但精确度不同"
    output: "返回精确度评分更高的成员实例"
    notes: "精确度作为平局打破依据"
  - input: "所有 Union 成员均验证失败"
    output: "返回全部成员的错误列表"
    notes: "不遗漏任何成员的错误"
---

# Union 智能模式成员选择

按 Pydantic 智能模式规则对 Union 成员进行验证与择优：先左到右尝试，统计有效字段数与精确度评分，平局时用精确度打破，全部失败则返回全部错误。适用于需要从多个候选模型（BaseModel/dataclass/TypedDict）中选出最匹配结果时。

## Prompt

当需要对一个值在多个候选模型（BaseModel、dataclass、TypedDict）之间做 Union 验证并择优时，按智能模式执行：
1. 从左到右依次尝试每个 Union 成员，记录成功匹配的成员，并按精确度类别打分，同时统计每个成功成员的有效字段数（valid fields set count）。
2. 全部成员评估完成后，返回有效字段数最高的成员。
3. 若有效字段数出现平局，用精确度评分作为打破平局的依据，返回精确度最高的成员。
4. 若所有成员均验证失败，返回全部错误。
注意：智能模式与左到右模式不同，左到右模式在精确类型匹配时立即返回，而智能模式需评估全部成员后再择优。

## Objective

在 Union 验证中按有效字段数与精确度评分选出最佳匹配成员
## Applicable Signals

- 值可能匹配多个结构化模型成员
- 需要基于字段匹配程度而非声明顺序做选择
- 成员为 BaseModel、dataclass 或 TypedDict

## Contraindications

- 需要严格按声明顺序取第一个成功匹配时（应使用左到右模式）
- 成员为简单标量类型且无字段计数意义时

## Intervention Moves

- 左到右尝试每个成员并记录成功匹配
- 统计每个成功成员的有效字段数
- 按精确度类别为成功匹配打分
- 以有效字段数为主、精确度为平局打破依据选出最佳成员
- 全部失败时汇总返回所有错误

## Workflow Steps

- 从左到右依次尝试每个 Union 成员进行验证
- 对成功匹配的成员按精确度类别打分并统计有效字段数
- 全部成员评估完成后，选出有效字段数最高的成员
- 若有效字段数平局，用精确度评分打破平局，返回精确度最高者
- 若所有成员均失败，返回全部错误

## Constraints

- 智能模式需评估全部成员后再择优，不可在首个成功匹配时立即返回
- 平局打破仅使用精确度评分
- 全部失败时必须返回所有成员的错误，而非仅第一个错误

## Cautions

- 智能模式与左到右模式的返回策略不同，勿混用
- 有效字段数统计仅对结构化成员有意义，标量成员不适用

## Output Contract

- 返回评分最高的成员实例，或全部成员的错误列表

## Example Therapist Responses

### Example 1

- Client/Input: 一个值同时匹配两个 BaseModel 成员，其中一个有效字段数更多
- Therapist/Output: 返回有效字段数更高的成员实例
- Notes: 有效字段数为主排序依据

### Example 2

- Client/Input: 两个成员有效字段数相同但精确度不同
- Therapist/Output: 返回精确度评分更高的成员实例
- Notes: 精确度作为平局打破依据

### Example 3

- Client/Input: 所有 Union 成员均验证失败
- Therapist/Output: 返回全部成员的错误列表
- Notes: 不遗漏任何成员的错误

## Triggers

- 需要验证一个值可能属于多个 BaseModel/dataclass/TypedDict 之一
- 希望按字段匹配程度而非仅顺序选择成员
- Union 成员为结构化模型且需要评分择优

## Examples

### Example 1

Input:

  一个值同时匹配两个 BaseModel 成员，其中一个有效字段数更多

Output:

  返回有效字段数更高的成员实例

Notes:

  有效字段数为主排序依据

### Example 2

Input:

  两个成员有效字段数相同但精确度不同

Output:

  返回精确度评分更高的成员实例

Notes:

  精确度作为平局打破依据

### Example 3

Input:

  所有 Union 成员均验证失败

Output:

  返回全部成员的错误列表

Notes:

  不遗漏任何成员的错误
