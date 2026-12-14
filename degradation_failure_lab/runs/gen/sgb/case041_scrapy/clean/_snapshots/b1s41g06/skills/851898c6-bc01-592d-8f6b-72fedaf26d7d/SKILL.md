---
id: "851898c6-bc01-592d-8f6b-72fedaf26d7d"
name: "FormRequest 表单提交与登录模拟"
description: "使用 FormRequest 或 FormRequest.from_response() 构造携带表单数据的请求：直接 POST 表单数据，或在登录页自动预填隐藏字段并仅覆盖用户名/密码等少量字段。适用于需要提交表单或模拟登录的抓取场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "FormRequest"
  - "表单提交"
  - "登录模拟"
  - "请求构造"
triggers:
  - "需要向表单 action 地址 POST 数据"
  - "登录页含隐藏字段需自动预填并覆盖凭据"
  - "需要模拟用户登录提交表单"
examples:
  - input: "需要向表单 action 地址提交 name 与 age 字段"
    output: "return [FormRequest(url=\"http://www.example.com/post/action\", formdata={\"name\": \"John Doe\", \"age\": \"27\"}, callback=self.after_post)]"
    notes: "直接构造 FormRequest 提交已知字段"
  - input: "登录页含隐藏字段，需自动预填并覆盖用户名密码"
    output: "使用 FormRequest.from_response() 自动预填隐藏字段，仅覆盖用户名与密码字段"
    notes: "模拟用户登录"
---

# FormRequest 表单提交与登录模拟

使用 FormRequest 或 FormRequest.from_response() 构造携带表单数据的请求：直接 POST 表单数据，或在登录页自动预填隐藏字段并仅覆盖用户名/密码等少量字段。适用于需要提交表单或模拟登录的抓取场景。

## Prompt

当需要向表单 action 地址提交数据，或登录页含隐藏字段需自动预填并覆盖凭据时，使用本技能构造 FormRequest。

执行要点：
1. 明确目标表单的 action 地址与需要提交的字段。
2. 若字段已知且无需预填，直接构造 FormRequest(url=..., formdata={...}, callback=...)。
3. 若页面含隐藏字段（如会话数据、认证令牌），使用 FormRequest.from_response() 自动预填，仅覆盖用户名、密码等少量字段。
4. 为请求绑定 callback 处理响应。
5. 返回 FormRequest 列表。

不要用于纯 JSON API 请求（应使用 JsonRequest），也不要用于无需表单字段的普通 GET 抓取。

## Objective

构造携带表单数据的请求并正确预填/覆盖表单字段
## Applicable Signals

- 需要向表单 action 地址 POST 数据
- 登录页含隐藏字段需自动预填并覆盖凭据

## Contraindications

- 目标为纯 JSON API 请求（应使用 JsonRequest）
- 无需表单字段的普通 GET 抓取

## Intervention Moves

- 直接构造 FormRequest 并传入 formdata 与 callback
- 使用 FormRequest.from_response() 自动预填隐藏字段
- 仅覆盖用户名、密码等少量字段

## Workflow Steps

- 确定目标表单的 action 地址与需提交字段
- 若字段已知且无需预填，直接构造 FormRequest(url, formdata, callback)
- 若页面含隐藏字段，使用 FormRequest.from_response() 自动预填并仅覆盖凭据等少量字段
- 为请求绑定 callback 处理响应
- 返回 FormRequest 列表

## Constraints

- 表单请求应绑定 callback 以处理响应
- 使用 from_response() 时仅覆盖必要字段，保留自动预填的隐藏字段

## Cautions

- 登录页隐藏字段（会话数据、认证令牌）需保留，不可全部覆盖

## Output Contract

- 返回携带正确 formdata 的 FormRequest 列表并绑定回调

## Example Therapist Responses

### Example 1

- Client/Input: 需要向表单 action 地址提交 name 与 age 字段
- Therapist/Output: return [FormRequest(url="http://www.example.com/post/action", formdata={"name": "John Doe", "age": "27"}, callback=self.after_post)]
- Notes: 直接构造 FormRequest 提交已知字段

### Example 2

- Client/Input: 登录页含隐藏字段，需自动预填并覆盖用户名密码
- Therapist/Output: 使用 FormRequest.from_response() 自动预填隐藏字段，仅覆盖用户名与密码字段
- Notes: 模拟用户登录

## Triggers

- 需要向表单 action 地址 POST 数据
- 登录页含隐藏字段需自动预填并覆盖凭据
- 需要模拟用户登录提交表单

## Examples

### Example 1

Input:

  需要向表单 action 地址提交 name 与 age 字段

Output:

  return [FormRequest(url="http://www.example.com/post/action", formdata={"name": "John Doe", "age": "27"}, callback=self.after_post)]

Notes:

  直接构造 FormRequest 提交已知字段

### Example 2

Input:

  登录页含隐藏字段，需自动预填并覆盖用户名密码

Output:

  使用 FormRequest.from_response() 自动预填隐藏字段，仅覆盖用户名与密码字段

Notes:

  模拟用户登录
