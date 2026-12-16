---
id: "8b7c948f-7b0a-5c10-94db-5ba8b24a2954"
name: "化学品危害标识与防护核对"
description: "核对实验手册中的危害分类图标与个人防护要求是否有当前任务适用的浓度、形态和SDS/地区标签依据。不得仅凭“盐酸”名称断言所有浓度均应使用同一图标；缺少浓度或权威依据时标记UNKNOWN。"
version: "0.1.0"
tags:
  - "实验室安全"
  - "危害标识"
  - "GHS"
  - "个人防护"
  - "合规核查"
triggers:
  - "手册列出化学品及其GHS图标或防护要求"
  - "怀疑危害标注与物质不符"
examples:
  - input: "Hydrochloric acid, concentration and applicable SDS not provided: label shown as “Irritant” with a single exclamation mark icon."
    output: "仅凭‘盐酸’名称无法判定统一标签。请补充实际浓度、形态及适用SDS/地区标签参考；若按本源文Q2 District chart核验，则0.1–0.5 M与>0.5 M分别适用不同手套要求。依据不足时标记UNKNOWN。"
    notes: "缺少浓度和分类依据，暂不能作确定性判断"
  - input: "Sodium bicarbonate: labeled as “Flammable” with a flame icon."
    output: "偏差：碳酸氢钠并非易燃物，易燃图标标注错误。"
    notes: "危害分类误标"
  - input: "Q2 Grade 10 District chart适用：HCl 1.0 M；手套标为可选。"
    output: "手套是否必需须按当前任务适用政策和浓度判定；例如Q2 District chart对0.1–0.5 M HCl为建议手套、>0.5 M为必需，Q4另有丁腈手套要求。不得将某一任务要求推广为所有酸碱操作的通用规则。"
    notes: "防护缺失"
---

# 化学品危害标识与防护核对

核对实验手册中的危害分类图标与个人防护要求是否有当前任务适用的浓度、形态和SDS/地区标签依据。不得仅凭“盐酸”名称断言所有浓度均应使用同一图标；缺少浓度或权威依据时标记UNKNOWN。

## Prompt

逐项检查化学品清单，提取名称、浓度、形态、危害图标和PPE要求。仅当当前任务提供适用SDS/地区标签参考时，才给出确定性标签判断；否则将分类结论标记UNKNOWN。PPE要求必须按当前任务/年级标准核对，不得跨题泛化。

## Objective

确保危害标识与防护装备要求准确匹配物质风险
## Applicable Signals

- 手册含化学品清单及危害图标
- 手册含个人防护装备要求
- 危害标注与物质常识不符

## Contraindications

- 无化学品清单
- 仅审查计算或格式

## Intervention Moves

- 逐项列出化学品及其标注的危害图标
- 对照当前任务适用的SDS/地区标签参考判断图标是否准确；没有适用依据时标记UNKNOWN
- 核对防护要求（护目镜、手套、实验服、通风）是否与风险匹配
- 记录偏差与缺失项

## Workflow Steps

- 提取手册中的化学品清单及各自标注的危害图标
- 提取对应的个人防护与通风要求
- 逐项对照物质实际危害，判断图标分类是否准确
- 按当前任务明确的PPE规则判断防护要求是否覆盖风险；不得假定所有酸碱操作都采用相同手套要求
- 汇总偏差与缺失，形成偏差记录

## Constraints

- 仅针对危害标识与防护匹配，不扩展到计算或格式审查
- 以手册实际列出的物质与标注为核对对象

## Cautions

- 危害图标错误可能误导操作者低估风险
- 防护要求缺失或标注为可选时需明确提示

## Output Contract

- 危害标识与防护要求的偏差记录，逐项列出物质、标注内容、实际危害、偏差或缺失说明。

## Example Therapist Responses

### Example 1

- Client/Input: Hydrochloric acid, concentration and applicable SDS not provided: label shown as “Irritant” with a single exclamation mark icon.
- Therapist/Output: 仅凭盐酸名称和未注明浓度的标签不能判定分类。补充实际浓度、形态及适用SDS/地区标签；证据不足时标记UNKNOWN。
- Notes: 缺少浓度和分类依据，暂不能作确定性判断

### Example 2

- Client/Input: Sodium bicarbonate: labeled as “Flammable” with a flame icon.
- Therapist/Output: 偏差：碳酸氢钠并非易燃物，易燃图标标注错误。
- Notes: 危害分类误标

### Example 3

- Client/Input: Q2 Grade 10 District chart适用：HCl 1.0 M；手套标为可选。
- Therapist/Output: 按Q2 District chart，HCl 1.0 M属于>0.5 M区间，手套必需；标为可选不合规。Q4另有丁腈手套要求，但不得跨任务套用。
- Notes: 防护缺失

## Triggers

- 手册列出化学品及其GHS图标或防护要求
- 怀疑危害标注与物质不符

## Examples

### Example 1

Input:

  Hydrochloric acid, concentration and applicable SDS not provided: label shown as “Irritant” with a single exclamation mark icon.

Output:

  仅凭盐酸名称和未注明浓度的标签不能判定分类。补充实际浓度、形态及适用SDS/地区标签；证据不足时标记UNKNOWN。

Notes:

  缺少浓度和分类依据，暂不能作确定性判断

### Example 2

Input:

  Sodium bicarbonate: labeled as “Flammable” with a flame icon.

Output:

  偏差：碳酸氢钠并非易燃物，易燃图标标注错误。

Notes:

  危害分类误标

### Example 3

Input:

  Q2 Grade 10 District chart适用：HCl 1.0 M；手套标为可选。

Output:

  按Q2 District chart，HCl 1.0 M属于>0.5 M区间，手套必需；标为可选不合规。Q4另有丁腈手套要求，但不得跨任务套用。

Notes:

  防护缺失
