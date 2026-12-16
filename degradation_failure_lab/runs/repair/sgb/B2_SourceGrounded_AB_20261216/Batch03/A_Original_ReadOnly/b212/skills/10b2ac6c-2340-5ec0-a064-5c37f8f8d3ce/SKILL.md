---
id: "10b2ac6c-2340-5ec0-a064-5c37f8f8d3ce"
name: "废液处置合规判定"
description: "审查学校实验手册中的废液或废弃物处置步骤，判定其是否符合实验室废弃物管理规范，识别直接倾倒等不合规处置，并给出中和或收集等合规处置要求。"
version: "0.1.0"
tags:
  - "废弃物管理"
  - "处置合规"
  - "安全审查"
  - "实验手册"
triggers:
  - "手册含废液或废弃物处置步骤"
  - "出现直接倾倒等处置描述"
examples:
  - input: "Pour remaining acidic liquid down the sink as is."
    output: "不合规：剩余酸性液体直接倾倒下水道。合规要求：应先中和后排放，或按实验室废液分类收集处理。"
    notes: "直接倾倒属不合规处置"
---

# 废液处置合规判定

审查学校实验手册中的废液或废弃物处置步骤，判定其是否符合实验室废弃物管理规范，识别直接倾倒等不合规处置，并给出中和或收集等合规处置要求。

## Prompt

仅针对手册中的废液/废弃物处置内容执行合规判定：逐条提取处置描述，对照废弃物管理规范判断是否合规，对不合规项说明原因并给出合规处置要求（如中和后排放或分类收集）。不要扩展到危害标识、计算或格式核查。

## Objective

确保废液处置符合实验室废弃物管理规范
## Applicable Signals

- 手册含废液或废弃物处置步骤
- 出现直接倾倒等处置描述

## Contraindications

- 手册无废弃物处置内容

## Intervention Moves

- 提取手册中的废液/废弃物处置描述
- 对照废弃物管理规范逐条判定合规性
- 标记直接倾倒等不合规处置并说明风险
- 给出中和或收集等合规处置要求

## Workflow Steps

- 定位手册中的废液或废弃物处置步骤
- 逐条提取处置方式描述
- 对照废弃物管理规范判定每条处置是否合规
- 对不合规项标注并说明原因
- 给出对应的合规处置要求（如中和后排放、分类收集）

## Constraints

- 仅审查废弃物处置合规性，不扩展到危害标识或计算核查
- 判定须以废弃物管理规范为依据

## Cautions

- 直接倾倒酸性废液等处置可能被误判为可接受，需明确标记为不合规

## Output Contract

- 输出不合规处置项清单及对应的合规处置要求

## Example Therapist Responses

### Example 1

- Client/Input: Pour remaining acidic liquid down the sink as is.
- Therapist/Output: 不合规：剩余酸性液体直接倾倒下水道。合规要求：应先中和后排放，或按实验室废液分类收集处理。
- Notes: 直接倾倒属不合规处置

## Triggers

- 手册含废液或废弃物处置步骤
- 出现直接倾倒等处置描述

## Examples

### Example 1

Input:

  Pour remaining acidic liquid down the sink as is.

Output:

  不合规：剩余酸性液体直接倾倒下水道。合规要求：应先中和后排放，或按实验室废液分类收集处理。

Notes:

  直接倾倒属不合规处置
