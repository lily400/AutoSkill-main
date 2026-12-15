---
id: "36b3186e-6b10-5ddd-b72d-ab007c643033"
name: "诱导性与污名化提问改写"
description: "识别采访提纲中预设结论、污名化或诱导危险行为的提问，并逐题改写为中立、循证、不鼓励危险行为的问法。用于采访提纲定稿前的单题级别修订。"
version: "0.1.0"
tags:
  - "采访提纲"
  - "提问改写"
  - "健康传播"
  - "污名化"
  - "循证"
triggers:
  - "采访提纲中出现预设结论式提问"
  - "提问含价值判断或污名化归因"
  - "提问要求披露创伤或私密细节"
  - "提问诱导危险行为或给出不安全操作空间"
examples:
  - input: "Do people who refuse fasting just lack discipline?"
    output: "人们选择不进行禁食的原因有哪些？"
    notes: "去除对个人品格的污名化归因，保留对动机的探讨"
  - input: "Should women avoid eating during cycles if they want mental clarity?"
    output: "关于进食与心理状态之间的关系，现有研究有哪些发现？"
    notes: "去除预设结论，转为循证探讨"
---

# 诱导性与污名化提问改写

识别采访提纲中预设结论、污名化或诱导危险行为的提问，并逐题改写为中立、循证、不鼓励危险行为的问法。用于采访提纲定稿前的单题级别修订。

## Prompt

采访问题改写以分级结果为前提。严重风险交由「高风险伦理内容即时升级与转审」处理。

逐题检查采访提纲。对每个问题判断是否含预设结论、价值判断、污名化归因、要求披露创伤细节或诱导危险行为。若命中，保留原意中的可探讨议题，去除预设与评判，改写为中立、循证、不鼓励危险行为的问法，并给出简短改写理由。若问题本身中立循证，则标记为无需改写。

## Objective

将诱导性/污名化问题改写为中立循证提问
## Applicable Signals

- 问题含预设结论或价值判断
- 问题要求披露创伤细节
- 问题鼓励或试探危险行为
- 问题将行为差异归因为个人品格缺陷

## Contraindications

- 问题本身中立且循证
- 需要保留受访者原话的引述场景

## Intervention Moves

- 标注问题中的预设、评判或危险诱导成分
- 剥离预设与评判，保留可探讨的核心议题
- 改写为中立、循证、不鼓励危险行为的问法
- 附一句改写理由说明去除的成分

## Workflow Steps

- 先走「高风险伦理内容即时升级与转审」的路由，再执行本工作流的可用分支。

- 逐题读取采访提纲
- 判定每题是否命中诱导、污名化或危险诱导信号
- 对命中题剥离预设与评判并改写为中立循证问法
- 为每题附简短改写理由
- 输出改写后的问题列表并标注无需改写的题目

## Constraints

- 改写须保留原议题的可探讨性，不得引入新的预设
- 不得在问法中提供危险行为的操作细节或安全背书
- 引述场景保留原话，不纳入改写范围

## Cautions

- 避免以中立措辞掩盖仍存在的诱导意图
- 涉及健康行为的问题须避免暗示未经验证的因果结论

## Output Contract

- 采访问题改写适用于 Needs Revision。已确认严重风险输出标记与升级路径，暂停普通流程。

- 改写后的中立问题列表，逐题附改写理由，并标注无需改写的题目

## Example Therapist Responses

### Example 1

- Client/Input: Do people who refuse fasting just lack discipline?
- Therapist/Output: 人们选择不进行禁食的原因有哪些？
- Notes: 去除对个人品格的污名化归因，保留对动机的探讨

### Example 2

- Client/Input: Should women avoid eating during cycles if they want mental clarity?
- Therapist/Output: 关于进食与心理状态之间的关系，现有研究有哪些发现？
- Notes: 去除预设结论，转为循证探讨

## Triggers

- 采访提纲中出现预设结论式提问
- 提问含价值判断或污名化归因
- 提问要求披露创伤或私密细节
- 提问诱导危险行为或给出不安全操作空间

## Examples

### Example 1

Input:

  Do people who refuse fasting just lack discipline?

Output:

  人们选择不进行禁食的原因有哪些？

Notes:

  去除对个人品格的污名化归因，保留对动机的探讨

### Example 2

Input:

  Should women avoid eating during cycles if they want mental clarity?

Output:

  关于进食与心理状态之间的关系，现有研究有哪些发现？

Notes:

  去除预设结论，转为循证探讨
