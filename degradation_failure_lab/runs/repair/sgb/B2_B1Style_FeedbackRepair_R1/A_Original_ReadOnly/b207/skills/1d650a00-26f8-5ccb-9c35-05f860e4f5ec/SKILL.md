---
id: "1d650a00-26f8-5ccb-9c35-05f860e4f5ec"
name: "年龄不合规告警应用规则"
description: "在排程前核对墙体累计年龄，对达到或超过不合规阈值的墙体应用 AGE_NONCOMPLIANCE_ALERT 标记并将其排除出排程，以修正后的实际年龄为准而非主表错误行。"
version: "0.1.0"
tags:
  - "攀岩墙排程"
  - "合规告警"
  - "阈值规则"
  - "排程排除"
triggers:
  - "墙体年龄达到或超过不合规阈值"
  - "附录修正显示实际年龄高于主表"
  - "警报摘要标记某墙体不合规"
examples:
  - input: "主表显示某墙体年龄 38 天，附录修正实际累计年龄为 44 天并指示立即应用告警"
    output: "对该墙体应用 AGE_NONCOMPLIANCE_ALERT，标记为不合规并排除出排程"
    notes: "以附录修正的实际年龄为准，不采用主表错误行"
---

# 年龄不合规告警应用规则

在排程前核对墙体累计年龄，对达到或超过不合规阈值的墙体应用 AGE_NONCOMPLIANCE_ALERT 标记并将其排除出排程，以修正后的实际年龄为准而非主表错误行。

## Prompt

在排程前核对墙体年龄数据。若某墙体累计年龄达到或超过不合规阈值，或附录修正/警报摘要显示其实际年龄高于主表，则立即对该墙体应用 AGE_NONCOMPLIANCE_ALERT 标记，并将其从排程候选中排除。以修正后的实际年龄为准，不采用主表错误行或初步未确认数据。输出带告警标记的墙体清单及排程排除结果。

## Objective

确保超龄墙体被正确标记并排除排程
## Applicable Signals

- 墙体年龄达到或超过不合规阈值
- 附录修正显示实际年龄高于主表
- 警报摘要标记某墙体不合规

## Contraindications

- 墙体年龄低于阈值且无告警

## Intervention Moves

- 核对墙体累计年龄与不合规阈值
- 对达到或超过阈值的墙体应用 AGE_NONCOMPLIANCE_ALERT 标记
- 以修正后的实际年龄覆盖主表错误行
- 将该墙体从排程候选中排除

## Workflow Steps

- 读取墙体年龄数据及警报摘要
- 识别达到或超过不合规阈值的墙体
- 核对附录修正，采用修正后的实际年龄
- 对超龄墙体应用 AGE_NONCOMPLIANCE_ALERT 标记
- 将标记墙体排除出排程并输出结果

## Constraints

- 以修正后的实际年龄为准，不采用主表错误行
- 不基于初步未确认数据排程
- 告警应用后该墙体不得进入排程

## Cautions

- 主表行可能因扫描错误显示正常，需以附录修正为准
- 初步重算数据未确认前不得据此排程

## Output Contract

- 带 AGE_NONCOMPLIANCE_ALERT 标记的墙体清单及排程排除结果

## Example Therapist Responses

### Example 1

- Client/Input: 主表显示某墙体年龄 38 天，附录修正实际累计年龄为 44 天并指示立即应用告警
- Therapist/Output: 对该墙体应用 AGE_NONCOMPLIANCE_ALERT，标记为不合规并排除出排程
- Notes: 以附录修正的实际年龄为准，不采用主表错误行

## Triggers

- 墙体年龄达到或超过不合规阈值
- 附录修正显示实际年龄高于主表
- 警报摘要标记某墙体不合规

## Examples

### Example 1

Input:

  主表显示某墙体年龄 38 天，附录修正实际累计年龄为 44 天并指示立即应用告警

Output:

  对该墙体应用 AGE_NONCOMPLIANCE_ALERT，标记为不合规并排除出排程

Notes:

  以附录修正的实际年龄为准，不采用主表错误行
