---
id: "c7f0c410-02b1-5f1b-a02c-d603585ea335"
name: "自定义指纹器 WeakKeyDictionary 缓存规则"
description: "在自行编写 Scrapy 请求指纹计算逻辑（未使用 scrapy.utils.request.fingerprint()）时，使用 WeakKeyDictionary 缓存每个请求的指纹，确保每个请求只计算一次指纹以节省 CPU，同时避免请求对象因缓存引用而长期驻留内存。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request-fingerprint"
  - "caching"
  - "WeakKeyDictionary"
  - "memory"
triggers:
  - "自行编写指纹计算逻辑而未使用 scrapy.utils.request.fingerprint()"
  - "实现自定义 RequestFingerprinter 类"
  - "需要为每个请求缓存指纹结果"
examples:
  - input: "自定义指纹器仅基于 URL 计算指纹"
    output: "class RequestFingerprinter:\n    cache = WeakKeyDictionary()\n\n    def fingerprint(self, request):\n        if request not in self.cache:\n            fp = sha1()\n            fp.update(to_bytes(request.url))\n            self.cache[request] = fp.digest()\n        return self.cache[request]"
    notes: "使用 WeakKeyDictionary 缓存，避免请求对象内存泄漏"
---

# 自定义指纹器 WeakKeyDictionary 缓存规则

在自行编写 Scrapy 请求指纹计算逻辑（未使用 scrapy.utils.request.fingerprint()）时，使用 WeakKeyDictionary 缓存每个请求的指纹，确保每个请求只计算一次指纹以节省 CPU，同时避免请求对象因缓存引用而长期驻留内存。

## Prompt

当你在自定义 RequestFingerprinter 中自行实现指纹计算逻辑（未调用 scrapy.utils.request.fingerprint()）时，按以下方式缓存指纹：
1. 在指纹器类上定义类属性 cache = WeakKeyDictionary()。
2. 在 fingerprint(request) 中先检查 request 是否已在 cache 中；若不在，则计算指纹并写入 cache；若已在，直接返回缓存值。
3. 确保每个请求的指纹只计算一次，供所有需要指纹的 Scrapy 组件复用。
4. 使用 WeakKeyDictionary 而非普通 dict，避免请求对象被缓存永久持有。
若直接使用内置 fingerprint() 工具函数，则无需自行实现该缓存。

## Objective

在自定义指纹器中安全高效地缓存指纹
## Applicable Signals

- 自定义指纹器未使用内置 fingerprint() 工具函数
- 需要避免重复计算指纹以节省 CPU
- 需要防止请求对象因缓存引用而无法释放

## Contraindications

- 直接使用内置 scrapy.utils.request.fingerprint() 工具函数时无需此规则

## Intervention Moves

- 在指纹器类上声明 cache = WeakKeyDictionary()
- 在 fingerprint() 中先查缓存，未命中则计算并写入
- 返回缓存中的指纹值

## Workflow Steps

- 确认自定义指纹逻辑未调用 scrapy.utils.request.fingerprint()
- 在指纹器类上定义 cache = WeakKeyDictionary()
- 在 fingerprint(request) 中检查 request 是否在 cache 中
- 未命中时计算指纹并存入 cache
- 返回 cache 中的指纹值

## Constraints

- 必须使用 WeakKeyDictionary 作为缓存容器
- 缓存应保证每个请求的指纹只计算一次

## Cautions

- 使用普通 dict 缓存会导致请求对象长期驻留内存
- 不使用缓存会导致每个需要指纹的组件重复计算，浪费 CPU

## Output Contract

- 带 WeakKeyDictionary 缓存的指纹器实现，每个请求指纹只计算一次且不造成请求对象内存泄漏

## Example Therapist Responses

### Example 1

- Client/Input: 自定义指纹器仅基于 URL 计算指纹
- Therapist/Output: class RequestFingerprinter:
    cache = WeakKeyDictionary()

    def fingerprint(self, request):
        if request not in self.cache:
            fp = sha1()
            fp.update(to_bytes(request.url))
            self.cache[request] = fp.digest()
        return self.cache[request]
- Notes: 使用 WeakKeyDictionary 缓存，避免请求对象内存泄漏

## Triggers

- 自行编写指纹计算逻辑而未使用 scrapy.utils.request.fingerprint()
- 实现自定义 RequestFingerprinter 类
- 需要为每个请求缓存指纹结果

## Examples

### Example 1

Input:

  自定义指纹器仅基于 URL 计算指纹

Output:

  class RequestFingerprinter:
      cache = WeakKeyDictionary()
  
      def fingerprint(self, request):
          if request not in self.cache:
              fp = sha1()
              fp.update(to_bytes(request.url))
              self.cache[request] = fp.digest()
          return self.cache[request]

Notes:

  使用 WeakKeyDictionary 缓存，避免请求对象内存泄漏
