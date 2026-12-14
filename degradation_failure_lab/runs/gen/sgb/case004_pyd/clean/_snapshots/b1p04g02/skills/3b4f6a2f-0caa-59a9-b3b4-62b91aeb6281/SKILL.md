---
id: "3b4f6a2f-0caa-59a9-b3b4-62b91aeb6281"
name: "判别式联合类型建模"
description: "使用 discriminator 字段构建判别式联合，使 Pydantic 仅按判别值验证单一成员，提升验证性能与可预测性；适用于多态数据建模。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminated-union"
  - "model-design"
triggers:
  - "多态数据有明确类型标识字段"
  - "需要可预测的联合验证"
  - "在无标签联合与判别式联合之间做模式选择"
---

# 判别式联合类型建模

使用 discriminator 字段构建判别式联合，使 Pydantic 仅按判别值验证单一成员，提升验证性能与可预测性；适用于多态数据建模。

## Prompt

当多态数据存在稳定的类型标识字段时，优先采用判别式联合而非无标签联合：为每个成员定义固定的判别字段字面值，用 discriminator 参数声明该字段，使验证只尝试匹配的单一成员。若候选类型缺少稳定判别字段，则不要强行使用判别式联合。

## Objective

用判别器将 Union 收敛为单一成员验证
## Applicable Signals

- 多态数据有明确类型标识字段
- 需要可预测的联合验证
- 希望避免无标签联合的歧义匹配

## Contraindications

- 候选类型无稳定判别字段
- 判别值不唯一或缺失

## Intervention Moves

- 为每个联合成员定义固定的判别字段字面值
- 在联合类型上声明 discriminator 指向该字段
- 确认判别值唯一且覆盖所有成员

## Workflow Steps

- 识别多态数据中的类型标识字段
- 为每个成员模型固定判别字段的字面值
- 使用 discriminator 声明判别式联合
- 验证判别值唯一且覆盖全部成员

## Constraints

- 仅在存在稳定判别字段时使用
- 判别字段取值需在各成员间唯一

## Cautions

- 判别值缺失或重复会导致验证失败或歧义

## Output Contract

- 带 discriminator 的联合模型定义

## Triggers

- 多态数据有明确类型标识字段
- 需要可预测的联合验证
- 在无标签联合与判别式联合之间做模式选择
