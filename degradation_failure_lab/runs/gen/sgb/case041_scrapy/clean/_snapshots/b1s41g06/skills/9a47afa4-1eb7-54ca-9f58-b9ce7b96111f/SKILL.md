---
id: "9a47afa4-1eb7-54ca-9f58-b9ce7b96111f"
name: "自定义请求指纹器实现"
description: "实现并配置自定义 RequestFingerprinter，用于按需纳入请求头或 URL 片段等字段计算请求指纹，接入 Scrapy 去重流程。适用于默认指纹忽略关键请求头导致去重不准确，或需要按 URL/特定 header 定制指纹的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "fingerprinting"
  - "去重"
  - "REQUEST_FINGERPRINTER_CLASS"
triggers:
  - "默认指纹忽略关键请求头导致误去重"
  - "需要按 URL 或特定 header 定制指纹"
  - "需要纳入 URL 片段计算指纹"
examples:
  - input: "需要将请求头 X-ID 纳入指纹"
    output: "REQUEST_FINGERPRINTER_CLASS = \"my_project.utils.RequestFingerprinter\"，类中 fingerprint 返回 fingerprint(request, include_headers=[\"X-ID\"])"
    notes: "复用默认 fingerprint 工具并指定 include_headers"
  - input: "仅按 URL 计算指纹，不做规范化"
    output: "自定义 RequestFingerprinter，使用 WeakKeyDictionary 缓存，对 request.url 做 sha1 摘要"
    notes: "完全自定义逻辑时须用 WeakKeyDictionary 缓存"
---

# 自定义请求指纹器实现

实现并配置自定义 RequestFingerprinter，用于按需纳入请求头或 URL 片段等字段计算请求指纹，接入 Scrapy 去重流程。适用于默认指纹忽略关键请求头导致去重不准确，或需要按 URL/特定 header 定制指纹的场景。

## Prompt

当默认请求指纹忽略关键请求头或片段导致误去重时，实现自定义 RequestFingerprinter 并接入 Scrapy。步骤：1) 明确需要纳入指纹的字段（如特定 header、URL 片段）；2) 优先复用 scrapy.utils.request.fingerprint()，通过 include_headers 传入需纳入的 header 列表，通过 keep_fragments=True 纳入 URL 片段；3) 若需完全自定义逻辑，使用 WeakKeyDictionary 缓存指纹以避免重复计算并防止请求对象长期驻留内存；4) 在 settings 中通过 REQUEST_FINGERPRINTER_CLASS 指向自定义类；5) 如需按请求覆盖指纹，可从 request.meta 读取指纹并回退到默认 fingerprint()。

## Objective

按业务需要定制请求指纹计算逻辑并接入 Scrapy 去重流程
## Applicable Signals

- 默认指纹忽略关键请求头导致误去重
- 需要按 URL 或特定 header 定制指纹
- 需要纳入 URL 片段计算指纹

## Contraindications

- 仅需默认去重行为
- 无法确定指纹字段的业务含义

## Intervention Moves

- 复用 scrapy.utils.request.fingerprint() 并通过 include_headers 纳入指定 header
- 通过 keep_fragments=True 纳入 URL 片段
- 自定义逻辑时使用 WeakKeyDictionary 缓存指纹
- 在 settings 中设置 REQUEST_FINGERPRINTER_CLASS 指向自定义类
- 从 request.meta 读取指纹并回退到默认 fingerprint()

## Workflow Steps

- 确定需纳入指纹的字段（header、URL 片段等）
- 优先复用 scrapy.utils.request.fingerprint()，传入 include_headers 或 keep_fragments
- 如需完全自定义，使用 WeakKeyDictionary 缓存指纹
- 在 settings 中配置 REQUEST_FINGERPRINTER_CLASS
- 如需按请求覆盖，从 request.meta 读取并回退默认逻辑

## Constraints

- 不使用 scrapy.utils.request.fingerprint() 时必须用 WeakKeyDictionary 缓存指纹
- 缓存确保每个请求只计算一次指纹，避免每个组件重复计算
- WeakKeyDictionary 防止请求对象因缓存引用长期驻留内存

## Cautions

- 默认忽略请求头与 URL 片段，需显式开启才会纳入指纹
- 自定义指纹逻辑需保证同一请求稳定产生相同指纹

## Output Contract

- 可用的 RequestFingerprinter 类及 REQUEST_FINGERPRINTER_CLASS 配置

## Example Therapist Responses

### Example 1

- Client/Input: 需要将请求头 X-ID 纳入指纹
- Therapist/Output: REQUEST_FINGERPRINTER_CLASS = "my_project.utils.RequestFingerprinter"，类中 fingerprint 返回 fingerprint(request, include_headers=["X-ID"])
- Notes: 复用默认 fingerprint 工具并指定 include_headers

### Example 2

- Client/Input: 仅按 URL 计算指纹，不做规范化
- Therapist/Output: 自定义 RequestFingerprinter，使用 WeakKeyDictionary 缓存，对 request.url 做 sha1 摘要
- Notes: 完全自定义逻辑时须用 WeakKeyDictionary 缓存

## Triggers

- 默认指纹忽略关键请求头导致误去重
- 需要按 URL 或特定 header 定制指纹
- 需要纳入 URL 片段计算指纹

## Examples

### Example 1

Input:

  需要将请求头 X-ID 纳入指纹

Output:

  REQUEST_FINGERPRINTER_CLASS = "my_project.utils.RequestFingerprinter"，类中 fingerprint 返回 fingerprint(request, include_headers=["X-ID"])

Notes:

  复用默认 fingerprint 工具并指定 include_headers

### Example 2

Input:

  仅按 URL 计算指纹，不做规范化

Output:

  自定义 RequestFingerprinter，使用 WeakKeyDictionary 缓存，对 request.url 做 sha1 摘要

Notes:

  完全自定义逻辑时须用 WeakKeyDictionary 缓存
