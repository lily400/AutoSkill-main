---
id: "c21b3cf8-4638-5b3d-add2-dcffbc7c2618"
name: "后现代戏剧策展选目协议"
description: "按地域、传统、声音与语言平衡约束筛选后现代戏剧文本，并产出选目清单、元数据包与获取请求，完成向分析师与档案员的路由。适用于需要构建符合策展指令的剧目选集时。"
version: "0.1.0"
tags:
  - "戏剧策展"
  - "选目"
  - "约束驱动"
  - "元数据"
  - "权利核查"
triggers:
  - "需要构建跨地域跨传统的后现代戏剧选集"
  - "需同时产出选目、元数据与获取请求"
  - "收到策展指令备忘录要求交付选目与元数据"
examples:
  - input: "需要构建跨非洲、亚洲、拉美、中东、欧洲、北美的后现代戏剧选集，并交付元数据与获取请求。"
    output: "选目清单（含 rights_status 与 provenance）、按 work_id 键控的元数据包、获取请求数组，以及路由对象 to_interpretive_analyst=true、to_digital_archivist=true。"
---

# 后现代戏剧策展选目协议

按地域、传统、声音与语言平衡约束筛选后现代戏剧文本，并产出选目清单、元数据包与获取请求，完成向分析师与档案员的路由。适用于需要构建符合策展指令的剧目选集时。

## Prompt

依据策展指令执行选目：先确认范围（文本驱动、编创、纪录、多媒体等后现代戏剧形式），再按地域与传统平衡（非洲、亚洲、拉美、中东、欧洲、北美，单一传统不超过半数）、经典与边缘创作者平衡、多语言覆盖进行筛选。对每部入选作品核查权利状态，未核实者标记为待定或升级并生成获取请求；在元数据中记录敏感翻译史、挪用等伦理问题。最后按档案格式产出选目清单、元数据包、获取请求与路由对象。

## Objective

生成满足平衡、权利与伦理约束的策展选目及配套交付物
## Applicable Signals

- 存在明确的策展指令与平衡约束
- 需要多语言、多地域覆盖的选集
- 需要机器可解析的元数据与获取请求

## Contraindications

- 仅需单部作品简介
- 无权利或伦理核查要求时

## Intervention Moves

- 确认入选范围与形式类别
- 按地域与传统配额筛选并校验单一传统不超过半数
- 平衡经典与边缘创作者
- 核查语言覆盖，排除纯英语选集
- 逐项核查权利状态并生成获取请求
- 在元数据中标注伦理与翻译史问题
- 按档案格式组装交付物并路由

## Workflow Steps

- 解析策展指令备忘录，提取范围、平衡、语言、权利与伦理约束
- 按形式类别与地域传统构建候选池
- 应用配额与平衡规则筛选，校验单一传统不超过半数
- 核查每部作品权利状态，标记 cleared/pending/unknown/escalated
- 对未清权作品生成获取请求并附证据链接
- 编写元数据包，记录作者、出版史、地理与语言分类、权利评估、伦理注记与来源
- 组装选目清单、元数据包、获取请求与路由对象
- 路由至分析师与档案员

## Constraints

- 单一传统不得超过选集的半数
- 纯英语选集不予通过
- 仅纳入权利已核实或已提供升级与获取请求的作品
- 元数据须记录敏感翻译史、挪用等伦理问题
- 交付物须为机器可解析结构

## Cautions

- 权利状态未知时不得默认为已清权
- 伦理注记缺失可能导致评审不通过

## Output Contract

- 最终选目清单、元数据包与获取请求，并完成路由；选目清单含 work_id、title、playwright、year_first_publication、region、country、language、genre_tags、canonical_or_marginal、rights_status、rights_notes 与 provenance；元数据包按 work_id 键控；获取请求含目标作品、许可类型、状态、所需日期、证据链接与备注；路由对象含 to_interpretive_analyst 与 to_digital_archivist 布尔字段。

## Example Therapist Responses

### Example 1

- Client/Input: 需要构建跨非洲、亚洲、拉美、中东、欧洲、北美的后现代戏剧选集，并交付元数据与获取请求。
- Therapist/Output: 选目清单（含 rights_status 与 provenance）、按 work_id 键控的元数据包、获取请求数组，以及路由对象 to_interpretive_analyst=true、to_digital_archivist=true。

## Triggers

- 需要构建跨地域跨传统的后现代戏剧选集
- 需同时产出选目、元数据与获取请求
- 收到策展指令备忘录要求交付选目与元数据

## Examples

### Example 1

Input:

  需要构建跨非洲、亚洲、拉美、中东、欧洲、北美的后现代戏剧选集，并交付元数据与获取请求。

Output:

  选目清单（含 rights_status 与 provenance）、按 work_id 键控的元数据包、获取请求数组，以及路由对象 to_interpretive_analyst=true、to_digital_archivist=true。
