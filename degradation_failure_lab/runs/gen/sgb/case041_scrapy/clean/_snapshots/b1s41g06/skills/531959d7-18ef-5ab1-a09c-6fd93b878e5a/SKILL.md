---
id: "531959d7-18ef-5ab1-a09c-6fd93b878e5a"
name: "请求指纹缓存存储兼容性校验"
description: "在启用 Scrapy HTTP 缓存并自定义请求指纹或缓存存储后端时，校验请求指纹字节数与文件系统路径长度、DBM 键长度上限是否兼容，避免缓存写入失败。"
version: "0.1.0"
tags:
  - "scrapy"
  - "http-cache"
  - "request-fingerprint"
  - "storage-constraint"
triggers:
  - "自定义 REQUEST_FINGERPRINTER_CLASS 或修改指纹字节数"
  - "启用 HTTPCACHE 并选择 DbmCacheStorage 或文件系统存储"
examples:
  - input: "默认 20 字节指纹，使用 DbmCacheStorage"
    output: "底层 DBM 需支持至少 45 字符的键（20×2+5），满足则可正常写入缓存"
    notes: "默认指纹场景下的键长度下限"
---

# 请求指纹缓存存储兼容性校验

在启用 Scrapy HTTP 缓存并自定义请求指纹或缓存存储后端时，校验请求指纹字节数与文件系统路径长度、DBM 键长度上限是否兼容，避免缓存写入失败。

## Prompt

当启用 HTTP 缓存且涉及自定义请求指纹或缓存存储后端时，按以下步骤校验兼容性：
1. 确认当前请求指纹的字节数（默认 20 字节）。
2. 若使用文件系统存储，检查缓存目录路径加上 Spider.name、指纹十六进制分片目录、指纹十六进制文件名及响应文件名后，整体路径是否在目标文件系统支持的长度范围内。
3. 若使用 DbmCacheStorage，确认底层 DBM 实现支持的最大键长度至少为指纹字节数的两倍加 5（默认 20 字节指纹对应 45 字符键）。
4. 汇总指纹字节数、路径长度与 DBM 键长度上限，给出是否满足约束的结论；不满足时指出需调整的配置项。

## Objective

确保请求指纹长度与缓存存储后端（文件路径/DBM 键）容量约束兼容
## Applicable Signals

- 自定义请求指纹类或指纹字节数
- 启用 HTTP 缓存并选用 DbmCacheStorage 或文件系统存储

## Contraindications

- 未启用 HTTP 缓存
- 使用默认指纹且未改动缓存存储后端

## Intervention Moves

- 确认请求指纹字节数
- 核算文件系统缓存路径总长度
- 核算 DBM 键长度上限（指纹字节数×2+5）
- 输出兼容性结论并指出需调整项

## Workflow Steps

- 确认请求指纹字节数（默认 20 字节）
- 文件系统存储：核算缓存目录、Spider.name、指纹分片目录、指纹文件名与响应文件名组成的完整路径长度
- DbmCacheStorage：确认底层 DBM 支持的最大键长度 ≥ 指纹字节数×2+5
- 汇总校验结论，不满足时指出需调整的配置项

## Constraints

- DBM 键长度上限须至少为指纹字节数的两倍加 5
- 文件系统路径须支持缓存目录、Spider.name、指纹分片与响应文件名组成的完整路径

## Cautions

- 指纹字节数变化会同时影响路径分片与 DBM 键长度要求
- 不同文件系统与 DBM 实现的长度上限不同，需按实际后端核对

## Output Contract

- 确认指纹字节数、缓存目录路径长度与 DBM 键长度上限均满足约束的校验结论

## Example Therapist Responses

### Example 1

- Client/Input: 默认 20 字节指纹，使用 DbmCacheStorage
- Therapist/Output: 底层 DBM 需支持至少 45 字符的键（20×2+5），满足则可正常写入缓存
- Notes: 默认指纹场景下的键长度下限

## Triggers

- 自定义 REQUEST_FINGERPRINTER_CLASS 或修改指纹字节数
- 启用 HTTPCACHE 并选择 DbmCacheStorage 或文件系统存储

## Examples

### Example 1

Input:

  默认 20 字节指纹，使用 DbmCacheStorage

Output:

  底层 DBM 需支持至少 45 字符的键（20×2+5），满足则可正常写入缓存

Notes:

  默认指纹场景下的键长度下限
