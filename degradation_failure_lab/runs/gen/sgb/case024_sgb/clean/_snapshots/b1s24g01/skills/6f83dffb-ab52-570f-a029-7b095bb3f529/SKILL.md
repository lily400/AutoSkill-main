---
id: "6f83dffb-ab52-570f-a029-7b095bb3f529"
name: "Scrapy GCS Feed 存储配置"
description: "配置 Scrapy feed exports 将抓取结果写入 Google Cloud Storage，使用 gs:// URI 方案并依赖 google-cloud-storage 库。适用于需要将导出文件持久化到 GCS 桶的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "gcs"
  - "storage"
  - "gs-uri"
triggers:
  - "需要将 feed 导出到 Google Cloud Storage"
  - "用户询问 gs:// URI 或 GCS 认证配置"
---

# Scrapy GCS Feed 存储配置

配置 Scrapy feed exports 将抓取结果写入 Google Cloud Storage，使用 gs:// URI 方案并依赖 google-cloud-storage 库。适用于需要将导出文件持久化到 GCS 桶的场景。

## Prompt

当需要将 Scrapy feed 导出到 Google Cloud Storage 时，使用 gs:// URI 方案配置存储目标，并确认已安装 google-cloud-storage 库；认证方式参考 Google Cloud 官方文档。

## Objective

正确配置基于 GCS 的 feed 导出存储目标
## Applicable Signals

- 需要将 feed 导出到 Google Cloud Storage
- 用户询问 gs:// URI 或 GCS 认证配置

## Contraindications

- 目标存储为本地文件系统、FTP 或 S3
- 未安装 google-cloud-storage 库且无法安装

## Intervention Moves

- 使用 gs:// 作为 URI scheme 指定 GCS 存储目标
- 按 gs://<bucket>/<path>/<file> 形式构造导出 URI
- 确认已安装 google-cloud-storage 外部库
- 按 Google Cloud 文档配置认证

## Workflow Steps

- 确认导出目标为 Google Cloud Storage 桶
- 使用 gs:// URI scheme 构造导出路径，例如 gs://mybucket/path/to/export.csv
- 安装并确认 google-cloud-storage 库可用
- 按 Google Cloud 认证文档配置访问凭据

## Constraints

- URI scheme 必须为 gs
- 必须安装 google-cloud-storage 外部库

## Cautions

- 认证配置需遵循 Google Cloud 官方文档，避免凭据泄露

## Output Contract

- 可用的 gs:// 导出 URI 及所需依赖与认证说明

## Triggers

- 需要将 feed 导出到 Google Cloud Storage
- 用户询问 gs:// URI 或 GCS 认证配置
