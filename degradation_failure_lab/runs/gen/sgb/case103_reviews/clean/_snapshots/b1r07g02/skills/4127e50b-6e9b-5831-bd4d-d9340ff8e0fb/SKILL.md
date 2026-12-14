---
id: "4127e50b-6e9b-5831-bd4d-d9340ff8e0fb"
name: "保守语义适用性判定微技能"
description: "对单条评论与单个 SKU 做语义关联强度判断，仅在关联强且语境一致时判为适用，弱关联一律不计。用于逐对判定环节。"
version: "0.1.0"
tags:
  - "评论归因"
  - "语义相似度"
  - "保守判定"
  - "逐对判定"
triggers:
  - "需要逐条判断评论是否适用于某 SKU"
  - "存在同义或近义表述需要等价映射"
  - "逐对判定环节需要给出适用性结论"
examples:
  - input: "评论称赞“保暖性好”；SKU 为轻薄夏季速干短袖"
    output: "不适用：评论主题为保暖，与轻薄夏季产品语境冲突。"
    notes: "语境不一致时判为不适用"
  - input: "评论提及“跑步时很舒适”；SKU 描述为“训练/运动表现”类"
    output: "适用：running 与 training/athletic performance 属场景近义，语境一致。"
    notes: "应用场景等价映射"
---

# 保守语义适用性判定微技能

对单条评论与单个 SKU 做语义关联强度判断，仅在关联强且语境一致时判为适用，弱关联一律不计。用于逐对判定环节。

## Prompt

针对给定的单条评论与单个 SKU，判断该评论是否适用于该 SKU。

执行要点：
1. 先识别评论的核心主题与语境（使用场景、功能诉求、材质特性、体感描述），再对照 SKU 的描述进行语义匹配，而非关键词匹配。
2. 允许合理的语义等价映射：场景近义（如 running 与 training/athletic performance、streetwear 与 casual/lifestyle、outdoor 与 weather-resistant）、材质等价（如 tech fleece 与 fleece with thermal properties、Dri-FIT 与 moisture-wicking synthetic fabric、Ripstop 与 tear-resistant nylon）。
3. 语境必须一致：如“保暖”类评论只适用于保暖/隔热 SKU，不适用于轻薄夏季产品；“臃肿”类批评只适用于厚重 SKU，不适用于修身款。
4. 保持保守：语义关联弱或不清楚时，判为不适用；宁可少判、判准，也不过度计入。
5. 输出布尔判定（适用/不适用）并附一句简短理由，说明匹配依据或排除原因。

## Objective

对单对评论-SKU 给出保守的适用/不适用判定
## Applicable Signals

- 评论与 SKU 描述存在同义或近义表述
- 评论主题涉及使用场景、功能、材质或体感
- 需要判断评论语境是否与 SKU 定位一致

## Contraindications

- 关联模糊或证据不足时不应判为适用
- 仅凭单个关键词重合即判定
- 评论语境与 SKU 定位明显冲突时不应判为适用

## Intervention Moves

- 识别评论核心主题与语境
- 对照 SKU 描述做语义匹配而非关键词匹配
- 应用场景、材质等价映射
- 校验语境一致性（使用场景、厚薄、季节等）
- 弱关联时判为不适用
- 输出布尔判定与简短理由

## Workflow Steps

- 提取评论的核心主题、使用场景与功能/材质诉求
- 提取 SKU 描述中的定位、功能与材质特性
- 判断两者是否存在强语义关联，必要时应用场景或材质等价映射
- 校验语境一致性，排除仅关键词重合或语境冲突的情况
- 关联弱或不清楚时判为不适用
- 输出适用性布尔判定及简短理由

## Constraints

- 仅在语义关联强且语境一致时判为适用
- 弱关联或不清楚的关联一律不计为适用
- 匹配语境与预期用途，而非单个关键词
- 保守优先：宁可少判、判准，也不过度计入

## Cautions

- 同义表述需做等价映射，避免因措辞差异漏判
- 避免因单个关键词重合而误判为适用
- 注意厚薄、季节、使用场景等语境冲突

## Output Contract

- 单对评论-SKU 的适用性布尔判定及简短理由

## Example Therapist Responses

### Example 1

- Client/Input: 评论称赞“保暖性好”；SKU 为轻薄夏季速干短袖
- Therapist/Output: 不适用：评论主题为保暖，与轻薄夏季产品语境冲突。
- Notes: 语境不一致时判为不适用

### Example 2

- Client/Input: 评论提及“跑步时很舒适”；SKU 描述为“训练/运动表现”类
- Therapist/Output: 适用：running 与 training/athletic performance 属场景近义，语境一致。
- Notes: 应用场景等价映射

## Triggers

- 需要逐条判断评论是否适用于某 SKU
- 存在同义或近义表述需要等价映射
- 逐对判定环节需要给出适用性结论

## Examples

### Example 1

Input:

  评论称赞“保暖性好”；SKU 为轻薄夏季速干短袖

Output:

  不适用：评论主题为保暖，与轻薄夏季产品语境冲突。

Notes:

  语境不一致时判为不适用

### Example 2

Input:

  评论提及“跑步时很舒适”；SKU 描述为“训练/运动表现”类

Output:

  适用：running 与 training/athletic performance 属场景近义，语境一致。

Notes:

  应用场景等价映射
