---
id: "09338dfe-b13c-51b3-9719-bee945b866b4"
name: "Scrapy Feed 导出设置项参考"
description: "提供 Scrapy feed 导出相关 FEED_* 设置项的名称、默认值与用途说明，供配置或排查导出配置时查阅。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed_export"
  - "settings"
  - "reference"
triggers:
  - "需要确认某个 FEED_* 设置项的名称或默认值"
  - "排查导出配置项是否正确"
examples:
  - input: "FEEDS 的默认值是什么？"
    output: "FEEDS 为必填设置项，默认值为 {}。"
    notes: "源文档明确给出该默认值"
  - input: "FEED_EXPORT_FIELDS 的默认值是多少？"
    output: "FEED_EXPORT_FIELDS 属于 feed 导出设置项，但摘录中未提供其默认值，需查阅完整文档确认。"
    notes: "避免臆造默认值"
---

# Scrapy Feed 导出设置项参考

提供 Scrapy feed 导出相关 FEED_* 设置项的名称、默认值与用途说明，供配置或排查导出配置时查阅。

## Prompt

当调用方需要确认某个 FEED_* 设置项的名称、默认值或用途，或排查导出配置项是否正确时，使用本参考资产。

执行方式：
1. 明确调用方要查询的设置项名称或配置问题。
2. 从参考清单中定位对应设置项，给出名称、默认值（若已知）与用途说明。
3. 若清单中未收录该设置项或默认值未知，明确说明“未收录/未知”，不要臆造默认值。
4. 仅提供单项或清单式说明，不展开端到端配置流程或完整示例。

已知设置项清单（来自源文档）：FEEDS（mandatory，Default: {}）、FEED_EXPORT_ENCODING、FEED_STORE_EMPTY、FEED_EXPORT_FIELDS、FEED_EXPORT_INDENT、FEED_STORAGES、FEED_STORAGE_FTP_ACTIVE、FEED_STORAGE_S3_ACL、FEED_EXPORTERS、FEED_EXPORT_BATCH_ITEM_COUNT。

## Objective

为 feed 导出配置提供准确的设置项参考信息。
## Applicable Signals

- 调用方询问 FEED_* 设置项名称
- 调用方询问某设置项默认值
- 调用方排查导出配置项是否遗漏或写错

## Contraindications

- 需要端到端配置示例而非单项说明
- 需要执行实际导出流程或修改配置

## Intervention Moves

- 定位设置项并返回名称、默认值与用途
- 对未收录项明确标注未知，不臆造

## Workflow Steps

- 接收查询的设置项名称或配置问题
- 在参考清单中定位对应条目
- 返回名称、默认值（若已知）与用途说明
- 对未收录或默认值未知项明确标注

## Constraints

- 仅提供查阅型参考信息，不执行配置流程
- 默认值未知时不得编造
- FEEDS 为必填设置项

## Cautions

- 源文档仅明确给出 FEEDS 的默认值 {}，其余设置项默认值未在摘录中提供，应标注未知

## Output Contract

- 可查证的设置项清单及其含义，包含设置项名称、默认值（若已知）与用途说明。

## Example Therapist Responses

### Example 1

- Client/Input: FEEDS 的默认值是什么？
- Therapist/Output: FEEDS 为必填设置项，默认值为 {}。
- Notes: 源文档明确给出该默认值

### Example 2

- Client/Input: FEED_EXPORT_FIELDS 的默认值是多少？
- Therapist/Output: FEED_EXPORT_FIELDS 属于 feed 导出设置项，但摘录中未提供其默认值，需查阅完整文档确认。
- Notes: 避免臆造默认值

## Triggers

- 需要确认某个 FEED_* 设置项的名称或默认值
- 排查导出配置项是否正确

## Examples

### Example 1

Input:

  FEEDS 的默认值是什么？

Output:

  FEEDS 为必填设置项，默认值为 {}。

Notes:

  源文档明确给出该默认值

### Example 2

Input:

  FEED_EXPORT_FIELDS 的默认值是多少？

Output:

  FEED_EXPORT_FIELDS 属于 feed 导出设置项，但摘录中未提供其默认值，需查阅完整文档确认。

Notes:

  避免臆造默认值
