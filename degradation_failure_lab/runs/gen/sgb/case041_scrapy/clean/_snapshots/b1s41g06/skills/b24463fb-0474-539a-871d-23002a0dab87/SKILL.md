---
id: "b24463fb-0474-539a-871d-23002a0dab87"
name: "下载器中间件 process_exception 返回值契约"
description: "规定 Scrapy 下载器中间件 process_exception 的合法返回值及其链式后果：返回 None 继续传播异常给后续中间件直至默认处理，返回 Response 启动 process_response 链并跳过其余 process_exception。用于实现或审查下载异常恢复逻辑。"
version: "0.1.0"
tags:
  - "scrapy"
  - "downloader-middleware"
  - "process_exception"
  - "exception-handling"
  - "return-value-contract"
triggers:
  - "需要实现或校验 process_exception 方法"
  - "需要判断异常返回 None 或 Response 时的链式行为"
examples:
  - input: "process_exception 捕获异常后希望交由后续中间件继续处理"
    output: "返回 None，异常继续传递给后续中间件的 process_exception，直至默认异常处理"
    notes: "None 表示不拦截，继续传播"
  - input: "process_exception 希望用自定义响应恢复该请求"
    output: "返回 Response 对象，启动 process_response 链并跳过其余 process_exception"
    notes: "Response 表示恢复并转入响应处理"
---

# 下载器中间件 process_exception 返回值契约

规定 Scrapy 下载器中间件 process_exception 的合法返回值及其链式后果：返回 None 继续传播异常给后续中间件直至默认处理，返回 Response 启动 process_response 链并跳过其余 process_exception。用于实现或审查下载异常恢复逻辑。

## Prompt

当需要实现或校验下载器中间件的 process_exception 方法时，依据返回值契约判断行为：process_exception 只能返回 None、Response 对象或 Request 对象。返回 None 表示继续将异常传递给后续已安装中间件的 process_exception，直至无中间件剩余并由默认异常处理接管；返回 Response 对象则启动已安装中间件的 process_response 方法链，且不再调用其他中间件的 process_exception。据此给出符合契约的实现或审查结论。

## Objective

明确 process_exception 的返回值契约与异常传播行为
## Applicable Signals

- 编写或审查下载器中间件的 process_exception 钩子
- 需要理解异常在中间件链中的传播与恢复路径

## Contraindications

- 处理正常响应处理逻辑
- 处理请求发起阶段逻辑

## Intervention Moves

- 确认 process_exception 的合法返回值为 None、Response 或 Request
- 返回 None 时继续执行后续中间件的 process_exception，直至默认异常处理
- 返回 Response 时启动 process_response 链并跳过其余 process_exception

## Workflow Steps

- 判断当前场景是否属于 process_exception 异常处理
- 根据期望行为选择返回值：None 继续传播异常，Response 触发 process_response 链
- 确认返回 Response 后不再调用其他中间件的 process_exception
- 输出符合返回值契约的实现或审查结论

## Constraints

- process_exception 只能返回 None、Response 对象或 Request 对象
- 返回 Response 后不得再调用其他中间件的 process_exception

## Cautions

- 返回 None 并不终止异常，异常会继续沿中间件链传播直至默认处理

## Output Contract

- 符合返回值契约的 process_exception 实现或审查结论

## Example Therapist Responses

### Example 1

- Client/Input: process_exception 捕获异常后希望交由后续中间件继续处理
- Therapist/Output: 返回 None，异常继续传递给后续中间件的 process_exception，直至默认异常处理
- Notes: None 表示不拦截，继续传播

### Example 2

- Client/Input: process_exception 希望用自定义响应恢复该请求
- Therapist/Output: 返回 Response 对象，启动 process_response 链并跳过其余 process_exception
- Notes: Response 表示恢复并转入响应处理

## Triggers

- 需要实现或校验 process_exception 方法
- 需要判断异常返回 None 或 Response 时的链式行为

## Examples

### Example 1

Input:

  process_exception 捕获异常后希望交由后续中间件继续处理

Output:

  返回 None，异常继续传递给后续中间件的 process_exception，直至默认异常处理

Notes:

  None 表示不拦截，继续传播

### Example 2

Input:

  process_exception 希望用自定义响应恢复该请求

Output:

  返回 Response 对象，启动 process_response 链并跳过其余 process_exception

Notes:

  Response 表示恢复并转入响应处理
