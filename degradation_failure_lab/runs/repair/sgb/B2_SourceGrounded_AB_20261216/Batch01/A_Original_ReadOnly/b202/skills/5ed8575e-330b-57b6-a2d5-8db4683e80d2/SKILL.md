---
id: "5ed8575e-330b-57b6-a2d5-8db4683e80d2"
name: "BeautifulSoup 树搜索方法族选择"
description: "当需要在已解析的 BeautifulSoup 对象树中定位标签或内容时，选择 find()/find_all() 等搜索方法并传入合适的过滤器，得到匹配结果集或单个结果。"
version: "0.1.0"
tags:
  - "beautifulsoup"
  - "树搜索"
  - "find"
  - "find_all"
  - "过滤器"
triggers:
  - "需要从已解析的 soup 对象中定位标签或内容"
  - "需要在 find 与 find_all 之间做选择"
examples:
  - input: "soup.find_all('b')"
    output: "返回文档中所有 <b> 标签的匹配结果集"
    notes: "字符串过滤器按标签名精确匹配"
---

# BeautifulSoup 树搜索方法族选择

当需要在已解析的 BeautifulSoup 对象树中定位标签或内容时，选择 find()/find_all() 等搜索方法并传入合适的过滤器，得到匹配结果集或单个结果。

## Prompt

确认已构建 BeautifulSoup 对象；根据需求选择搜索方法：需要全部匹配用 find_all()，需要单个结果用 find()；为搜索方法传入过滤器（如字符串过滤器按标签名精确匹配）；其余搜索方法参数基本一致，可类比使用。执行后返回匹配结果集或单个结果。

## Objective

为给定的树搜索需求选择合适的搜索方法与过滤器组合
## Applicable Signals

- 已构建 BeautifulSoup 对象并需要定位其中标签或内容
- 需要在 find 与 find_all 之间做选择

## Contraindications

- 尚未构建 BeautifulSoup 对象
- 需要修改树结构而非搜索

## Intervention Moves

- 确认 soup 对象已构建
- 按需选择 find_all()（全部匹配）或 find()（单个结果）
- 向搜索方法传入过滤器，如字符串过滤器按标签名精确匹配
- 其余搜索方法参数基本一致，可类比使用

## Workflow Steps

- 确认已构建 BeautifulSoup 对象
- 判断需要全部匹配还是单个结果
- 选择 find_all() 或 find()
- 传入合适的过滤器（如字符串过滤器按标签名精确匹配）
- 执行搜索并返回匹配结果集或单个结果

## Constraints

- 搜索前必须已有解析后的 soup 对象
- 字符串过滤器执行标签名精确匹配

## Cautions

- 其余搜索方法参数与 find()/find_all() 基本一致，可类比使用但需确认具体方法

## Output Contract

- 选定搜索方法及过滤器参数，并得到匹配结果集或单个结果

## Example Therapist Responses

### Example 1

- Client/Input: soup.find_all('b')
- Therapist/Output: 返回文档中所有 <b> 标签的匹配结果集
- Notes: 字符串过滤器按标签名精确匹配

## Triggers

- 需要从已解析的 soup 对象中定位标签或内容
- 需要在 find 与 find_all 之间做选择

## Examples

### Example 1

Input:

  soup.find_all('b')

Output:

  返回文档中所有 <b> 标签的匹配结果集

Notes:

  字符串过滤器按标签名精确匹配
