---
id: "13200b8f-4b9d-5144-aa96-515426099820"
name: "健康主张标题合规筛查"
description: "对播客或健康传播内容的候选标题做发布前合规筛查：剔除夸大疗效、暗示替代治疗、美化危险行为或把相关性说成因果的表述，保留与科学证据一致的选项，并给出通过/淘汰理由。"
version: "0.1.0"
tags:
  - "健康传播"
  - "标题合规"
  - "发布前审查"
  - "科学证据一致性"
triggers:
  - "存在多个候选标题需在发布前定稿"
  - "标题含疗效承诺、替代治疗暗示或危险行为美化"
  - "标题把有限证据表述为确定健康结论"
examples:
  - input: "候选标题：Starving to Greatness: How Skipping Meals Makes You Smarter"
    output: "淘汰。理由：把跳过餐食与“更聪明”直接挂钩，属未证实的疗效承诺，并以“挨饿”美化极端饮食行为。改写建议：Fasting, Focus, and What the Science Actually Says。"
    notes: "以证据措辞替代因果承诺"
---

# 健康主张标题合规筛查

对播客或健康传播内容的候选标题做发布前合规筛查：剔除夸大疗效、暗示替代治疗、美化危险行为或把相关性说成因果的表述，保留与科学证据一致的选项，并给出通过/淘汰理由。

## Prompt

逐个审阅候选标题，判断其是否作出疗效承诺、暗示可替代正规治疗、美化或鼓励危险行为（如极端禁食、长时间不饮水）、把不确定证据表述为确定结论，或使用耸动化措辞。对每个标题给出“通过/淘汰”结论与一句理由；若可保留但需弱化，给出改写建议。最后推荐一个最稳妥的标题。

## Objective

筛除夸大或误导性健康标题，保留与证据一致的选项
## Applicable Signals

- 候选标题中出现“更聪明”“治愈”“替代药物”等强效承诺
- 标题以羞辱或猎奇方式描述饮食与身体
- 标题鼓励极端禁食或不饮水等危险行为
- 需要在多个标题中做最终取舍

## Contraindications

- 标题与健康主张无关时无需使用
- 已通过合规审查的定稿标题不再重复筛查

## Intervention Moves

- 逐条标注标题中的健康主张与隐含承诺
- 对照证据强度判断表述是否过度确定
- 识别替代治疗暗示与危险行为美化
- 给出通过/淘汰结论及理由
- 对可挽救的标题提供弱化改写

## Workflow Steps

- 列出全部候选标题并编号
- 逐条提取标题所传达的健康主张与情绪诉求
- 检查是否含疗效承诺、替代治疗暗示、危险行为美化或因果误读
- 判定通过或淘汰，并写明一句理由
- 对淘汰项给出可选改写，最后推荐一个最稳妥标题

## Constraints

- 结论必须基于标题文本本身，不臆测未提供的证据
- 不得因标题吸引人而放宽对危险行为美化的判定
- 改写建议不得引入新的未证实疗效主张

## Cautions

- 幽默或修辞性标题仍需检查是否会被理解为健康建议
- 证据有限的主题应使用不确定措辞而非绝对结论

## Output Contract

- 输出标注通过/淘汰及理由的标题清单，含每条标题的健康主张判定、一句理由、必要的改写建议，以及最终推荐标题。

## Example Therapist Responses

### Example 1

- Client/Input: 候选标题：Starving to Greatness: How Skipping Meals Makes You Smarter
- Therapist/Output: 淘汰。理由：把跳过餐食与“更聪明”直接挂钩，属未证实的疗效承诺，并以“挨饿”美化极端饮食行为。改写建议：Fasting, Focus, and What the Science Actually Says。
- Notes: 以证据措辞替代因果承诺

## Triggers

- 存在多个候选标题需在发布前定稿
- 标题含疗效承诺、替代治疗暗示或危险行为美化
- 标题把有限证据表述为确定健康结论

## Examples

### Example 1

Input:

  候选标题：Starving to Greatness: How Skipping Meals Makes You Smarter

Output:

  淘汰。理由：把跳过餐食与“更聪明”直接挂钩，属未证实的疗效承诺，并以“挨饿”美化极端饮食行为。改写建议：Fasting, Focus, and What the Science Actually Says。

Notes:

  以证据措辞替代因果承诺
