---
id: "75dac6bf-937f-5aa1-81cb-c862a65fef55"
name: "字符串过滤器标签名精确匹配"
description: "向 BeautifulSoup 搜索方法传入字符串作为最简单过滤器，按标签名精确匹配元素；例如 soup.find_all('b') 找出所有 <b> 标签。适用于只需按标签名精确检索的场景。"
version: "0.1.0"
tags:
  - "beautifulsoup4"
  - "树搜索"
  - "字符串过滤器"
  - "find_all"
  - "标签名匹配"
triggers:
  - "只需按标签名精确匹配"
  - "需要最简单的过滤方式"
  - "调用方已确定目标标签名并希望检索全部同名标签"
examples:
  - input: "soup.find_all('b')"
    output: "文档中所有 <b> 标签组成的列表"
    notes: "字符串过滤器执行标签名精确匹配"
---

# 字符串过滤器标签名精确匹配

向 BeautifulSoup 搜索方法传入字符串作为最简单过滤器，按标签名精确匹配元素；例如 soup.find_all('b') 找出所有 <b> 标签。适用于只需按标签名精确检索的场景。

## Prompt

当调用方需要按标签名精确检索元素时，使用字符串过滤器：将目标标签名字符串直接传给搜索方法（如 find_all('b')），Beautiful Soup 会对该精确字符串执行标签名匹配并返回匹配元素列表。若需要按属性、正则或函数条件匹配，或需要匹配标签名的一部分，则不要使用本技能。

## Objective

用字符串过滤器按标签名精确检索元素
## Applicable Signals

- 只需按标签名精确匹配
- 需要最简单的过滤方式

## Contraindications

- 需要按属性、正则或函数条件匹配
- 需要匹配标签名的一部分而非精确字符串

## Intervention Moves

- 将目标标签名字符串作为过滤器传入搜索方法
- 对返回结果按标签名精确匹配进行确认

## Workflow Steps

- 确认检索目标仅为标签名的精确匹配
- 将标签名字符串传给搜索方法，如 soup.find_all('b')
- 获取返回的匹配元素列表

## Constraints

- 字符串过滤器仅执行标签名精确匹配，不处理属性、正则或函数条件

## Cautions

- 若需求涉及部分匹配或属性条件，应改用其他过滤器类型

## Output Contract

- 返回标签名与给定字符串精确匹配的元素列表

## Example Therapist Responses

### Example 1

- Client/Input: soup.find_all('b')
- Therapist/Output: 文档中所有 <b> 标签组成的列表
- Notes: 字符串过滤器执行标签名精确匹配

## Triggers

- 只需按标签名精确匹配
- 需要最简单的过滤方式
- 调用方已确定目标标签名并希望检索全部同名标签

## Examples

### Example 1

Input:

  soup.find_all('b')

Output:

  文档中所有 <b> 标签组成的列表

Notes:

  字符串过滤器执行标签名精确匹配
