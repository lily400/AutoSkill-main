---
id: "e74ea385-0b77-5d3d-ae8b-3afedb7a833e"
name: "Scrapy 标准输出 Feed 导出"
description: "使用 stdout 存储后端将抓取到的 item 直接写入 Scrapy 进程的标准输出，适用于无需落盘、由外部管道或日志系统消费结果的场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed-export"
  - "stdout"
  - "storage-backend"
triggers:
  - "需要将抓取结果直接交给外部进程或日志系统消费"
  - "不希望产生本地或远程文件"
  - "需要以 stdout 作为 feed 存储后端"
---

# Scrapy 标准输出 Feed 导出

使用 stdout 存储后端将抓取到的 item 直接写入 Scrapy 进程的标准输出，适用于无需落盘、由外部管道或日志系统消费结果的场景。

## Prompt

当需要把 Scrapy feed 直接交给外部进程或日志系统消费、且不需要产生本地或远程文件时，在 FEEDS 设置中使用 stdout 存储后端：URI scheme 为 `stdout`，示例 URI 为 `stdout:`，无需额外外部库。配置后确认 item 输出到进程标准输出。若需要持久化归档、断点续传或按批次延迟交付文件，则不要使用本技能。

## Objective

将 feed 输出定向到标准输出而非文件或远程存储
## Applicable Signals

- 需要将抓取结果直接交给外部进程或日志系统消费
- 不希望产生本地或远程文件

## Contraindications

- 需要持久化归档或断点续传
- 需要按批次延迟交付文件

## Intervention Moves

- 在 FEEDS 设置中选择 stdout 存储后端
- 使用 URI scheme `stdout`，示例 URI 为 `stdout:`
- 确认无需额外外部库即可使用

## Workflow Steps

- 确认输出目标是进程标准输出而非文件或远程存储
- 在 FEEDS 设置中配置 URI scheme 为 `stdout`（示例 URI：`stdout:`）
- 确认无需安装额外外部库
- 验证 item 输出到 Scrapy 进程的标准输出

## Constraints

- 仅覆盖 stdout 这一种存储后端，不涉及其他存储后端或延迟交付机制

## Cautions

- 部分存储后端使用延迟文件交付，stdout 不适用于需要延迟交付文件的场景

## Output Contract

- 配置了 stdout: URI 的 FEEDS 设置，item 输出到进程标准输出

## Triggers

- 需要将抓取结果直接交给外部进程或日志系统消费
- 不希望产生本地或远程文件
- 需要以 stdout 作为 feed 存储后端
