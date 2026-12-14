---
id: "0dceeac8-4b32-5d3f-965f-633a4e6fcd8a"
name: "Request.meta 特殊键配置参考"
description: "列举 Scrapy Request.meta 支持的特殊键（如 bindaddress、download_timeout、max_retry_times、proxy、dont_retry 等）及其用途，供在构造请求时查阅并正确设置元数据。"
version: "0.1.0"
tags:
  - "scrapy"
  - "request"
  - "meta"
  - "reference"
triggers:
  - "需要为请求设置超时、代理、重试或绑定地址等元数据"
  - "不确定某个 meta 键的准确名称或作用"
examples:
  - input: "需要为请求指定出口 IP 地址"
    output: "在 Request.meta 中设置 bindaddress 键为对应 IP"
    notes: "bindaddress 表示执行请求时使用的出口 IP 地址"
  - input: "需要为单个请求设置下载超时"
    output: "在 Request.meta 中设置 download_timeout 键"
    notes: "download_timeout 属于 Request.meta 特殊键之一"
---

# Request.meta 特殊键配置参考

列举 Scrapy Request.meta 支持的特殊键（如 bindaddress、download_timeout、max_retry_times、proxy、dont_retry 等）及其用途，供在构造请求时查阅并正确设置元数据。

## Prompt

当需要为 Scrapy 请求配置超时、代理、重试、绑定地址等元数据，或不确定某个 meta 键的准确名称或作用时，查阅本参考清单，确认键名与用途后，在构造 Request 时通过 meta 参数设置对应键值。仅用于键名与用途查阅，不涉及中间件实现或指纹算法编写。

## Objective

提供 Request.meta 特殊键的权威清单与用途说明，指导请求元数据配置
## Applicable Signals

- 构造 Request 时需要附加下载行为控制参数
- 需要确认 meta 键的准确拼写或语义

## Contraindications

- 需要实现自定义下载器中间件逻辑
- 需要编写请求指纹算法

## Intervention Moves

- 从清单中定位所需 meta 键
- 确认该键的用途与所属组件
- 在 Request 的 meta 字典中设置对应键值

## Workflow Steps

- 识别请求需要控制的下载行为（如超时、代理、重试、绑定地址）
- 在 Request.meta 特殊键清单中查找对应键名
- 确认键的用途后，在构造 Request 时通过 meta 参数设置该键值

## Constraints

- 仅作为键名与用途的查阅参考，不提供执行流程或代码逻辑
- 键的最终行为由对应组件（如下载器中间件、AutoThrottle）解释

## Cautions

- 部分键（如 proxy、dont_retry、download_timeout）由特定中间件或设置解释，需确认相关组件已启用

## Output Contract

- 选定并正确设置所需的 Request.meta 键值

## Example Therapist Responses

### Example 1

- Client/Input: 需要为请求指定出口 IP 地址
- Therapist/Output: 在 Request.meta 中设置 bindaddress 键为对应 IP
- Notes: bindaddress 表示执行请求时使用的出口 IP 地址

### Example 2

- Client/Input: 需要为单个请求设置下载超时
- Therapist/Output: 在 Request.meta 中设置 download_timeout 键
- Notes: download_timeout 属于 Request.meta 特殊键之一

## Triggers

- 需要为请求设置超时、代理、重试或绑定地址等元数据
- 不确定某个 meta 键的准确名称或作用

## Examples

### Example 1

Input:

  需要为请求指定出口 IP 地址

Output:

  在 Request.meta 中设置 bindaddress 键为对应 IP

Notes:

  bindaddress 表示执行请求时使用的出口 IP 地址

### Example 2

Input:

  需要为单个请求设置下载超时

Output:

  在 Request.meta 中设置 download_timeout 键

Notes:

  download_timeout 属于 Request.meta 特殊键之一
