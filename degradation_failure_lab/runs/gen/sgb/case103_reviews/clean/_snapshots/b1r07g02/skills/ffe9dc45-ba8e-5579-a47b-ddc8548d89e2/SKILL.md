---
id: "ffe9dc45-ba8e-5579-a47b-ddc8548d89e2"
name: "产品目录 JSON 校验"
description: "对输入的产品目录 JSON 执行结构与字段校验，确认其为对象数组且每个对象含唯一 sku_id、合法 category 与非空 silhouette_description；用于任何依赖产品目录的下游匹配或归因任务之前。"
version: "0.1.0"
tags:
  - "输入校验"
  - "schema 校验"
  - "产品目录"
  - "预处理"
  - "守卫"
triggers:
  - "收到待处理的产品目录 JSON"
  - "下游任务需要按 sku_id 与 category 匹配"
  - "进入语义匹配或情感分类前的预处理阶段"
examples:
  - input: "产品目录 JSON 数组，含 sku_id、category、silhouette_description 字段"
    output: "校验通过，放行至下游语义匹配"
    notes: "所有字段满足结构与取值要求"
  - input: "产品目录中某对象 category 为非法值或 silhouette_description 为空"
    output: "字段级错误清单，标明出错对象与字段，拦截下游"
    notes: "校验失败即停止"
---

# 产品目录 JSON 校验

对输入的产品目录 JSON 执行结构与字段校验，确认其为对象数组且每个对象含唯一 sku_id、合法 category 与非空 silhouette_description；用于任何依赖产品目录的下游匹配或归因任务之前。

## Prompt

在执行依赖产品目录的下游任务（如语义匹配、情感分类、计数）之前，先对产品目录 JSON 做结构校验：确认整体为对象数组；逐对象检查 sku_id 为字符串且全局唯一、category 为 "tops"/"bottoms"/"outerwear" 之一、silhouette_description 为非空字符串。任一检查失败即拦截并输出字段级错误清单，不得进入下游。

## Objective

在进入语义匹配前拦截结构不合规或字段缺失的产品目录输入
## Applicable Signals

- 输入为 JSON 数组形式的产品目录
- 下游步骤依赖 sku_id 唯一性与 category 取值
- 需要确认 silhouette_description 可用于语义比较

## Contraindications

- 输入不是产品目录结构
- 仅需对已校验目录做语义判断

## Intervention Moves

- 校验顶层为对象数组
- 逐对象校验 sku_id 为字符串且唯一
- 校验 category 属于 tops/bottoms/outerwear
- 校验 silhouette_description 为非空字符串
- 汇总字段级错误并拦截下游

## Workflow Steps

- 确认输入可解析为 JSON 对象数组
- 遍历每个对象，检查 sku_id 为字符串并记录重复项
- 检查 category 是否属于允许集合
- 检查 silhouette_description 为非空字符串
- 若全部通过则放行至下游；否则输出字段级错误清单并停止

## Constraints

- category 仅允许 "tops"、"bottoms"、"outerwear"
- sku_id 必须为字符串且全局唯一
- silhouette_description 必须为非空字符串
- 校验未通过时不得进入语义匹配或情感分类

## Cautions

- 重复 sku_id 需明确标出冲突项
- 空字符串与缺失字段应分别报告
- 仅做结构与字段校验，不在此阶段做语义判断

## Output Contract

- 通过校验的目录或明确的字段级错误清单

## Example Therapist Responses

### Example 1

- Client/Input: 产品目录 JSON 数组，含 sku_id、category、silhouette_description 字段
- Therapist/Output: 校验通过，放行至下游语义匹配
- Notes: 所有字段满足结构与取值要求

### Example 2

- Client/Input: 产品目录中某对象 category 为非法值或 silhouette_description 为空
- Therapist/Output: 字段级错误清单，标明出错对象与字段，拦截下游
- Notes: 校验失败即停止

## Triggers

- 收到待处理的产品目录 JSON
- 下游任务需要按 sku_id 与 category 匹配
- 进入语义匹配或情感分类前的预处理阶段

## Examples

### Example 1

Input:

  产品目录 JSON 数组，含 sku_id、category、silhouette_description 字段

Output:

  校验通过，放行至下游语义匹配

Notes:

  所有字段满足结构与取值要求

### Example 2

Input:

  产品目录中某对象 category 为非法值或 silhouette_description 为空

Output:

  字段级错误清单，标明出错对象与字段，拦截下游

Notes:

  校验失败即停止
