---
id: "892738a7-c4df-5dd5-a589-b4331e78d274"
name: "Scrapy S3 Feed 存储配置"
description: "配置 Scrapy feed 导出到 Amazon S3，使用 s3:// URI 方案，并说明所需 boto3 依赖与凭证传递方式。当需要将抓取结果直接写入 S3 存储桶时使用。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "s3"
  - "storage"
  - "configuration"
triggers:
  - "需要将 feed 导出到 Amazon S3"
  - "用户询问 s3:// URI 用法或 S3 凭证配置"
examples:
  - input: "需要将 feed 导出到 S3 存储桶"
    output: "s3://mybucket/path/to/export.csv，并确认 boto3 >= 1.20.0 已安装"
---

# Scrapy S3 Feed 存储配置

配置 Scrapy feed 导出到 Amazon S3，使用 s3:// URI 方案，并说明所需 boto3 依赖与凭证传递方式。当需要将抓取结果直接写入 S3 存储桶时使用。

## Prompt

当需要将 Scrapy feed 导出到 Amazon S3 时，使用 s3:// URI 方案配置 FEEDS。确认已安装 boto3 >= 1.20.0。凭证可通过 URI 中的 user/password 传递，或通过相应设置传递。输出可用的 s3:// feed URI 配置及凭证设置说明。

## Objective

正确配置 S3 作为 feed 导出存储后端
## Applicable Signals

- 导出目标为 Amazon S3
- 需要 s3:// URI 方案
- 需要配置 AWS 凭证

## Contraindications

- 导出目标为本地文件系统、FTP 或 GCS
- 未安装 boto3 且无法添加依赖

## Intervention Moves

- 使用 s3:// 作为 URI scheme
- 确认 boto3 >= 1.20.0 已安装
- 通过 URI 的 user/password 或设置传递 AWS 凭证

## Workflow Steps

- 确认导出目标为 Amazon S3
- 确认已安装 boto3 >= 1.20.0
- 使用 s3://bucket/path/to/export.csv 形式的 URI 配置 FEEDS
- 选择凭证传递方式：URI 中的 user/password 或相应设置

## Constraints

- URI scheme 必须为 s3
- boto3 版本需 >= 1.20.0

## Cautions

- 凭证可通过 URI 或设置传递，注意避免在日志中泄露凭证

## Output Contract

- 可用的 s3:// feed URI 配置及凭证设置说明

## Example Therapist Responses

### Example 1

- Client/Input: 需要将 feed 导出到 S3 存储桶
- Therapist/Output: s3://mybucket/path/to/export.csv，并确认 boto3 >= 1.20.0 已安装

## Triggers

- 需要将 feed 导出到 Amazon S3
- 用户询问 s3:// URI 用法或 S3 凭证配置

## Examples

### Example 1

Input:

  需要将 feed 导出到 S3 存储桶

Output:

  s3://mybucket/path/to/export.csv，并确认 boto3 >= 1.20.0 已安装
