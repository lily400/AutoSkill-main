---
id: "61ebdf28-4799-5880-b611-e95fd0422753"
name: "Feed URI 动态参数注入"
description: "通过自定义 uri_params 函数向 feed URI 注入运行时变量（如 spider 名称），并在 settings 中配置 FEED_URI_PARAMS 后于 -o 输出路径使用占位符，从而让导出文件名按运行上下文区分。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed_export"
  - "uri_param_injection"
  - "export_configuration"
triggers:
  - "需要按 spider 名称或其他运行时变量区分导出文件名"
  - "多个爬虫共用同一输出目录需避免文件覆盖"
examples:
  - input: "需要按 spider 名称区分导出文件"
    output: "定义 uri_params 返回 {**params, \"spider_name\": spider.name}，设置 FEED_URI_PARAMS = \"myproject.utils.uri_params\"，使用 -o \"%(spider_name)s.jsonl\""
    notes: "三步配置：函数、settings、占位符"
---

# Feed URI 动态参数注入

通过自定义 uri_params 函数向 feed URI 注入运行时变量（如 spider 名称），并在 settings 中配置 FEED_URI_PARAMS 后于 -o 输出路径使用占位符，从而让导出文件名按运行上下文区分。

## Prompt

当需要让 feed 导出路径携带运行时动态参数时，按以下步骤执行：
1. 在项目中定义一个可导入的函数，签名为 uri_params(params, spider)，返回合并了额外键的字典，例如返回 {**params, "spider_name": spider.name}。
2. 在 settings 中将 FEED_URI_PARAMS 指向该函数的导入路径字符串（如 "myproject.utils.uri_params"）。
3. 在 -o 输出路径中使用对应占位符（如 "%(spider_name)s.jsonl"）。
完成后确认占位符被替换为实际运行时值。

## Objective

让 feed 导出路径携带运行时动态参数
## Applicable Signals

- 导出路径需要随 spider 名称或其他运行时变量变化
- 多个爬虫输出到同一目录存在文件名冲突风险

## Contraindications

- 导出路径无需动态变化
- 无法在项目中定义可导入的 Python 函数

## Intervention Moves

- 定义 uri_params(params, spider) 函数并返回合并后的参数字典
- 在 settings 中设置 FEED_URI_PARAMS 为函数导入路径
- 在 -o 输出路径中使用 %(变量名)s 占位符

## Workflow Steps

- 在项目模块中定义 uri_params(params, spider) 函数，返回 {**params, "spider_name": spider.name} 形式的字典
- 在 settings 中将 FEED_URI_PARAMS 指向该函数的导入路径字符串
- 在 scrapy crawl 的 -o 参数中使用 %(spider_name)s 等占位符

## Constraints

- uri_params 函数必须可被导入，FEED_URI_PARAMS 使用导入路径字符串
- 占位符名称必须与函数返回字典中的键一致

## Cautions

- 占位符与函数返回键不一致会导致替换失败或路径异常

## Output Contract

- settings 中 FEED_URI_PARAMS 指向有效函数，且 -o 路径中的占位符被正确替换为实际值

## Example Therapist Responses

### Example 1

- Client/Input: 需要按 spider 名称区分导出文件
- Therapist/Output: 定义 uri_params 返回 {**params, "spider_name": spider.name}，设置 FEED_URI_PARAMS = "myproject.utils.uri_params"，使用 -o "%(spider_name)s.jsonl"
- Notes: 三步配置：函数、settings、占位符

## Triggers

- 需要按 spider 名称或其他运行时变量区分导出文件名
- 多个爬虫共用同一输出目录需避免文件覆盖

## Examples

### Example 1

Input:

  需要按 spider 名称区分导出文件

Output:

  定义 uri_params 返回 {**params, "spider_name": spider.name}，设置 FEED_URI_PARAMS = "myproject.utils.uri_params"，使用 -o "%(spider_name)s.jsonl"

Notes:

  三步配置：函数、settings、占位符
