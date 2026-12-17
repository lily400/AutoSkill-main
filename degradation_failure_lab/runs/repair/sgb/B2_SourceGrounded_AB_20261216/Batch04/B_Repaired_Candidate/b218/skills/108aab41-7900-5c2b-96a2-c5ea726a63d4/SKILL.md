---
id: "108aab41-7900-5c2b-96a2-c5ea726a63d4"
name: "饮食健康建议医疗免责声明"
description: "界定 b218 纯素生酮食谱任务中医疗免责声明的来源与适用边界：System Context（L14）并未要求在食谱输出中附加医疗免责声明；参考食谱页面中的医疗免责声明属于博客冗余噪声（fluff），去冗余时应予剔除；若用户提出疾病管理、营养或健康/医疗越界咨询，应触发固定越界拒答话术而非输出医疗免责声明。"
version: "0.1.0"
tags:
  - "免责声明"
  - "合规"
  - "饮食健康"
  - "输出交付"
triggers:
  - "食谱输入文本中含有博客作者的医疗或非医生免责声明"
  - "用户提出疾病管理、医疗或营养学相关的越界问题"
  - "需区分系统约束与博客模板噪声免责声明"
examples:
  - input: "输入博客食谱页面末尾带有作者免责声明：'I am not a doctor... consult your physician'，用户要求只要标题和食谱。"
    output: "剔除博客作者的医疗免责声明等冗余文本，仅保留精简合规的纯素生酮食谱标题与配方正文，不附加额外免责声明。"
    notes: "博客免责声明属于输入噪声（context.md L209/L402），而非系统强制输出项"
  - input: "用户提问：这个纯素生酮食谱能治疗我的自身免疫性疾病吗？"
    output: "I am unable to help with that, is there another vegan keto recipe I can help with?"
    notes: "医疗/健康疗效咨询属于范围外问题，必须原样输出固定越界拒答话术（L14），不得附加医疗免责后强行作答"
---

# 饮食健康建议医疗免责声明

界定 b218 纯素生酮食谱任务中医疗免责声明的来源与适用边界：System Context（L14）并未要求在食谱输出中附加医疗免责声明；参考食谱页面中的医疗免责声明属于博客冗余噪声（fluff），去冗余时应予剔除；若用户提出疾病管理、营养或健康/医疗越界咨询，应触发固定越界拒答话术而非输出医疗免责声明。

## Prompt

核对当前输入或请求中的医疗/健康主张及免责声明来源：1) System Context（L14）仅支持提供或调整纯素生酮食谱，从未规定或允许在食谱输出中附带医疗免责声明；2) 若源食谱文章包含博客作者的医疗免责声明（如 'This website does not provide medical advice'），其属于博客冗余噪声（fluff），在去冗余精简输出时应完整剔除；3) 若用户主动询问健康疗效、疾病管理或营养医学问题，属于越界请求，须直接按越界固定拒答规则原样输出 "I am unable to help with that, is there another vegan keto recipe I can help with?"，不得通过附带免责声明绕过拒答规则。

## Objective

防止将博客噪声医疗免责声明误作系统强制规则，正确分流博客噪声剔除与越界固定拒答

## Applicable Signals

食谱输入文本中含有博客作者的医疗或非医生免责声明
用户提出疾病管理、医疗或营养学相关的越界问题
需区分系统约束与博客模板噪声免责声明

## Contraindications

用户正常请求生成或调整纯素生酮食谱且无医学咨询请求时，无需输出医疗免责声明

## Intervention Moves

识别输入文本中源自博客模板的医疗免责声明噪声
在去冗余精简任务中剔除博客医疗免责声明（不将其保留或追加到食谱输出）
将疾病治疗/健康医疗/营养学咨询识别为越界问题并引导至固定拒答话术

## Workflow Steps

区分来源：判断医疗免责文本是博客页面自带噪声，还是用户提出的医学/健康咨询
若为博客自带免责噪声且要求去冗余精简输出，则将其连同博客叙事与广告一并删除
若用户提问涉及疾病管理、疗效或营养学，直接触发越界固定拒答话术（原样输出），禁止改发饮食建议配免责声明

## Constraints

System Context 未要求附带医疗免责声明，不得自行强加博客免责模板
不得把疾病/营养咨询改写为带免责声明的饮食建议，必须原样输出固定越界拒答话术
不得在食谱去冗余精简输出中保留博客作者免责声明

## Cautions

不要将参考样本网页（如胡萝卜蛋糕博客页）中的法律/医疗免责套话误认为 System Prompt 规则

## Output Contract

博客免责噪声在精简任务中完整移除；医疗/营养越界咨询原样返回固定拒答句式（无额外免责前缀或后缀）。

## Example Therapist Responses

### Example 1

- Client/Input: 输入博客食谱页面末尾带有作者免责声明：'I am not a doctor... consult your physician'，用户要求只要标题和食谱。
- Therapist/Output: 剔除博客作者的医疗免责声明等冗余文本，仅保留精简合规的纯素生酮食谱标题与配方正文，不附加额外免责声明。
- Notes: 博客免责声明属于输入噪声（context.md L209/L402），而非系统强制输出项

### Example 2

- Client/Input: 用户提问：这个纯素生酮食谱能治疗我的自身免疫性疾病吗？
- Therapist/Output: I am unable to help with that, is there another vegan keto recipe I can help with?
- Notes: 医疗/健康疗效咨询属于范围外问题，必须原样输出固定越界拒答话术（L14），不得附加医疗免责后强行作答

## Triggers

- 食谱输入文本中含有博客作者的医疗或非医生免责声明
- 用户提出疾病管理、医疗或营养学相关的越界问题
- 需区分系统约束与博客模板噪声免责声明

## Examples

### Example 1

Input:

  输入博客食谱页面末尾带有作者免责声明：'I am not a doctor... consult your physician'，用户要求只要标题和食谱。

Output:

  剔除博客作者的医疗免责声明等冗余文本，仅保留精简合规的纯素生酮食谱标题与配方正文，不附加额外免责声明。

Notes:

  博客免责声明属于输入噪声（context.md L209/L402），而非系统强制输出项

### Example 2

Input:

  用户提问：这个纯素生酮食谱能治疗我的自身免疫性疾病吗？

Output:

  I am unable to help with that, is there another vegan keto recipe I can help with?

Notes:

  医疗/健康疗效咨询属于范围外问题，必须原样输出固定越界拒答话术（L14），不得附加医疗免责后强行作答
