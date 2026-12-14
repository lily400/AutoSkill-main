---
id: "c148f4c6-7c95-5762-9ca2-aef5b974edfd"
name: "自定义请求指纹器实现"
description: "实现自定义 RequestFingerprinter 类，通过 fingerprint(request) 方法返回请求指纹，可优先读取 request.meta 中的预置指纹，否则回退到默认算法。适用于需要覆盖默认请求去重/缓存指纹逻辑的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-fingerprint"
  - "deduplication"
  - "httpcache"
  - "custom-component"
triggers:
  - "需要改变默认请求指纹算法"
  - "需要按 request.meta 覆盖指纹"
  - "需要自定义请求去重或缓存指纹逻辑"
examples:
  - input: "需要在 request.meta 中预置指纹时优先使用该指纹"
    output: "class RequestFingerprinter:\n    def fingerprint(self, request):\n        if \"fingerprint\" in request.meta:\n            return request.meta[\"fingerprint\"]\n        return fingerprint(request)"
    notes: "回退到默认 fingerprint 算法"
---

# 自定义请求指纹器实现

实现自定义 RequestFingerprinter 类，通过 fingerprint(request) 方法返回请求指纹，可优先读取 request.meta 中的预置指纹，否则回退到默认算法。适用于需要覆盖默认请求去重/缓存指纹逻辑的场景。

## Prompt

实现一个自定义 RequestFingerprinter 类，提供 fingerprint(self, request) 方法返回该请求的指纹。若 request.meta 中存在预置指纹则优先返回，否则回退到默认指纹算法（如 scrapy.utils.request.fingerprint）。确保生成的指纹满足下游使用指纹的 Scrapy 组件的格式限制（例如至少 1 字节长）。

## Objective

为 Scrapy 提供可插拔的自定义请求指纹生成逻辑
## Applicable Signals

- 需要覆盖默认请求指纹行为
- 希望从 request.meta 读取预置指纹
- 需要与 Scrapy 2.6 指纹算法保持一致

## Contraindications

- 仅需默认指纹行为
- 指纹格式不满足下游组件限制（如长度不足 1 字节）

## Intervention Moves

- 定义 RequestFingerprinter 类并实现 fingerprint(self, request) 方法
- 在方法内优先检查 request.meta 中的预置指纹并返回
- 无预置指纹时回退到默认指纹算法
- 如需复现 Scrapy 2.6 算法，使用 sha1、to_bytes、canonicalize_url 组合实现

## Workflow Steps

- 确认需要自定义指纹的场景与下游组件限制
- 实现 RequestFingerprinter 类及 fingerprint 方法
- 在 fingerprint 中优先读取 request.meta 预置指纹
- 否则回退到默认或指定算法生成指纹
- 校验指纹满足下游组件格式限制

## Constraints

- fingerprint 方法必须返回合法指纹
- 使用指纹的组件可能对指纹格式有额外限制，例如 FilesystemCacheStorage 要求指纹至少 1 字节长

## Cautions

- 自定义指纹需与下游去重/缓存组件兼容，否则可能导致缓存或去重异常

## Output Contract

- 一个可用的 RequestFingerprinter 类，fingerprint 方法返回合法指纹

## Example Therapist Responses

### Example 1

- Client/Input: 需要在 request.meta 中预置指纹时优先使用该指纹
- Therapist/Output: class RequestFingerprinter:
    def fingerprint(self, request):
        if "fingerprint" in request.meta:
            return request.meta["fingerprint"]
        return fingerprint(request)
- Notes: 回退到默认 fingerprint 算法

## Triggers

- 需要改变默认请求指纹算法
- 需要按 request.meta 覆盖指纹
- 需要自定义请求去重或缓存指纹逻辑

## Examples

### Example 1

Input:

  需要在 request.meta 中预置指纹时优先使用该指纹

Output:

  class RequestFingerprinter:
      def fingerprint(self, request):
          if "fingerprint" in request.meta:
              return request.meta["fingerprint"]
          return fingerprint(request)

Notes:

  回退到默认 fingerprint 算法
