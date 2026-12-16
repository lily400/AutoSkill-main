---
id: "4734391f-8634-5b9d-b292-49b37f8229f7"
name: "航空需求参数必填与灵活值规范化"
description: "对航空运营需求参数执行必填/灵活值判定：标注为 REQUIRED 的参数必须给出具体值，不得填为 flexible；非必填且缺失的参数默认填 flexible。用于需求录入与规范化阶段，产出每个参数取值合规的规范化参数清单。"
version: "0.1.0"
tags:
  - "航空需求"
  - "参数校验"
  - "必填约束"
  - "默认值填充"
  - "需求规范化"
triggers:
  - "参数标注为 REQUIRED 但被填为 flexible"
  - "非必填参数缺失需要确定默认值"
  - "需求录入后需要统一参数取值格式"
examples:
  - input: "某参数标注 REQUIRED，客户填写 flexible"
    output: "标记为不合规：REQUIRED 参数不得为 flexible，需回问客户补充具体值"
    notes: "必填约束优先于灵活值"
  - input: "某非必填参数在输入中缺失"
    output: "默认填 flexible，纳入规范化参数清单"
    notes: "缺失非必填参数统一默认处理"
---

# 航空需求参数必填与灵活值规范化

对航空运营需求参数执行必填/灵活值判定：标注为 REQUIRED 的参数必须给出具体值，不得填为 flexible；非必填且缺失的参数默认填 flexible。用于需求录入与规范化阶段，产出每个参数取值合规的规范化参数清单。

## Prompt

逐个检查需求参数：若参数标注为 REQUIRED，则其取值必须是具体值，若为 flexible 或缺失则标记为不合规并要求补充具体值；若参数非必填且缺失，则默认填 flexible；若参数非必填且客户已明确无偏好，则保留 flexible。不要在此步骤判断业务可行性，只做取值规范。输出规范化参数清单，逐项标明参数名、是否必填、最终取值、以及是否需回问客户。

## Objective

确保每个需求参数取值符合必填约束并统一缺失值处理
## Applicable Signals

- 参数标注为 REQUIRED 但取值为 flexible
- 非必填参数在输入中缺失
- 客户对某维度明确表示无偏好或约束

## Contraindications

- 参数本身不属于需求 schema 定义范围
- 需要业务可行性判断而非取值规范

## Intervention Moves

- 识别参数是否标注 REQUIRED
- 对 REQUIRED 参数校验是否为具体值，若为 flexible 或缺失则标记不合规
- 对非必填缺失参数默认填 flexible
- 对客户明确无偏好的非必填参数保留 flexible
- 汇总规范化参数清单并标注需回问项

## Workflow Steps

- 读取需求参数及其必填标注
- 判断参数是否标注 REQUIRED
- REQUIRED 参数：若取值为具体值则通过；若为 flexible 或缺失则标记不合规，需补充具体值
- 非 REQUIRED 参数：若缺失则默认填 flexible；若客户明确无偏好则保留 flexible
- 输出规范化参数清单，逐项标注参数名、必填性、最终取值、是否需回问

## Constraints

- REQUIRED 参数不得取 flexible
- 非必填缺失参数默认值为 flexible
- 仅做取值规范，不做可行性判断

## Cautions

- 不要将 REQUIRED 参数的 flexible 视为有效取值而直接放行
- 不要对非必填参数擅自填入具体值，缺失时统一用 flexible

## Output Contract

- 每个参数均带有合规取值（具体值或 flexible）的规范化参数清单，并标注需回问客户的参数项

## Example Therapist Responses

### Example 1

- Client/Input: 某参数标注 REQUIRED，客户填写 flexible
- Therapist/Output: 标记为不合规：REQUIRED 参数不得为 flexible，需回问客户补充具体值
- Notes: 必填约束优先于灵活值

### Example 2

- Client/Input: 某非必填参数在输入中缺失
- Therapist/Output: 默认填 flexible，纳入规范化参数清单
- Notes: 缺失非必填参数统一默认处理

## Triggers

- 参数标注为 REQUIRED 但被填为 flexible
- 非必填参数缺失需要确定默认值
- 需求录入后需要统一参数取值格式

## Examples

### Example 1

Input:

  某参数标注 REQUIRED，客户填写 flexible

Output:

  标记为不合规：REQUIRED 参数不得为 flexible，需回问客户补充具体值

Notes:

  必填约束优先于灵活值

### Example 2

Input:

  某非必填参数在输入中缺失

Output:

  默认填 flexible，纳入规范化参数清单

Notes:

  缺失非必填参数统一默认处理
