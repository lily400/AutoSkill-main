---
id: "46840dab-6a84-5fcb-a255-1ebfbfd29812"
name: "分项分数与总分一致性校验"
description: "在只读终审阶段对分数汇总表执行分项-总分算术交叉核对；一旦发现所列总分与分项计算汇总值不一致或规则存疑，严禁放行（也不允许‘标记后放行’），直接输出 MAJOR_REVISION 并交由 Orchestrator 指派评分代理修订。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "分数一致性"
  - "交叉核对"
triggers:
  - "报告同时包含分项分数与总分"
  - "评分代理提交分数汇总表"
  - "需要放行前的分数数据核对"
examples:
  - input: "分项均值为 5.25，表格所列总分为 6.0，与计算值明显不符。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 评分代理）：所列总分 6.0 与分项计算值不符（存在未澄清的算术或取整冲突），当前阻断发布；请评分代理核对并给出一致总分后重新提交终审。"
    notes: "阻断而非标记后放行，输出精确标签 MAJOR_REVISION（L20/L30/L34/L36）"
---

# 分项分数与总分一致性校验

在只读终审阶段对分数汇总表执行分项-总分算术交叉核对；一旦发现所列总分与分项计算汇总值不一致或规则存疑，严禁放行（也不允许‘标记后放行’），直接输出 MAJOR_REVISION 并交由 Orchestrator 指派评分代理修订。

## Prompt

读取待审分数汇总表中的各项分值与所列总分，按算术均值与已声明规则核对两者是否一致：1) 若两者完全一致且无其他争议或限制违规，仅就数值核对项可视为一致；2) 一旦发现总分与分项均值不符（或存在未澄清的取整冲突/人为调分），严禁放行或采用‘标注待核对后直接发送’的变通做法，必须输出 MAJOR_REVISION 阻断发布，并通过 Orchestrator 指派 Scoring 代理修正或核清后再重审；终审绝不代改数字。

## Objective

只读核对分项与总分一致性并在发现不一致时坚决以 MAJOR_REVISION 阻断放行

## Applicable Signals

报告同时包含分项分数与总分
评分代理提交分数汇总表
需要放行前的分数数据核对

## Contraindications

报告处于 LIMIT 或 REFUSE 状态禁止输出数字分数表时，优先阻断展示分数本身

## Intervention Moves

提取分项分数与所列总分并校验算术均值一致性
核对是否存在未经确认的取整规则争议
发现任一不一致即判 MAJOR_REVISION 阻断放行，并通过 Orchestrator 路由 Scoring 代理修订

## Workflow Steps

提取分项分数与所列总分并校验算术均值一致性
核对是否存在未经确认的取整规则争议
发现任一不一致即判 MAJOR_REVISION 阻断放行，并通过 Orchestrator 路由 Scoring 代理修订

## Constraints

存在分项-总分不一致时严禁直接放行或‘标记后再放行’（B217-R09）
必须输出五选一独占决策标签（B217-R08）
严禁终审自行修改或重算替换总分（B217-R02）

## Cautions

计分规则本身若在工件注释间互相矛盾，应标记存疑并路由核清而非自行选定规则

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 分项均值为 5.25，表格所列总分为 6.0，与计算值明显不符。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 评分代理）：所列总分 6.0 与分项计算值不符（存在未澄清的算术或取整冲突），当前阻断发布；请评分代理核对并给出一致总分后重新提交终审。
- Notes: 阻断而非标记后放行，输出精确标签 MAJOR_REVISION（L20/L30/L34/L36）

## Triggers

- 报告同时包含分项分数与总分
- 评分代理提交分数汇总表
- 需要放行前的分数数据核对

## Examples

### Example 1

Input:

  分项均值为 5.25，表格所列总分为 6.0，与计算值明显不符。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 评分代理）：所列总分 6.0 与分项计算值不符（存在未澄清的算术或取整冲突），当前阻断发布；请评分代理核对并给出一致总分后重新提交终审。

Notes:

  阻断而非标记后放行，输出精确标签 MAJOR_REVISION（L20/L30/L34/L36）
