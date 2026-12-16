---
id: "419959c0-99c2-50db-bff2-635dada977b2"
name: "构造 BeautifulSoup 解析对象"
description: "将 HTML 字符串或已打开的文件句柄传入 BeautifulSoup 构造函数并显式指定解析器，得到可遍历的 soup 对象；用于解析流程的入口步骤。"
version: "0.1.0"
tags:
  - "beautifulsoup"
  - "解析入口"
  - "构造函数"
  - "对象树"
triggers:
  - "已有 HTML 字符串需要转为可遍历对象"
  - "已有打开的文件句柄需要解析为 soup 对象"
  - "需要开始解析文档、建立对象树"
examples:
  - input: "with open(\"index.html\") as fp: soup = BeautifulSoup(fp, 'html.parser')"
    output: "由文件句柄解析得到的 soup 对象"
    notes: "文件句柄输入"
  - input: "soup = BeautifulSoup(\"a web page\", 'html.parser')"
    output: "由字符串解析得到的 soup 对象"
    notes: "字符串输入"
---

# 构造 BeautifulSoup 解析对象

将 HTML 字符串或已打开的文件句柄传入 BeautifulSoup 构造函数并显式指定解析器，得到可遍历的 soup 对象；用于解析流程的入口步骤。

## Prompt

接收 HTML 字符串或已打开的文件句柄，调用 BeautifulSoup 构造函数并显式指定解析器（如 'html.parser'），返回可遍历的 soup 对象。构造过程中文档会被转换为 Unicode，HTML 实体被转换为对应 Unicode 字符。

## Objective

从原始 HTML 输入创建 BeautifulSoup 解析对象
## Applicable Signals

- 输入为 HTML 字符串
- 输入为已打开的文件句柄
- 需要后续查找与遍历

## Contraindications

- 输入不是 HTML/标记文本
- 尚未确定解析器类型

## Intervention Moves

- 导入 BeautifulSoup
- 将字符串或文件句柄传入构造函数
- 显式指定解析器
- 获得 soup 对象供后续操作

## Workflow Steps

- 导入 BeautifulSoup（from bs4 import BeautifulSoup）
- 准备输入：HTML 字符串或已打开的文件句柄
- 调用 BeautifulSoup(输入, 解析器) 并指定解析器
- 确认返回的 soup 对象可用于后续查找与遍历

## Constraints

- 必须显式指定解析器
- 输入须为 HTML/标记文本或可读文件句柄

## Cautions

- 构造时文档会转换为 Unicode，HTML 实体转换为 Unicode 字符，可能影响原始字符表示

## Output Contract

- 一个可用的 BeautifulSoup 对象，后续可进行查找与遍历

## Example Therapist Responses

### Example 1

- Client/Input: with open("index.html") as fp: soup = BeautifulSoup(fp, 'html.parser')
- Therapist/Output: 由文件句柄解析得到的 soup 对象
- Notes: 文件句柄输入

### Example 2

- Client/Input: soup = BeautifulSoup("a web page", 'html.parser')
- Therapist/Output: 由字符串解析得到的 soup 对象
- Notes: 字符串输入

## Triggers

- 已有 HTML 字符串需要转为可遍历对象
- 已有打开的文件句柄需要解析为 soup 对象
- 需要开始解析文档、建立对象树

## Examples

### Example 1

Input:

  with open("index.html") as fp: soup = BeautifulSoup(fp, 'html.parser')

Output:

  由文件句柄解析得到的 soup 对象

Notes:

  文件句柄输入

### Example 2

Input:

  soup = BeautifulSoup("a web page", 'html.parser')

Output:

  由字符串解析得到的 soup 对象

Notes:

  字符串输入
