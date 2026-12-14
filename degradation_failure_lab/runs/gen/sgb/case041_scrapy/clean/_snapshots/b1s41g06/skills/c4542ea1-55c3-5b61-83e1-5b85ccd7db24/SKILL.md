---
id: "c4542ea1-55c3-5b61-83e1-5b85ccd7db24"
name: "自定义 Scrapy 请求指纹器实现"
description: "实现并配置 Scrapy 自定义请求指纹器组件，通过 fingerprint(request) 返回唯一标识请求的 bytes，用于去重与过滤。当默认指纹（URL 规范化 + method + body 的 SHA1）不满足去重需求时使用。"
version: "0.1.0"
tags:
  - "scrapy"
  - "请求指纹"
  - "去重"
  - "REQUEST_FINGERPRINTER_CLASS"
  - "fingerprint"
triggers:
  - "默认指纹无法区分或误判等价 URL"
  - "需要忽略会话 cookie 等随机成分参与指纹"
  - "需要按业务规则定制去重键"
examples:
  - input: "两个 URL 仅查询参数顺序不同：http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111"
    output: "默认指纹经 canonicalize_url 规范化后对两者生成相同指纹，识别为等价资源"
    notes: "说明默认指纹已处理参数顺序差异"
  - input: "仅对已认证用户可访问的页面，会话 id 存于 cookie 中，为 HTTP 请求引入随机成分"
    output: "自定义 fingerprint() 忽略会话 cookie 等随机成分，使同一资源得到稳定指纹"
    notes: "需在自定义实现中显式排除随机成分"
---

# 自定义 Scrapy 请求指纹器实现

实现并配置 Scrapy 自定义请求指纹器组件，通过 fingerprint(request) 返回唯一标识请求的 bytes，用于去重与过滤。当默认指纹（URL 规范化 + method + body 的 SHA1）不满足去重需求时使用。

## Prompt

当默认请求指纹无法正确识别等价资源或误判去重时，按以下步骤实现自定义指纹器：
1. 确认默认指纹（canonicalize_url(request.url) + request.method + request.body 的 SHA1）为何不满足需求，例如等价 URL 参数顺序不同、会话 cookie 引入随机成分。
2. 编写指纹器类，实现 fingerprint(self, request) 方法，返回唯一标识该请求的 bytes 对象。
3. 在 fingerprint() 中可复用 scrapy.utils.request.fingerprint() 及其参数处理常见场景，或自行规范化 URL、忽略随机成分（如会话 cookie）。
4. 通过 REQUEST_FINGERPRINTER_CLASS 设置（类或其导入路径）注册自定义指纹器，默认值为 scrapy.utils.request.RequestFingerprinter。
5. 验证指纹器生效：确认等价资源得到相同指纹、不同资源得到不同指纹，且去重行为符合预期。
注意遵守请求指纹限制（Request fingerprint restrictions）。

## Objective

为 Scrapy 请求构建可定制的唯一指纹，以正确识别等价资源并支持去重
## Applicable Signals

- 默认指纹无法区分或误判等价 URL
- 需要忽略会话 cookie 等随机成分参与指纹
- 需要按业务规则定制去重键

## Contraindications

- 默认指纹已满足去重需求
- 仅需调整下载中间件而非指纹逻辑

## Intervention Moves

- 分析默认指纹（URL 规范化 + method + body 的 SHA1）的不足
- 实现 fingerprint(self, request) 返回 bytes
- 复用 scrapy.utils.request.fingerprint() 或自行规范化 URL、忽略随机成分
- 通过 REQUEST_FINGERPRINTER_CLASS 注册自定义指纹器
- 验证等价资源指纹一致、不同资源指纹不同

## Workflow Steps

- 确认默认指纹不满足去重需求的具体原因
- 编写实现 fingerprint(self, request)->bytes 的指纹器类
- 在 fingerprint() 中复用 scrapy.utils.request.fingerprint() 或自定义规范化逻辑
- 通过 REQUEST_FINGERPRINTER_CLASS 设置注册指纹器类或其导入路径
- 验证指纹器生效并符合去重预期

## Constraints

- fingerprint() 必须返回 bytes 对象
- 指纹器须遵守请求指纹限制（Request fingerprint restrictions）
- REQUEST_FINGERPRINTER_CLASS 接受类或其导入路径

## Cautions

- 默认指纹基于 canonicalize_url 的 URL、method 与 body 的 SHA1，忽略会话 cookie 等随机成分需在自定义实现中显式处理

## Output Contract

- 一个实现 fingerprint(request)->bytes 的指纹器类，并通过 REQUEST_FINGERPRINTER_CLASS 正确配置生效

## Example Therapist Responses

### Example 1

- Client/Input: 两个 URL 仅查询参数顺序不同：http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111
- Therapist/Output: 默认指纹经 canonicalize_url 规范化后对两者生成相同指纹，识别为等价资源
- Notes: 说明默认指纹已处理参数顺序差异

### Example 2

- Client/Input: 仅对已认证用户可访问的页面，会话 id 存于 cookie 中，为 HTTP 请求引入随机成分
- Therapist/Output: 自定义 fingerprint() 忽略会话 cookie 等随机成分，使同一资源得到稳定指纹
- Notes: 需在自定义实现中显式排除随机成分

## Triggers

- 默认指纹无法区分或误判等价 URL
- 需要忽略会话 cookie 等随机成分参与指纹
- 需要按业务规则定制去重键

## Examples

### Example 1

Input:

  两个 URL 仅查询参数顺序不同：http://www.example.com/query?id=111&cat=222 与 http://www.example.com/query?cat=222&id=111

Output:

  默认指纹经 canonicalize_url 规范化后对两者生成相同指纹，识别为等价资源

Notes:

  说明默认指纹已处理参数顺序差异

### Example 2

Input:

  仅对已认证用户可访问的页面，会话 id 存于 cookie 中，为 HTTP 请求引入随机成分

Output:

  自定义 fingerprint() 忽略会话 cookie 等随机成分，使同一资源得到稳定指纹

Notes:

  需在自定义实现中显式排除随机成分
