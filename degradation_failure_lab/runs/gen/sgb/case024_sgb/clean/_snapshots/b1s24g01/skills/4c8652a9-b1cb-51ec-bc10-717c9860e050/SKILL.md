---
id: "4c8652a9-b1cb-51ec-bc10-717c9860e050"
name: "Feed 导出压缩插件配置"
description: "配置 Scrapy feed 导出时的压缩插件（gzip/lzma/bz2），通过 feed_options 传入对应压缩库参数。当需要压缩导出文件或调整压缩级别/格式时使用。"
version: "0.1.0"
tags:
  - "scrapy"
  - "feed_export"
  - "compression"
  - "feed_options"
triggers:
  - "需要压缩 feed 输出文件"
  - "需要调整 gzip/lzma/bz2 压缩参数"
---

# Feed 导出压缩插件配置

配置 Scrapy feed 导出时的压缩插件（gzip/lzma/bz2），通过 feed_options 传入对应压缩库参数。当需要压缩导出文件或调整压缩级别/格式时使用。

## Prompt

根据目标压缩格式选择对应插件，并仅使用该插件接受的 feed_options 参数：gzip 支持 gzip_compresslevel、gzip_mtime、gzip_filename；lzma 支持 lzma_format、lzma_check、lzma_preset、lzma_filters；bz2 支持 bz2_compresslevel。参数语义参考对应 Python 标准库（gzip.GzipFile、lzma.LZMAFile、bz2.BZ2File）。输出选定的压缩插件与合法的 feed_options 参数集合。

## Objective

正确选择并配置 feed 压缩插件及其 feed_options 参数
## Applicable Signals

- 需要压缩 feed 输出文件
- 需要调整 gzip/lzma/bz2 压缩参数

## Contraindications

- 不需要压缩导出
- 使用不支持的压缩库版本（如 pypy 7.3.1 及更早的 lzma_filters）

## Intervention Moves

- 按目标格式选择 gzip/lzma/bz2 压缩插件
- 仅传入该插件接受的 feed_options 参数
- 参照对应 Python 标准库确认参数含义

## Workflow Steps

- 确定目标压缩格式（gzip/lzma/bz2）
- 选择对应压缩插件
- 从该插件接受的参数列表中选取并配置 feed_options
- 校验参数集合合法且不含其他插件专属参数

## Constraints

- gzip 仅接受 gzip_compresslevel、gzip_mtime、gzip_filename
- lzma 仅接受 lzma_format、lzma_check、lzma_preset、lzma_filters
- bz2 仅接受 bz2_compresslevel
- lzma_filters 在 pypy 7.3.1 及更早版本不可用

## Cautions

- 不同压缩插件的 feed_options 参数不可混用
- 参数语义以对应 Python 标准库文档为准

## Output Contract

- 选定压缩插件并给出合法的 feed_options 参数集合

## Triggers

- 需要压缩 feed 输出文件
- 需要调整 gzip/lzma/bz2 压缩参数
