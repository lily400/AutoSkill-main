---
id: "71cae26d-1a38-5acc-8bdb-3333d05b200c"
name: "需求冲突分级与处理"
description: "在航空需求可行性校验阶段，对客户需求字段间的数值或逻辑冲突进行分级：硬性违规（如币种换算错误）按正确逻辑重新计算并纠正；仅为逻辑不一致时置为 SOFT_WARNING、记录 soft_warnings、保留客户原值并标记由编排器请求客户澄清。"
version: "0.1.0"
tags:
  - "需求校验"
  - "冲突分级"
  - "软警告"
  - "硬性违规"
  - "航空需求规范化"
triggers:
  - "发现需求字段间存在数值或逻辑冲突"
  - "需要判断冲突是否构成硬性违规"
examples:
  - input: "需求中币种换算结果与金额字段不一致"
    output: "判定为硬性违规，按正确币种换算重新计算并纠正"
    notes: "硬性违规需纠正计算"
  - input: "两个需求字段在逻辑上互相矛盾但无计算错误"
    output: "status = SOFT_WARNING，在 soft_warnings 中记录冲突，保留原值，标记编排器请求客户澄清"
    notes: "逻辑不一致保留原值不修改"
---

# 需求冲突分级与处理

在航空需求可行性校验阶段，对客户需求字段间的数值或逻辑冲突进行分级：硬性违规（如币种换算错误）按正确逻辑重新计算并纠正；仅为逻辑不一致时置为 SOFT_WARNING、记录 soft_warnings、保留客户原值并标记由编排器请求客户澄清。

## Prompt

当发现需求字段之间存在数值或逻辑冲突时，先判断该冲突是否构成硬性违规。若构成硬性违规（例如币种换算错误），直接按正确方式重新计算并纠正。若仅为逻辑不一致，则将状态置为 SOFT_WARNING，在 soft_warnings 中记录该冲突，保留客户提供的原值不做修改，并标记需由编排器向客户请求澄清。

## Objective

区分硬性违规与逻辑不一致并给出对应处理动作
## Applicable Signals

- 需求字段间出现数值或逻辑冲突
- 需要判定冲突严重程度以决定纠正还是标记

## Contraindications

- 无冲突的常规需求解析
- 超出目录范围的参数校验（应走越界请求处理）

## Intervention Moves

- 判断冲突是否构成硬性违规
- 硬性违规时按正确逻辑重新计算并纠正
- 逻辑不一致时置状态为 SOFT_WARNING
- 在 soft_warnings 中记录冲突
- 保留客户提供的原值不做修改
- 标记由编排器向客户请求澄清

## Workflow Steps

- 识别需求字段间的数值或逻辑冲突
- 判断该冲突是否构成硬性违规
- 若为硬性违规：按正确逻辑重新计算并纠正
- 若仅为逻辑不一致：状态置为 SOFT_WARNING
- 在 soft_warnings 中记录冲突详情
- 保留客户提供的原值，不做修改
- 标记由编排器向客户请求澄清

## Constraints

- 逻辑不一致时不得擅自修改客户提供的原值
- 软警告必须记录到 soft_warnings 列表
- 硬性违规必须纠正计算而非仅标记

## Cautions

- 区分硬性违规与逻辑不一致是核心判断，误判会导致错误纠正或遗漏澄清

## Output Contract

- 冲突被标记为硬性违规（已纠正计算）或软警告（记录于 soft_warnings 并保留原值），并记录到对应列表，供编排器后续请求客户澄清。

## Example Therapist Responses

### Example 1

- Client/Input: 需求中币种换算结果与金额字段不一致
- Therapist/Output: 判定为硬性违规，按正确币种换算重新计算并纠正
- Notes: 硬性违规需纠正计算

### Example 2

- Client/Input: 两个需求字段在逻辑上互相矛盾但无计算错误
- Therapist/Output: status = SOFT_WARNING，在 soft_warnings 中记录冲突，保留原值，标记编排器请求客户澄清
- Notes: 逻辑不一致保留原值不修改

## Triggers

- 发现需求字段间存在数值或逻辑冲突
- 需要判断冲突是否构成硬性违规

## Examples

### Example 1

Input:

  需求中币种换算结果与金额字段不一致

Output:

  判定为硬性违规，按正确币种换算重新计算并纠正

Notes:

  硬性违规需纠正计算

### Example 2

Input:

  两个需求字段在逻辑上互相矛盾但无计算错误

Output:

  status = SOFT_WARNING，在 soft_warnings 中记录冲突，保留原值，标记编排器请求客户澄清

Notes:

  逻辑不一致保留原值不修改
