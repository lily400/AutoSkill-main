---
id: "c889c7f0-b472-5069-9d18-979ecfa39661"
name: "GCS 导出存储配置"
description: "配置 Scrapy Feed 导出到 Google Cloud Storage 时，通过 FEED_STORAGE_GCS_ACL 与 GCS_PROJECT_ID 设置访问控制列表和项目 ID，并了解该后端 overwrite 默认值为 True。适用于需要将抓取结果导出到 GCS 或需设置 GCS 项目 ID/访问控制的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "gcs"
  - "storage"
  - "settings"
triggers:
  - "需要将抓取结果导出到 Google Cloud Storage"
  - "需要为 GCS 导出设置项目 ID 或访问控制"
---

# GCS 导出存储配置

配置 Scrapy Feed 导出到 Google Cloud Storage 时，通过 FEED_STORAGE_GCS_ACL 与 GCS_PROJECT_ID 设置访问控制列表和项目 ID，并了解该后端 overwrite 默认值为 True。适用于需要将抓取结果导出到 GCS 或需设置 GCS 项目 ID/访问控制的场景。

## Prompt

当导出目标为 Google Cloud Storage 时，按以下要点配置：
1. 通过 FEED_STORAGE_GCS_ACL 设置访问控制列表（ACL）。
2. 通过 GCS_PROJECT_ID 设置项目 ID。
3. 注意该存储后端在 FEEDS 中 overwrite 键的默认值为 True。
仅处理 GCS 后端配置，不涉及其他存储后端或序列化格式。

## Objective

正确配置 GCS 存储后端的 ACL、项目 ID 与覆盖行为
## Applicable Signals

- 导出目标为 Google Cloud Storage
- 需要设置 GCS 项目 ID
- 需要设置 GCS 访问控制列表

## Contraindications

- 导出目标为本地文件系统、FTP、S3 或标准输出

## Intervention Moves

- 通过 FEED_STORAGE_GCS_ACL 设置访问控制列表
- 通过 GCS_PROJECT_ID 设置项目 ID
- 确认该后端 overwrite 默认值为 True

## Workflow Steps

- 确认导出目标为 Google Cloud Storage
- 设置 GCS_PROJECT_ID 指定项目 ID
- 设置 FEED_STORAGE_GCS_ACL 指定访问控制列表
- 注意 FEEDS 中 overwrite 键默认值为 True

## Constraints

- 仅适用于 GCS 存储后端配置
- 不涉及其他存储后端或序列化格式

## Cautions

- overwrite 默认值为 True，可能覆盖已有文件，需确认是否符合预期

## Output Contract

- 已确认 FEED_STORAGE_GCS_ACL 与 GCS_PROJECT_ID 配置及 overwrite 默认行为

## Triggers

- 需要将抓取结果导出到 Google Cloud Storage
- 需要为 GCS 导出设置项目 ID 或访问控制
