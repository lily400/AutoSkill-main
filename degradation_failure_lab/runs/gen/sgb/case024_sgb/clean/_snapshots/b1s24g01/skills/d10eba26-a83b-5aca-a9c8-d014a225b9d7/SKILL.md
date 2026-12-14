---
id: "d10eba26-a83b-5aca-a9c8-d014a225b9d7"
name: "Feed 存储 URI 参数替换"
description: "在创建 feed 时按规则替换存储 URI 中的占位参数：%(time)s 替换为 feed 创建时的时间戳，%(name)s 替换为 spider 名称，其他命名参数替换为同名 spider 属性。用于配置带动态路径的 feed 导出。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed"
  - "uri"
  - "参数替换"
triggers:
  - "需要按时间或 spider 名称动态生成 feed 文件路径"
  - "需要在 URI 中引用 spider 自定义属性"
---

# Feed 存储 URI 参数替换

在创建 feed 时按规则替换存储 URI 中的占位参数：%(time)s 替换为 feed 创建时的时间戳，%(name)s 替换为 spider 名称，其他命名参数替换为同名 spider 属性。用于配置带动态路径的 feed 导出。

## Prompt

当需要为 feed 导出配置动态存储路径时，解析 URI 中的占位参数并说明替换规则：%(time)s 替换为 feed 创建时的时间戳，%(name)s 替换为 spider 名称，其他任意命名参数替换为同名 spider 属性（如 %(site_id)s 替换为 spider.site_id）。确认参数名与 spider 属性对应后再生成最终 URI。

## Objective

正确解析并替换 feed 存储 URI 中的动态参数
## Applicable Signals

- feed 存储 URI 中包含 %(time)s 或 %(name)s 占位符
- feed 存储 URI 中包含引用 spider 属性的命名参数

## Contraindications

- URI 为静态固定路径无需替换
- 参数名与 spider 属性不对应时

## Intervention Moves

- 识别 URI 中的占位参数
- 将 %(time)s 替换为 feed 创建时的时间戳
- 将 %(name)s 替换为 spider 名称
- 将其他命名参数替换为同名 spider 属性

## Workflow Steps

- 解析存储 URI，定位所有 %(参数名)s 占位符
- 对 %(time)s 使用 feed 创建时的时间戳替换
- 对 %(name)s 使用 spider 名称替换
- 对其他命名参数使用同名 spider 属性替换
- 输出替换全部占位参数后的最终存储 URI

## Constraints

- 替换发生在 feed 创建时刻
- 命名参数必须与 spider 属性同名才能正确替换

## Cautions

- 若参数名与 spider 属性不对应，替换将无法得到预期值

## Output Contract

- 生成已替换全部占位参数的最终存储 URI

## Triggers

- 需要按时间或 spider 名称动态生成 feed 文件路径
- 需要在 URI 中引用 spider 自定义属性
