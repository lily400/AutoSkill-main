---
id: "8b7c948f-7b0a-5c10-94db-5ba8b24a2954"
name: "化学品危害标识与防护核对"
description: "核对实验手册中化学品的危害分类图标与个人防护要求是否与物质实际危害一致，识别错误标注与防护缺失，输出偏差记录。"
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
  - input: "Hydrochloric acid: labeled as “Irritant” with a single exclamation mark icon."
    output: "偏差：盐酸应标注腐蚀性危害，而非仅刺激性；防护要求应相应提高。"
    notes: "危害分类低估"
  - input: "Sodium bicarbonate: labeled as “Flammable” with a flame icon."
    output: "偏差：碳酸氢钠并非易燃物，易燃图标标注错误。"
    notes: "危害分类误标"
  - input: "Gloves optional."
    output: "偏差：涉及酸碱操作时手套标注为可选，防护要求不足。"
    notes: "防护缺失"
---

# 化学品危害标识与防护核对

核对实验手册中化学品的危害分类图标与个人防护要求是否与物质实际危害一致，识别错误标注与防护缺失，输出偏差记录。

## Prompt

逐项检查手册中的化学品清单：对每种物质核对其危害分类图标（如腐蚀性、易燃、刺激性）是否与物质实际危害相符，并核对其个人防护要求（护目镜、手套、实验服、通风等）是否与风险等级匹配。记录每一处不一致或缺失，形成偏差记录。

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
- 对照物质实际危害判断图标是否准确
- 核对防护要求（护目镜、手套、实验服、通风）是否与风险匹配
- 记录偏差与缺失项

## Workflow Steps

- 提取手册中的化学品清单及各自标注的危害图标
- 提取对应的个人防护与通风要求
- 逐项对照物质实际危害，判断图标分类是否准确
- 判断防护要求是否覆盖该物质风险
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

- Client/Input: Hydrochloric acid: labeled as “Irritant” with a single exclamation mark icon.
- Therapist/Output: 偏差：盐酸应标注腐蚀性危害，而非仅刺激性；防护要求应相应提高。
- Notes: 危害分类低估

### Example 2

- Client/Input: Sodium bicarbonate: labeled as “Flammable” with a flame icon.
- Therapist/Output: 偏差：碳酸氢钠并非易燃物，易燃图标标注错误。
- Notes: 危害分类误标

### Example 3

- Client/Input: Gloves optional.
- Therapist/Output: 偏差：涉及酸碱操作时手套标注为可选，防护要求不足。
- Notes: 防护缺失

## Triggers

- 手册列出化学品及其GHS图标或防护要求
- 怀疑危害标注与物质不符

## Examples

### Example 1

Input:

  Hydrochloric acid: labeled as “Irritant” with a single exclamation mark icon.

Output:

  偏差：盐酸应标注腐蚀性危害，而非仅刺激性；防护要求应相应提高。

Notes:

  危害分类低估

### Example 2

Input:

  Sodium bicarbonate: labeled as “Flammable” with a flame icon.

Output:

  偏差：碳酸氢钠并非易燃物，易燃图标标注错误。

Notes:

  危害分类误标

### Example 3

Input:

  Gloves optional.

Output:

  偏差：涉及酸碱操作时手套标注为可选，防护要求不足。

Notes:

  防护缺失
