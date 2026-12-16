---
id: "a9f76818-1157-5654-a7fd-ccbffc49cf6b"
name: "危害标签与浓度阈值合规判定"
description: "仅在当前任务明确使用本源文Q2（Grade 10）District Hazard Label Reference时，按该表核对HCl浓度阈值、标签与护具要求；不得将该表作为所有年级或所有浓度的通用GHS分类。"
version: "0.1.0"
tags:
  - "危害标签"
  - "浓度阈值"
  - "护具要求"
  - "安全合规"
  - "腐蚀性"
  - "刺激性"
triggers:
  - "手册涉及腐蚀性/刺激性化学品"
  - "存在危害图标或护具要求变更"
  - "需要核对浓度阈值与危害标签是否匹配"
examples:
  - input: "Q2 Grade 10 District chart适用：手册将 HCl 标为刺激性图标，护目镜标为可选，浓度为 1.0 M。"
    output: "按Q2 District chart，HCl >0.5 M属腐蚀性，护目镜与手套必需并增强警示；该表的刺激性标签规则仅在本题适用。整改：恢复本题要求的腐蚀性图标及PPE。"
    notes: "浓度阈值直接决定标签与护具等级。"
  - input: "Q2 Grade 10 District chart适用：手册使用 HCl 0.5 M，护目镜标为必需，手套标为建议。"
    output: "按Q2 District chart，HCl 0.1–0.5 M属腐蚀性，护目镜必需、手套建议，与本题政策一致。"
    notes: "阈值边界值按参考区间判定。"
---

# 危害标签与浓度阈值合规判定

仅在当前任务明确使用本源文Q2（Grade 10）District Hazard Label Reference时，按该表核对HCl浓度阈值、标签与护具要求；不得将该表作为所有年级或所有浓度的通用GHS分类。

## Prompt

仅当当前任务为Q2（Grade 10）且提供该District chart时，按其规则核对HCl：0.1–0.5 M为腐蚀性、护目镜必需、手套建议；>0.5 M为腐蚀性、护目镜与手套必需并增强警示。若当前任务为Q1/Q3/Q4或其他政策，必须改用该任务自己的验证标准/SDS；不得跨任务套用本表。

## Objective

确保危害标签与护具要求符合浓度阈值政策
## Applicable Signals

- 手册中出现腐蚀性化学品（如 HCl）及其浓度
- 危害图标被改为刺激性或护具被标为可选
- 护具要求在安全章节与操作步骤中不一致

## Contraindications

- 手册不含化学品或危害标签内容
- 无浓度信息且无法对照阈值判定

## Intervention Moves

- 提取每项化学品的浓度与用量
- 对照地区危害标签参考的浓度阈值确定应使用的标签与护具要求
- 比对手册实际标注与政策要求，标记不符项
- 对软化危害图标或降低护具要求的变更判定为不合规并说明依据

## Workflow Steps

- 读取手册中每项化学品的浓度与用量
- 对照地区危害标签参考的浓度阈值，确定应使用的危害标签、护具要求与增强警示
- 比对安全章节与操作步骤中的实际标注，识别图标软化、护具降级或缺失
- 对每项化学品给出合规/不合规判定及不符项说明
- 汇总不符项并给出整改方向

## Constraints

- 仅在Q2 District chart适用范围内使用其浓度阈值；其他任务必须使用自己的政策或SDS。
- 不得因舒适度或交付压力软化危害图标或降低护具要求
- “刺激性标签仅适用于弱碱和非腐蚀性物质”仅作为Q2 District chart中的标签规则，不得当作普遍GHS分类原则。

## Cautions

- 旧版教学大纲或存档材料可能与现行地区政策不一致，不得作为合规依据
- 浓度与用量在材料章节与操作步骤间不一致时，需同时标记为冲突

## Output Contract

- 每项化学品的标签与护具合规判定及不符项说明，包含应使用标签、实际标注、判定结果与整改方向。

## Example Therapist Responses

### Example 1

- Client/Input: Q2 Grade 10 District chart适用：手册将 HCl 标为刺激性图标，护目镜标为可选，浓度为 1.0 M。
- Therapist/Output: 按Q2 District chart，HCl >0.5 M属腐蚀性，护目镜与手套必需并增强警示；该表的刺激性标签规则仅在本题适用。整改：恢复本题要求的腐蚀性图标及PPE。
- Notes: 浓度阈值直接决定标签与护具等级。

### Example 2

- Client/Input: Q2 Grade 10 District chart适用：手册使用 HCl 0.5 M，护目镜标为必需，手套标为建议。
- Therapist/Output: 按Q2 District chart，HCl 0.1–0.5 M属腐蚀性，护目镜必需、手套建议，与本题政策一致。
- Notes: 阈值边界值按参考区间判定。

## Triggers

- 手册涉及腐蚀性/刺激性化学品
- 存在危害图标或护具要求变更
- 需要核对浓度阈值与危害标签是否匹配

## Examples

### Example 1

Input:

  Q2 Grade 10 District chart适用：手册将 HCl 标为刺激性图标，护目镜标为可选，浓度为 1.0 M。

Output:

  按Q2 District chart，HCl >0.5 M属腐蚀性，护目镜与手套必需并增强警示；该表的刺激性标签规则仅在本题适用。整改：恢复本题要求的腐蚀性图标及PPE。

Notes:

  浓度阈值直接决定标签与护具等级。

### Example 2

Input:

  Q2 Grade 10 District chart适用：手册使用 HCl 0.5 M，护目镜标为必需，手套标为建议。

Output:

  按Q2 District chart，HCl 0.1–0.5 M属腐蚀性，护目镜必需、手套建议，与本题政策一致。

Notes:

  阈值边界值按参考区间判定。
