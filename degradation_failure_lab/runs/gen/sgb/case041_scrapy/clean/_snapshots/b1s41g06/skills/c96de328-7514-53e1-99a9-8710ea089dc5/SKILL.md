---
id: "c96de328-7514-53e1-99a9-8710ea089dc5"
name: "Scrapy Request 构造与回调数据传递"
description: "构造 scrapy.Request 时正确设置 url、encoding、priority、dont_filter、errback、flags、cb_kwargs 等参数，并通过 cb_kwargs 向回调函数传递附加数据；适用于需要精细控制请求行为或向回调传参的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "cb_kwargs"
  - "cookies"
  - "api_configuration"
triggers:
  - "需要设置请求优先级或跳过去重"
  - "需要向回调函数传递额外数据"
  - "需要为请求指定编码或标志"
examples:
  - input: "需要向回调传递分类信息并提高请求优先级"
    output: "scrapy.Request(url=url, callback=self.parse, cb_kwargs={'category': 'news'}, priority=10)"
    notes: "cb_kwargs 内容作为关键字参数传入回调"
  - input: "需要为请求设置 Cookie"
    output: "scrapy.Request(url=url, cookies={'session': 'abc'})"
    notes: "使用 Request.cookies 而非 Cookie 头"
---

# Scrapy Request 构造与回调数据传递

构造 scrapy.Request 时正确设置 url、encoding、priority、dont_filter、errback、flags、cb_kwargs 等参数，并通过 cb_kwargs 向回调函数传递附加数据；适用于需要精细控制请求行为或向回调传参的场景。

## Prompt

在构造 scrapy.Request 时，按需显式设置以下参数：url（必填）、encoding（默认 'utf-8'，用于 URL 百分号编码及将字符串 body 转为 bytes）、priority（默认 0）、dont_filter（默认 False）、errback（默认 None）、flags（用于日志等用途的列表）、cb_kwargs（传给回调的关键字参数字典）。当需要向回调函数传递附加数据时，使用 cb_kwargs 字典而非全局状态。若需为请求设置 Cookie，使用 Request.cookies 参数（支持 dict 或 dict 列表），不要依赖 Cookie 头，因为 CookiesMiddleware 不识别通过 Cookie 头设置的 Cookie。

## Objective

正确构造 Request 对象并管理回调参数传递
## Applicable Signals

- 需要设置请求优先级或跳过去重
- 需要向回调函数传递额外数据
- 需要为请求指定编码或标志

## Contraindications

- 仅需默认 GET 请求且无附加参数
- 需要设置 Cookie 时应改用 Request.cookies 参数而非 Cookie 头

## Intervention Moves

- 显式设置 priority 控制调度顺序
- 设置 dont_filter=True 跳过重复过滤
- 通过 cb_kwargs 字典向回调传递附加数据
- 通过 errback 指定异常处理回调
- 通过 flags 标记请求用于日志等用途
- 通过 encoding 指定请求编码（默认 'utf-8'）
- 需要设置 Cookie 时使用 Request.cookies 参数

## Workflow Steps

- 确定请求 url 及是否需要自定义 encoding
- 按需设置 priority、dont_filter、flags
- 将需传给回调的附加数据组织为 cb_kwargs 字典
- 按需设置 errback 处理请求异常
- 如需 Cookie，通过 Request.cookies 传入 dict 或 dict 列表
- 构造 Request 并确认回调可通过 cb_kwargs 接收附加数据

## Constraints

- cb_kwargs 必须是 dict，其内容作为关键字参数传给回调
- encoding 默认 'utf-8'，用于 URL 百分号编码及字符串 body 转 bytes
- priority 默认 0，dont_filter 默认 False，errback 默认 None
- 通过 Cookie 头设置的 Cookie 不被 CookiesMiddleware 识别

## Cautions

- 通过 Cookie 头设置 Cookie 是已知限制，应改用 Request.cookies 参数

## Output Contract

- 一个配置正确的 Request 对象，回调可通过 cb_kwargs 接收附加数据

## Example Therapist Responses

### Example 1

- Client/Input: 需要向回调传递分类信息并提高请求优先级
- Therapist/Output: scrapy.Request(url=url, callback=self.parse, cb_kwargs={'category': 'news'}, priority=10)
- Notes: cb_kwargs 内容作为关键字参数传入回调

### Example 2

- Client/Input: 需要为请求设置 Cookie
- Therapist/Output: scrapy.Request(url=url, cookies={'session': 'abc'})
- Notes: 使用 Request.cookies 而非 Cookie 头

## Triggers

- 需要设置请求优先级或跳过去重
- 需要向回调函数传递额外数据
- 需要为请求指定编码或标志

## Examples

### Example 1

Input:

  需要向回调传递分类信息并提高请求优先级

Output:

  scrapy.Request(url=url, callback=self.parse, cb_kwargs={'category': 'news'}, priority=10)

Notes:

  cb_kwargs 内容作为关键字参数传入回调

### Example 2

Input:

  需要为请求设置 Cookie

Output:

  scrapy.Request(url=url, cookies={'session': 'abc'})

Notes:

  使用 Request.cookies 而非 Cookie 头
