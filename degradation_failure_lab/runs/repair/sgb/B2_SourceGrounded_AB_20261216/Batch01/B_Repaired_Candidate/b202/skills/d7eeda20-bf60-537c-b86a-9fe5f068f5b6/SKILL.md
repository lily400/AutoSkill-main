---
id: "d7eeda20-bf60-537c-b86a-9fe5f068f5b6"
name: "修改 BeautifulSoup 标签名称与属性"
description: "对已解析的 BeautifulSoup 标签对象就地重命名标签、增删改属性值，用于在写出前调整对象树节点元数据。适用于需要改写单个标签 name 或 attrs 的场景。"
version: "0.1.0"
tags:
  - "beautifulsoup4"
  - "对象树修改"
  - "标签属性编辑"
  - "micro_skill"
triggers:
  - "需要重命名某个已解析标签"
  - "需要新增、修改或删除某个标签的属性"
examples:
  - input: "soup = BeautifulSoup('**Extremely bold**', 'html.parser'); tag = soup.b"
    output: "tag.name = \"blockquote\"; tag['class'] = 'verybold'; tag['id'] = 1"
    notes: "重命名标签并新增属性"
---

# 修改 BeautifulSoup 标签名称与属性

对已解析的 BeautifulSoup 标签对象就地重命名标签、增删改属性值，用于在写出前调整对象树节点元数据。适用于需要改写单个标签 name 或 attrs 的场景。

## Prompt

定位目标标签对象后，直接对其 name 与 attrs 进行就地编辑：通过赋值 tag.name 重命名标签，通过 tag['attr'] = value 新增或修改属性，并按需删除不需要的属性（冻结源文仅说明支持删除属性，未给出具体删除语法）。修改完成后回读该标签的 name 与 attrs 以确认结果符合预期。仅处理单个标签的元数据，不涉及搜索、遍历或整体序列化。

## Objective

就地修改指定标签的 name 与 attrs
## Applicable Signals

- 已获得目标标签对象引用
- 需要调整标签名称或属性值以匹配目标输出结构

## Contraindications

- 仅需搜索或遍历树而不改动节点
- 需要整体序列化输出而非单点修改

## Intervention Moves

- 对 tag.name 赋值以重命名标签
- 对 tag['attr'] 赋值以新增或修改属性
- 按需删除不需要的属性（具体删除语法在截断源文中未展示，勿臆造示例）
- 回读 tag.name 与 tag.attrs 校验修改结果

## Workflow Steps

- 确认目标标签对象引用
- 按需重命名 tag.name
- 按需新增或修改属性值
- 按需删除属性
- 回读 name 与 attrs 确认结果

## Constraints

- 仅对已解析的标签对象执行就地编辑
- 修改范围限于单个标签的 name 与 attrs

## Cautions

- 属性值类型需与目标输出一致，避免写出时出现非预期序列化

## Output Contract

- 目标标签的 name 与 attrs 已按预期更新，并已回读确认。

## Example Therapist Responses

### Example 1

- Client/Input: soup = BeautifulSoup('**Extremely bold**', 'html.parser'); tag = soup.b
- Therapist/Output: tag.name = "blockquote"; tag['class'] = 'verybold'; tag['id'] = 1
- Notes: 重命名标签并新增属性

## Triggers

- 需要重命名某个已解析标签
- 需要新增、修改或删除某个标签的属性

## Examples

### Example 1

Input:

  soup = BeautifulSoup('**Extremely bold**', 'html.parser'); tag = soup.b

Output:

  tag.name = "blockquote"; tag['class'] = 'verybold'; tag['id'] = 1

Notes:

  重命名标签并新增属性
