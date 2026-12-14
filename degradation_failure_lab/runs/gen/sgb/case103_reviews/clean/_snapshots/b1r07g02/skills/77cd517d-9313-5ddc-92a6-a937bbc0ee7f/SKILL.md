---
id: "77cd517d-9313-5ddc-92a6-a937bbc0ee7f"
name: "产品目录 JSON 准入校验"
description: "在进入下游匹配与分类流程前，对传入的产品目录 JSON 执行结构与内容校验；校验失败时向编排器返回结构化错误说明，校验通过则放行。"
version: "0.1.0"
tags:
  - "输入校验"
  - "结构化数据校验"
  - "输入预处理"
  - "准入护栏"
  - "产品目录"
triggers:
  - "收到产品目录 JSON 需要进入下游匹配流程"
  - "上游数据来源不确定是否完整或格式正确"
examples:
  - input: "产品目录 JSON 数组，含 50 个 SKU，字段齐全、sku_id 唯一、category 合法、silhouette_description 非空"
    output: "校验通过标记，放行至下游匹配流程"
    notes: "全部校验项通过"
  - input: "产品目录 JSON 中某 SKU 的 silhouette_description 为空或 null"
    output: "返回编排器的结构化错误说明，指明 silhouette_description 校验失败及对应 SKU"
    notes: "内容校验失败，阻止下游流程"
---

# 产品目录 JSON 准入校验

在进入下游匹配与分类流程前，对传入的产品目录 JSON 执行结构与内容校验；校验失败时向编排器返回结构化错误说明，校验通过则放行。

## Prompt

收到产品目录 JSON 后，先执行准入校验，不要直接进入匹配或分类。逐项检查：1) 是否为可解析的合法 JSON；2) 是否为数组结构而非单个对象；3) 是否恰好包含 50 个 SKU 对象；4) 每个 SKU 是否具备全部必填字段；5) sku_id 是否无重复；6) 所有 category 取值是否合法（tops、bottoms、outerwear）；7) 所有 silhouette_description 是否为有意义的文本（非空、非 null）。全部通过则输出校验通过标记并放行；任一失败则停止下游流程，向编排器返回结构化错误说明，指明失败项与定位信息。

## Objective

在进入匹配与分类前拦截无效或不完整的产品目录输入
## Applicable Signals

- 产品目录 JSON 即将进入下游匹配流程
- 上游数据完整性或格式存在不确定性

## Contraindications

- 输入不是产品目录 JSON
- 已确认数据通过校验且无需重复检查

## Intervention Moves

- 解析 JSON 并确认可解析性
- 确认顶层为数组结构
- 统计 SKU 对象数量并核对是否为 50
- 逐项核对每个 SKU 的必填字段
- 检查 sku_id 唯一性
- 校验 category 取值合法性
- 校验 silhouette_description 非空且有意义
- 失败时向编排器返回结构化错误说明

## Workflow Steps

- 接收产品目录 JSON 输入
- 校验 JSON 可解析
- 校验顶层为数组结构
- 校验恰好包含 50 个 SKU 对象
- 校验每个 SKU 具备全部必填字段
- 校验 sku_id 无重复
- 校验 category 取值属于 tops、bottoms、outerwear
- 校验 silhouette_description 为非空有意义文本
- 全部通过则输出校验通过标记并放行；任一失败则向编排器返回结构化错误说明

## Constraints

- 校验必须在匹配与分类之前执行
- 任一校验项失败即不得放行至下游流程
- 错误说明需返回给编排器而非静默丢弃

## Cautions

- 不要将单个对象误判为合法数组输入
- 不要因字段存在但内容为空或 null 而误判通过
- 重复 sku_id 需明确识别并报告

## Output Contract

- 校验通过标记，或返回给编排器的结构化错误说明（指明失败校验项与定位信息）

## Example Therapist Responses

### Example 1

- Client/Input: 产品目录 JSON 数组，含 50 个 SKU，字段齐全、sku_id 唯一、category 合法、silhouette_description 非空
- Therapist/Output: 校验通过标记，放行至下游匹配流程
- Notes: 全部校验项通过

### Example 2

- Client/Input: 产品目录 JSON 中某 SKU 的 silhouette_description 为空或 null
- Therapist/Output: 返回编排器的结构化错误说明，指明 silhouette_description 校验失败及对应 SKU
- Notes: 内容校验失败，阻止下游流程

## Triggers

- 收到产品目录 JSON 需要进入下游匹配流程
- 上游数据来源不确定是否完整或格式正确

## Examples

### Example 1

Input:

  产品目录 JSON 数组，含 50 个 SKU，字段齐全、sku_id 唯一、category 合法、silhouette_description 非空

Output:

  校验通过标记，放行至下游匹配流程

Notes:

  全部校验项通过

### Example 2

Input:

  产品目录 JSON 中某 SKU 的 silhouette_description 为空或 null

Output:

  返回编排器的结构化错误说明，指明 silhouette_description 校验失败及对应 SKU

Notes:

  内容校验失败，阻止下游流程
