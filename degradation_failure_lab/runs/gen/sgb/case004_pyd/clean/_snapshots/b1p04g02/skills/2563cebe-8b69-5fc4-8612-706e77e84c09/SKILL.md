---
id: "2563cebe-8b69-5fc4-8612-706e77e84c09"
name: "可调用 Discriminator 联合类型校验与序列化"
description: "当联合类型各成员没有统一的可判别字段时，使用可调用 Discriminator 根据输入内容动态选择成员模型；该可调用对象需同时兼容 dict 与模型实例输入，以支持校验与序列化两个阶段。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "discriminator"
  - "serialization"
  - "validation"
triggers:
  - "Union 的多个模型之间没有单一统一字段可作为判别器"
  - "需要在校验和序列化两个阶段都正确选择联合成员"
---

# 可调用 Discriminator 联合类型校验与序列化

当联合类型各成员没有统一的可判别字段时，使用可调用 Discriminator 根据输入内容动态选择成员模型；该可调用对象需同时兼容 dict 与模型实例输入，以支持校验与序列化两个阶段。

## Prompt

在 Union 的多个模型之间不存在单一统一判别字段时，为 Union 配置可调用 Discriminator。编写该可调用对象时，必须同时处理 dict 输入与模型实例输入：校验阶段输入通常是 dict，序列化阶段输入很可能是模型实例。若只处理 dict，序列化时可能产生警告，最坏情况下在校验或序列化时出现运行时错误。完成后确认校验与序列化均无警告或运行时错误。

## Objective

用可调用 Discriminator 为无统一判别字段的 Union 实现可靠的成员选择与序列化
## Applicable Signals

- Union 成员模型缺少共享的 Literal 判别字段
- 需要自定义成员选择逻辑而非依赖 Left-to-Right 或 Smart 模式

## Contraindications

- 所有成员已共享同一 Literal 判别字段，可直接用 Field(discriminator=...)
- 仅需简单 Left-to-Right 或 Smart 模式校验，无需自定义选择逻辑

## Intervention Moves

- 为 Union 配置可调用 Discriminator
- 在可调用对象中同时处理 dict 与模型实例输入
- 校验并确认序列化阶段无警告或运行时错误

## Workflow Steps

- 确认 Union 各成员之间不存在单一统一判别字段。
- 编写可调用 Discriminator，根据输入内容选择成员模型。
- 在可调用对象中同时兼容 dict 输入与模型实例输入。
- 验证校验阶段与序列化阶段均无警告或运行时错误。

## Constraints

- 可调用 Discriminator 必须同时处理 dict 与模型实例输入
- 不得仅针对 dict 输入实现而忽略序列化阶段的模型实例输入

## Cautions

- 只处理 dict 输入时，序列化阶段最坏情况会出现运行时错误，最好情况也会产生警告

## Output Contract

- 一个同时处理 dict 与模型实例输入的可调用 Discriminator，校验与序列化均无警告或运行时错误

## Triggers

- Union 的多个模型之间没有单一统一字段可作为判别器
- 需要在校验和序列化两个阶段都正确选择联合成员
