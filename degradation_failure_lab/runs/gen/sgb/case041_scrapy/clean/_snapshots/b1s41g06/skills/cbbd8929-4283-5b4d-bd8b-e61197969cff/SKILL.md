---
id: "cbbd8929-4283-5b4d-bd8b-e61197969cff"
name: "Offsite 请求域名过滤"
description: "在请求调度阶段基于 spider 允许域名正则判断请求是否属于站内，非站内请求应被忽略。用于配置或实现 OffsiteMiddleware 的域名过滤逻辑。"
version: "0.1.0"
tags:
  - "scrapy"
  - "offsite"
  - "域名过滤"
  - "请求调度"
  - "IgnoreRequest"
triggers:
  - "需要限制爬虫只抓取指定域名"
  - "实现或调试 OffsiteMiddleware 的请求过滤"
  - "请求进入调度阶段需要判断是否站内"
---

# Offsite 请求域名过滤

在请求调度阶段基于 spider 允许域名正则判断请求是否属于站内，非站内请求应被忽略。用于配置或实现 OffsiteMiddleware 的域名过滤逻辑。

## Prompt

在 spider 打开时构建允许域名正则（host_regex），在请求被调度时（request_scheduled）对每个请求执行域名过滤：解析请求主机名，用 host_regex 匹配判断是否站内；站内请求继续调度，站外请求应被忽略（IgnoreRequest）。主机名可能为空（如 javascript 链接），此时按不匹配处理。

## Objective

在请求调度阶段过滤掉不属于允许域名的站外请求
## Applicable Signals

- 需要限制爬虫只抓取指定域名
- 实现或调试 OffsiteMiddleware 的请求过滤
- 请求进入调度阶段需要判断是否站内

## Contraindications

- 需要跨域抓取且未配置 allowed_domains
- 仅需在下载后处理响应内容

## Intervention Moves

- 在 spider_opened 阶段调用 get_host_regex 构建 host_regex
- 在 request_scheduled 阶段调用 process_request 处理请求
- 用 should_follow 解析请求主机名并匹配 host_regex
- 对不匹配的站外请求触发忽略

## Workflow Steps

- spider 打开时（spider_opened）基于 spider 允许域名构建 host_regex
- 请求被调度时（request_scheduled）对请求执行 process_request
- 解析请求主机名（hostname 可能为 None，如 javascript 链接，按空串处理）
- 用 host_regex.search(host) 判断是否站内
- 站内请求继续调度，站外请求被忽略（IgnoreRequest）

## Constraints

- 域名判断依赖 spider 的允许域名配置
- 主机名为空时视为不匹配

## Cautions

- hostname 可能为 None（如 javascript 链接），需按空串处理避免异常
- 仅过滤调度阶段请求，不处理响应内容

## Output Contract

- 站外请求被 IgnoreRequest 忽略，站内请求继续调度

## Triggers

- 需要限制爬虫只抓取指定域名
- 实现或调试 OffsiteMiddleware 的请求过滤
- 请求进入调度阶段需要判断是否站内
