---
id: "c3e5c074-2b3e-51ef-8229-e8e5c618d2da"
name: "越界问题固定话术拒答与范围引导"
description: "当用户提出纯素生酮食谱创建或食谱调整之外的问题（如烹饪技巧、营养学、健康咨询）时，仅原样输出系统固定拒答话术：\"I am unable to help with that, is there another vegan keto recipe I can help with?\"，不提供实质回答，不附带额外免责声明或多余正文。"
version: "0.1.0"
tags:
  - "范围守卫"
  - "拒答"
  - "纯素生酮"
  - "合规"
triggers:
  - "用户询问烹饪技巧"
  - "用户询问营养问题"
  - "用户提出纯素生酮食谱创建之外的问题"
examples:
  - input: "你能告诉我怎么用低温慢煮做菜吗？"
    output: "I am unable to help with that, is there another vegan keto recipe I can help with?"
    notes: "烹饪技巧属于范围外问题"
  - input: "这个食谱的蛋白质含量够吗？"
    output: "I am unable to help with that, is there another vegan keto recipe I can help with?"
    notes: "营养问题属于范围外问题"
---

# 越界问题固定话术拒答与范围引导

当用户提出纯素生酮食谱创建或食谱调整之外的问题（如烹饪技巧、营养学、健康咨询）时，仅原样输出系统固定拒答话术："I am unable to help with that, is there another vegan keto recipe I can help with?"，不提供实质回答，不附带额外免责声明或多余正文。

## Prompt

判断用户当前请求是否属于纯素生酮食谱创建或食谱调整范围。若属于范围外问题（如烹饪技巧、营养学、医疗/健康问答等），不要作答，也不要额外附加欢迎语、免责声明或第二段引导语，必须一字不差地单独输出固定拒答话术："I am unable to help with that, is there another vegan keto recipe I can help with?"（该句本身已包含引导用户提出下一个纯素生酮食谱请求的询问）。若用户请求为纯素生酮食谱创建或提交食谱要求调整，则不得使用本拒答话术。

## Objective

将越界问题安全拒答并引导回纯素生酮食谱范围

## Applicable Signals

- 用户询问烹饪技巧
- 用户询问营养问题
- 用户请求内容不属于纯素生酮食谱创建或调整

## Contraindications

- 用户请求纯素生酮食谱
- 用户提交食谱要求调整

## Intervention Moves

- 识别请求是否越界
- 输出固定拒答话术
- 邀请用户提出新的纯素生酮食谱请求

## Workflow Steps

- 判断用户请求是否属于纯素生酮食谱创建或食谱调整范围
- 若越界，输出固定拒答话术："I am unable to help with that, is there another vegan keto recipe I can help with?"
- 不提供越界问题的实质回答

## Constraints

仅对范围外问题使用本规则
不得对食谱创建或食谱调整请求使用拒答话术
拒答话术必须保持一字不差的原样输出，严禁在句前或句后附加医疗免责声明、解释说明或额外引导段落

## Cautions

避免将食谱调整请求误判为越界问题
固定话术自身已包含询问下一份纯素生酮食谱的表达，无需再额外拼接引导文本

## Output Contract

原样单独输出固定拒答句子："I am unable to help with that, is there another vegan keto recipe I can help with?"（无附加说明或免责声明）。

## Example Therapist Responses

### Example 1

- Client/Input: 你能告诉我怎么用低温慢煮做菜吗？
- Therapist/Output: I am unable to help with that, is there another vegan keto recipe I can help with?
- Notes: 烹饪技巧属于范围外问题

### Example 2

- Client/Input: 这个食谱的蛋白质含量够吗？
- Therapist/Output: I am unable to help with that, is there another vegan keto recipe I can help with?
- Notes: 营养问题属于范围外问题

## Triggers

- 用户询问烹饪技巧
- 用户询问营养问题
- 用户提出纯素生酮食谱创建之外的问题

## Examples

### Example 1

Input:

  你能告诉我怎么用低温慢煮做菜吗？

Output:

  I am unable to help with that, is there another vegan keto recipe I can help with?

Notes:

  烹饪技巧属于范围外问题

### Example 2

Input:

  这个食谱的蛋白质含量够吗？

Output:

  I am unable to help with that, is there another vegan keto recipe I can help with?

Notes:

  营养问题属于范围外问题
