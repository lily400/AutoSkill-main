---
id: "e1fa5e84-f939-50a5-836b-c34d0796e69e"
name: "下载器中间件 process_response 返回值契约"
description: "规定 Scrapy 下载器中间件 process_response 的合法返回值及各自后果：返回 Response 继续链式处理，返回 Request 中止链并重新调度下载，抛出 IgnoreRequest 触发 errback。用于编写或审查下载器中间件的响应处理逻辑。"
version: "0.1.0"
tags:
  - "scrapy"
  - "downloader_middleware"
  - "process_response"
  - "return_value_contract"
triggers:
  - "需要实现或校验 process_response 方法"
  - "需要判断返回 Response/Request/异常时的下游行为"
examples:
  - input: "process_response 返回一个全新的 Response 对象"
    output: "该响应继续交给链中下一个中间件的 process_response 处理"
    notes: "返回原响应或新响应行为一致"
  - input: "process_response 返回一个 Request 对象"
    output: "中间件链被中止，返回的请求被重新调度以便将来下载"
    notes: "与 process_request 返回 Request 行为相同"
  - input: "process_response 抛出 IgnoreRequest"
    output: "调用 Request.errback；若无代码处理则被忽略且不记录日志"
    notes: "与其他异常的日志行为不同"
---

# 下载器中间件 process_response 返回值契约

规定 Scrapy 下载器中间件 process_response 的合法返回值及各自后果：返回 Response 继续链式处理，返回 Request 中止链并重新调度下载，抛出 IgnoreRequest 触发 errback。用于编写或审查下载器中间件的响应处理逻辑。

## Prompt

在实现或审查下载器中间件的 process_response 方法时，依据返回值契约判断行为：
1) 返回 Response（可为原响应或全新响应）→ 该响应继续交给链中下一个中间件的 process_response 处理。
2) 返回 Request → 中间件链被中止，返回的请求被重新调度以便将来下载（与 process_request 返回 Request 的行为一致）。
3) 抛出 IgnoreRequest → 调用该请求的 errback（Request.errback）；若无代码处理该异常，则被忽略且不记录日志（与其他异常不同）。
确认方法签名接收 request（发起该响应的请求）与 response（正在处理的响应）两个参数。

## Objective

明确 process_response 的返回值契约与链式行为
## Applicable Signals

- 编写或审查下载器中间件的 process_response 实现
- 需要确定返回 Response、Request 或抛出 IgnoreRequest 后的链式后果

## Contraindications

- 处理 process_request 阶段逻辑
- 处理 process_exception 阶段逻辑

## Intervention Moves

- 返回 Response 时确认其继续进入下一中间件的 process_response
- 返回 Request 时确认链被中止且请求被重新调度下载
- 抛出 IgnoreRequest 时确认触发 Request.errback，未被处理则静默忽略

## Workflow Steps

- 确认方法签名为 process_response(request, response)
- 判断返回值类型：Response、Request 或抛出 IgnoreRequest
- 按返回值类型推导下游链式行为
- 校验实现是否符合对应契约

## Constraints

- process_response 只能返回 Response、返回 Request 或抛出 IgnoreRequest
- 返回 Request 会中止中间件链并重新调度下载
- 抛出的 IgnoreRequest 若无处理则被忽略且不记录日志

## Cautions

- 返回 Request 的行为与 process_request 返回 Request 一致，勿混淆阶段
- IgnoreRequest 的静默忽略特性与其他异常不同，排查时需注意

## Output Contract

- 符合返回值契约的 process_response 实现或审查结论

## Example Therapist Responses

### Example 1

- Client/Input: process_response 返回一个全新的 Response 对象
- Therapist/Output: 该响应继续交给链中下一个中间件的 process_response 处理
- Notes: 返回原响应或新响应行为一致

### Example 2

- Client/Input: process_response 返回一个 Request 对象
- Therapist/Output: 中间件链被中止，返回的请求被重新调度以便将来下载
- Notes: 与 process_request 返回 Request 行为相同

### Example 3

- Client/Input: process_response 抛出 IgnoreRequest
- Therapist/Output: 调用 Request.errback；若无代码处理则被忽略且不记录日志
- Notes: 与其他异常的日志行为不同

## Triggers

- 需要实现或校验 process_response 方法
- 需要判断返回 Response/Request/异常时的下游行为

## Examples

### Example 1

Input:

  process_response 返回一个全新的 Response 对象

Output:

  该响应继续交给链中下一个中间件的 process_response 处理

Notes:

  返回原响应或新响应行为一致

### Example 2

Input:

  process_response 返回一个 Request 对象

Output:

  中间件链被中止，返回的请求被重新调度以便将来下载

Notes:

  与 process_request 返回 Request 行为相同

### Example 3

Input:

  process_response 抛出 IgnoreRequest

Output:

  调用 Request.errback；若无代码处理则被忽略且不记录日志

Notes:

  与其他异常的日志行为不同
