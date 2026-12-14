---
id: "528f4659-d967-5991-9fdb-ae607e7fb23c"
name: "主机名正则匹配判定"
description: "使用 FormRequest 或 FormRequest.from_response() 构造携带表单数据的请求：直接 POST 表单数据，或在登录页自动预填隐藏字段并仅覆盖用户名/密码等少量字段；可用 formname/formid/formxpath/formcss/formnumber 选择目标表单，用 formdata 覆盖或排除字段，用 clickdata/dont_click 控制提交控件。适用于需要提交表单或模拟登录的抓取场景。"
version: "0.1.1"
tags:
  - "scrapy"
  - "FormRequest"
  - "from_response"
  - "表单提交"
  - "登录模拟"
triggers:
  - "需要判断单个请求是否属于允许域名"
  - "处理 javascript 等无主机名链接"
  - "在 should_follow 阶段做站内判定"
examples:
  - input: "响应包含登录表单，需覆盖用户名字段并提交"
    output: "FormRequest.from_response(response, formdata={'username': 'user'}, clickdata={'type': 'submit'})"
    notes: "formdata 覆盖字段，clickdata 指定提交按钮"
---

# 主机名正则匹配判定

使用 FormRequest 或 FormRequest.from_response() 构造携带表单数据的请求：直接 POST 表单数据，或在登录页自动预填隐藏字段并仅覆盖用户名/密码等少量字段；可用 formname/formid/formxpath/formcss/formnumber 选择目标表单，用 formdata 覆盖或排除字段，用 clickdata/dont_click 控制提交控件。适用于需要提交表单或模拟登录的抓取场景。

## Prompt

当响应中包含需要提交的 HTML 表单时，使用 FormRequest.from_response(response, ...) 构造请求。步骤：1) 若响应含多个表单，用 formname/formid/formxpath/formcss 或 formnumber（默认 0）定位目标表单；2) 用 formdata 覆盖表单字段值，将某字段设为 None 可将其从请求中排除；3) 用 clickdata 指定被点击控件的属性（可用 nr 指定可提交输入项的零基索引），或设 dont_click=True 不点击任何控件直接提交；4) 其余参数直接传给 FormRequest.__init__()。确认构造出的 FormRequest 携带正确的表单字段与点击控件后再提交。

## Objective

从响应中的表单正确构造并提交 FormRequest
## Applicable Signals

- 响应包含需要提交的 HTML 表单
- 需要模拟用户登录或点击提交
- 响应中存在多个表单需要选择其一

## Contraindications

- 目标页面无表单或表单由 JS 动态生成
- 仅需简单 GET 请求

## Intervention Moves

- 直接构造 FormRequest 并传入 formdata 与 callback
- 使用 FormRequest.from_response() 自动预填隐藏字段
- 仅覆盖用户名、密码等少量字段
- 用 formname/formid/formxpath/formcss/formnumber 定位目标表单
- 用 formdata 覆盖字段值，设为 None 以排除字段
- 用 clickdata 指定点击控件，或用 dont_click=True 跳过点击
- 其余参数直接传给 FormRequest.__init__()

## Workflow Steps

- 确定目标表单的 action 地址与需提交字段
- 若字段已知且无需预填，直接构造 FormRequest(url, formdata, callback)
- 若页面含隐藏字段，使用 FormRequest.from_response() 自动预填并仅覆盖凭据等少量字段
- 若存在多个表单，用 formname/formid/formxpath/formcss 或 formnumber 选择目标表单
- 用 formdata 覆盖需要修改的字段，将不需要的字段设为 None 排除
- 用 clickdata 指定被点击控件（可用 nr 指定索引），或设 dont_click=True 不点击
- 为请求绑定 callback 处理响应
- 返回 FormRequest 列表

## Constraints

- 表单请求应绑定 callback 以处理响应
- 使用 from_response() 时仅覆盖必要字段，保留自动预填的隐藏字段
- formnumber 默认为 0，即第一个表单
- formdata 中值为 None 的字段不会包含在请求中，即使表单元素中存在
- clickdata 未给出时默认模拟点击第一个可点击元素
- 其余参数直接传递给 FormRequest.__init__()

## Cautions

- 登录页隐藏字段（会话数据、认证令牌）需保留，不可全部覆盖
- 表单由 JS 动态生成时 from_response 无法正确预填充
- 多表单页面需显式选择表单，否则默认使用第一个

## Output Contract

- 构造出携带正确表单字段与点击控件的 FormRequest 对象

## Example Therapist Responses

### Example 1

- Client/Input: 响应包含登录表单，需覆盖用户名字段并提交
- Therapist/Output: FormRequest.from_response(response, formdata={'username': 'user'}, clickdata={'type': 'submit'})
- Notes: formdata 覆盖字段，clickdata 指定提交按钮

## Triggers

- 需要判断单个请求是否属于允许域名
- 处理 javascript 等无主机名链接
- 在 should_follow 阶段做站内判定

## Examples

### Example 1

Input:

  响应包含登录表单，需覆盖用户名字段并提交

Output:

  FormRequest.from_response(response, formdata={'username': 'user'}, clickdata={'type': 'submit'})

Notes:

  formdata 覆盖字段，clickdata 指定提交按钮
