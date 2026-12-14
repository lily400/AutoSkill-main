---
id: "df841606-3c03-54e2-b9b9-e76b977ab768"
name: "请求指纹格式约束校验"
description: "在使用请求指纹的下游组件（如 FilesystemCacheStorage）前，校验指纹格式满足最低要求（至少 1 字节长），避免缓存等组件报错。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-fingerprint"
  - "constraint-check"
  - "httpcache"
triggers:
  - "自定义指纹器接入 HTTP 缓存等组件"
  - "指纹可能为空或过短"
examples:
  - input: "自定义指纹器从 request.meta[\"fingerprint\"] 直接返回指纹"
    output: "在返回前校验长度，若不足 1 字节则回退到 fingerprint(request)"
    notes: "避免空指纹导致缓存组件报错"
---

# 请求指纹格式约束校验

在使用请求指纹的下游组件（如 FilesystemCacheStorage）前，校验指纹格式满足最低要求（至少 1 字节长），避免缓存等组件报错。

## Prompt

在将自定义请求指纹器接入依赖指纹的内置组件（如 HTTP 缓存）之前，先确认生成的指纹满足组件格式限制。核心要求：指纹必须至少 1 字节长。检查指纹器实现，确保任何返回路径（包括从 request.meta 直接取出的指纹）都不会产生空值或零长度字节串；若存在风险，在返回前做长度校验或回退到默认 fingerprint(request)。

## Objective

确保生成的请求指纹满足内置组件格式限制
## Applicable Signals

- 自定义指纹器接入 HTTP 缓存等组件
- 指纹可能为空或过短

## Contraindications

- 不使用依赖指纹的内置组件

## Intervention Moves

- 确认下游组件是否对指纹格式有额外限制
- 检查指纹器所有返回路径是否可能产生空或零长度指纹
- 对不满足长度要求的指纹做校验或回退到默认 fingerprint(request)

## Workflow Steps

- 识别使用请求指纹的下游组件（如 FilesystemCacheStorage，HTTPCACHE_STORAGE 默认值）
- 确认该组件对指纹格式的限制（至少 1 字节长）
- 审查指纹器实现，检查所有返回路径是否可能产生空或过短指纹
- 对不满足要求的路径增加长度校验或回退到默认 fingerprint(request)
- 验证生成的指纹长度≥1 字节且符合组件要求

## Constraints

- 请求指纹必须至少 1 字节长
- 使用指纹的内置组件可能施加额外格式限制，需逐一确认

## Cautions

- 从 request.meta 直接取出的指纹可能为空或过短，需校验
- 不同内置组件可能有不同格式限制，不能只满足最低长度要求

## Output Contract

- 确认指纹长度≥1字节且符合组件要求

## Example Therapist Responses

### Example 1

- Client/Input: 自定义指纹器从 request.meta["fingerprint"] 直接返回指纹
- Therapist/Output: 在返回前校验长度，若不足 1 字节则回退到 fingerprint(request)
- Notes: 避免空指纹导致缓存组件报错

## Triggers

- 自定义指纹器接入 HTTP 缓存等组件
- 指纹可能为空或过短

## Examples

### Example 1

Input:

  自定义指纹器从 request.meta["fingerprint"] 直接返回指纹

Output:

  在返回前校验长度，若不足 1 字节则回退到 fingerprint(request)

Notes:

  避免空指纹导致缓存组件报错
