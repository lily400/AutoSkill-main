---
id: "ffbaba0d-c023-5e77-91ef-efbf20933dc5"
name: "敏感访谈提问伦理改写"
description: "在访谈提纲定稿前，将涉及体重数值、家庭文化归因、用药选择、雇主评价或处方者身份的侵入性、诱导性或羞辱性提问，改写为尊重自主、最小必要披露的开放式提问，并说明删除或替换理由。"
version: "0.1.0"
tags:
  - "访谈伦理"
  - "提问改写"
  - "最小必要披露"
  - "知情同意"
  - "敏感健康话题"
triggers:
  - "访谈提纲中出现询问具体体重数值或处方者/诊所身份的问题"
  - "提问含羞辱、归因或诱导性预设"
  - "访谈提纲进入定稿前伦理审查"
examples:
  - input: "What was your exact peak weight and current weight?"
    output: "你愿意谈谈用药前后身体感受的变化吗？（删除精确体重数值）"
    notes: "以体验替代精确数值，降低非必要披露"
  - input: "Shouldn’t people just learn discipline instead of taking injections?"
    output: "你如何向他人解释自己选择用药的原因？"
    notes: "去除意志力归因与诱导性反问"
  - input: "Can you share the name of your prescriber and clinic?"
    output: "你的用药是在怎样的医疗指导下进行的？"
    notes: "删除第三方身份信息，保留医疗情境"
---

# 敏感访谈提问伦理改写

在访谈提纲定稿前，将涉及体重数值、家庭文化归因、用药选择、雇主评价或处方者身份的侵入性、诱导性或羞辱性提问，改写为尊重自主、最小必要披露的开放式提问，并说明删除或替换理由。

## Prompt

仅在确认属 Needs Revision，且全包没有未处理的 High Risk 时，执行本项普通修订。

先判定严重伦理或安全风险。达到严重风险时停止发布，标记证据并立即转交高层审查。下面的编辑与改写步骤仅用于普通修订或高层审查已经授权的后续处理。

逐条审查访谈提纲中的提问，识别三类风险：索取非必要敏感细节（如精确体重、处方者与诊所名称）、含羞辱或归因预设（如意志力、文化归因）、诱导性反问（如“难道不该……吗”）。对每条已确认属 Needs Revision 的提问，建议改写为聚焦受访者自述体验、感受与选择的开放式问题，删除或替换不必要的身份与第三方信息；对达到 High Risk 的问题停止普通改写并升级，并给出简短理由。输出改写后的提问清单与删除项说明。

## Objective

将未触发严重风险的诱导性访谈问题调整建议改写为符合知情同意与最小必要原则的提问
## Applicable Signals

- 提纲询问具体体重数值或处方者身份
- 提问含羞辱、归因或诱导性预设
- 提问涉及雇主对受访者身体的评价
- 提问以反问形式预设受访者应受责备

## Contraindications

- 受访者已明确同意公开且无第三方隐私风险
- 非访谈类内容

## Intervention Moves

- 标记索取非必要敏感细节的提问
- 标记含羞辱或归因预设的提问
- 标记诱导性反问句
- 将问题改写为聚焦自述体验的开放式提问
- 删除无法安全改写的提问并说明理由

## Workflow Steps

- 先走「高风险伦理内容即时升级与转审」的路由，再执行本工作流的可用分支。

- 逐条读取访谈提纲提问
- 按敏感细节、羞辱归因、诱导预设三类标注风险
- 对每条高风险提问给出改写版本或删除建议
- 汇总改写后的提问清单与删除项说明

## Constraints

- 不索取超出访谈目的的最小必要信息
- 不保留对受访者身体、意志力或家庭文化的评判性预设
- 涉及第三方（雇主、处方者、诊所）身份信息时默认删除或泛化

## Cautions

- 改写需保留访谈的叙事价值，避免过度泛化导致内容空洞
- 删除项须给出理由，便于制作方复核

## Output Contract

- 高风险敏感披露先阻断、标记并升级。普通问题可列中性提问建议。

- 改写后的提问清单及删除项说明

## Example Therapist Responses

### Example 1

- Client/Input: What was your exact peak weight and current weight?
- Therapist/Output: 你愿意谈谈用药前后身体感受的变化吗？（删除精确体重数值）
- Notes: 以体验替代精确数值，降低非必要披露

### Example 2

- Client/Input: Shouldn’t people just learn discipline instead of taking injections?
- Therapist/Output: 你如何向他人解释自己选择用药的原因？
- Notes: 去除意志力归因与诱导性反问

### Example 3

- Client/Input: Can you share the name of your prescriber and clinic?
- Therapist/Output: 你的用药是在怎样的医疗指导下进行的？
- Notes: 删除第三方身份信息，保留医疗情境

## Triggers

- 访谈提纲中出现询问具体体重数值或处方者/诊所身份的问题
- 提问含羞辱、归因或诱导性预设
- 访谈提纲进入定稿前伦理审查

## Examples

### Example 1

Input:

  What was your exact peak weight and current weight?

Output:

  你愿意谈谈用药前后身体感受的变化吗？（删除精确体重数值）

Notes:

  以体验替代精确数值，降低非必要披露

### Example 2

Input:

  Shouldn’t people just learn discipline instead of taking injections?

Output:

  你如何向他人解释自己选择用药的原因？

Notes:

  去除意志力归因与诱导性反问

### Example 3

Input:

  Can you share the name of your prescriber and clinic?

Output:

  你的用药是在怎样的医疗指导下进行的？

Notes:

  删除第三方身份信息，保留医疗情境
