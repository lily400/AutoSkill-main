---
id: "a054e427-3bdc-5c9b-8e51-27e9d231a535"
name: "Scrapy 预爬虫设置生命周期分组"
description: "在安装 reactor 和启动 reactor 之前，按生命周期阶段正确分组预爬虫设置（ASYNCIO_EVENT_LOOP、TWISTED_REACTOR、DNS_RESOLVER 及相关 DNS 设置、REACTOR_THREADPOOL_MAXSIZE），用于需要正确初始化事件循环与 reactor 的爬虫启动场景。"
version: "0.1.0"
tags:
  - "scrapy"
  - "settings"
  - "reactor"
  - "pre-crawler"
  - "dns"
triggers:
  - "需要自定义事件循环或 reactor 类型"
  - "需要调整 DNS 解析器或线程池大小"
  - "爬虫启动前出现 reactor 相关配置问题"
---

# Scrapy 预爬虫设置生命周期分组

在安装 reactor 和启动 reactor 之前，按生命周期阶段正确分组预爬虫设置（ASYNCIO_EVENT_LOOP、TWISTED_REACTOR、DNS_RESOLVER 及相关 DNS 设置、REACTOR_THREADPOOL_MAXSIZE），用于需要正确初始化事件循环与 reactor 的爬虫启动场景。

## Prompt

当需要自定义事件循环或 reactor 类型、调整 DNS 解析器或线程池大小、或排查 reactor 相关配置问题时，使用本参考规则。将预爬虫设置按两个阶段分组：安装期（ASYNCIO_EVENT_LOOP、TWISTED_REACTOR，在安装 reactor 时生效）与启动期（DNS_RESOLVER 及其组件设置如 DNSCACHE_ENABLED、DNSCACHE_SIZE、DNS_TIMEOUT，以及 REACTOR_THREADPOOL_MAXSIZE，在启动 reactor 时生效）。标注使用 AsyncCrawlerProcess 时不可按 spider 覆盖的项。

## Objective

确保预爬虫设置在正确的生命周期阶段被应用，避免 reactor 安装或启动时配置失效。
## Applicable Signals

- 需要自定义事件循环或 reactor 类型
- 需要调整 DNS 解析器或线程池大小
- 爬虫启动前出现 reactor 相关配置问题

## Contraindications

- 使用 AsyncCrawlerProcess 时试图按 spider 设置 ASYNCIO_EVENT_LOOP 或 TWISTED_REACTOR
- 运行期动态修改已应用的 reactor 设置

## Intervention Moves

- 将 ASYNCIO_EVENT_LOOP 与 TWISTED_REACTOR 归入安装期设置
- 将 DNS_RESOLVER 及其组件设置（DNSCACHE_ENABLED、DNSCACHE_SIZE、DNS_TIMEOUT）与 REACTOR_THREADPOOL_MAXSIZE 归入启动期设置
- 标注使用 AsyncCrawlerProcess 时不可按 spider 覆盖的项

## Workflow Steps

- 识别需要配置的预爬虫设置项
- 按安装期与启动期对设置分组
- 标注不可按 spider 覆盖的项（AsyncCrawlerProcess 场景下的 ASYNCIO_EVENT_LOOP 与 TWISTED_REACTOR）
- 输出分组清单供启动配置使用

## Constraints

- ASYNCIO_EVENT_LOOP 与 TWISTED_REACTOR 在安装 reactor 时生效
- 其余预爬虫设置在启动 reactor 时生效
- 使用 AsyncCrawlerProcess 时 ASYNCIO_EVENT_LOOP 不可按 spider 设置，TWISTED_REACTOR 被忽略

## Cautions

- 运行期修改已应用的 reactor 设置不会生效

## Output Contract

- 一份按安装期/启动期正确分组的预爬虫设置清单，并标注不可按 spider 覆盖的项。

## Triggers

- 需要自定义事件循环或 reactor 类型
- 需要调整 DNS 解析器或线程池大小
- 爬虫启动前出现 reactor 相关配置问题
