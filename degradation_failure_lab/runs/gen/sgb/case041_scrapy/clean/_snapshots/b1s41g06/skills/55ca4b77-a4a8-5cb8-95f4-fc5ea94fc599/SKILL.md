---
id: "55ca4b77-a4a8-5cb8-95f4-fc5ea94fc599"
name: "Scrapy 响应选择器快捷提取"
description: "在已获得的 TextResponse 响应对象上，通过 css/xpath/jmespath 快捷方法直接执行选择器查询，返回 SelectorList 供字段提取或链接定位使用。适用于已持有响应、需要按 CSS/XPath/JMESPath 定位页面元素的解析阶段。"
version: "0.1.0"
tags:
  - "scrapy"
  - "response"
  - "selector"
  - "css"
  - "xpath"
  - "jmespath"
triggers:
  - "已持有 TextResponse 对象需要提取数据"
  - "需要按 CSS 或 XPath 定位页面元素"
  - "需要以 JMESPath 查询 JSON 结构"
examples:
  - input: "response.css('p')"
    output: "返回匹配 p 元素的 SelectorList"
    notes: "等价于 response.selector.css('p')"
  - input: "response.xpath('//p')"
    output: "返回匹配 //p 的 SelectorList"
    notes: "等价于 response.selector.xpath('//p')"
  - input: "response.jmespath('object.[*]')"
    output: "返回 JMESPath 查询结果"
    notes: "等价于 response.selector.jmespath('object.[*]')"
---

# Scrapy 响应选择器快捷提取

在已获得的 TextResponse 响应对象上，通过 css/xpath/jmespath 快捷方法直接执行选择器查询，返回 SelectorList 供字段提取或链接定位使用。适用于已持有响应、需要按 CSS/XPath/JMESPath 定位页面元素的解析阶段。

## Prompt

当已持有 TextResponse 响应对象并需要提取数据或定位元素时，直接调用响应上的快捷方法执行选择器查询：response.css(query)、response.xpath(query)、response.jmespath(query)，它们分别等价于 response.selector.css/xpath/jmespath(query)。返回 SelectorList 结果供后续字段提取或链接跟进使用；若查询无匹配则返回空结果，不要臆造数据。

## Objective

在响应对象上执行选择器查询并返回匹配结果
## Applicable Signals

- 已持有 TextResponse 对象需要提取数据
- 需要按 CSS 或 XPath 定位页面元素
- 需要以 JMESPath 查询 JSON 结构

## Contraindications

- 响应非文本类型无法构建选择器
- 需要跨请求编排而非单次提取

## Intervention Moves

- 调用 response.css(query) 执行 CSS 选择器查询
- 调用 response.xpath(query) 执行 XPath 选择器查询
- 调用 response.jmespath(query) 执行 JMESPath 查询
- 将返回的 SelectorList 交给后续字段提取或链接跟进

## Workflow Steps

- 确认已持有 TextResponse 响应对象
- 根据目标元素选择 css、xpath 或 jmespath 快捷方法
- 在响应对象上执行查询并获取 SelectorList
- 将结果用于字段提取或链接定位；无匹配时按空结果处理

## Constraints

- 仅在已获得响应对象的解析阶段使用
- 查询结果为空时不得臆造数据

## Cautions

- css/xpath/jmespath 为 selector 对应方法的快捷方式，行为与 selector 查询一致

## Output Contract

- 返回 SelectorList 或空结果，供字段提取或链接跟进使用

## Example Therapist Responses

### Example 1

- Client/Input: response.css('p')
- Therapist/Output: 返回匹配 p 元素的 SelectorList
- Notes: 等价于 response.selector.css('p')

### Example 2

- Client/Input: response.xpath('//p')
- Therapist/Output: 返回匹配 //p 的 SelectorList
- Notes: 等价于 response.selector.xpath('//p')

### Example 3

- Client/Input: response.jmespath('object.[*]')
- Therapist/Output: 返回 JMESPath 查询结果
- Notes: 等价于 response.selector.jmespath('object.[*]')

## Triggers

- 已持有 TextResponse 对象需要提取数据
- 需要按 CSS 或 XPath 定位页面元素
- 需要以 JMESPath 查询 JSON 结构

## Examples

### Example 1

Input:

  response.css('p')

Output:

  返回匹配 p 元素的 SelectorList

Notes:

  等价于 response.selector.css('p')

### Example 2

Input:

  response.xpath('//p')

Output:

  返回匹配 //p 的 SelectorList

Notes:

  等价于 response.selector.xpath('//p')

### Example 3

Input:

  response.jmespath('object.[*]')

Output:

  返回 JMESPath 查询结果

Notes:

  等价于 response.selector.jmespath('object.[*]')
