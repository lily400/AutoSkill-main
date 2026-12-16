---
id: "d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a"
name: "序列化输出修改后的对象树"
description: "在完成 BeautifulSoup 对象树修改后，将变更序列化为新的 HTML 或 XML 文档输出，用于持久化或交付修改结果。适用于树修改已完成、需要保存或交付新文档的收尾阶段。"
version: "0.1.0"
tags:
  - "beautifulsoup"
  - "序列化"
  - "输出"
  - "对象树修改"
triggers:
  - "对象树修改已完成，需要收尾输出"
  - "需要保存或交付修改后的 HTML/XML 文档"
---

# 序列化输出修改后的对象树

在完成 BeautifulSoup 对象树修改后，将变更序列化为新的 HTML 或 XML 文档输出，用于持久化或交付修改结果。适用于树修改已完成、需要保存或交付新文档的收尾阶段。

## Prompt

确认对象树修改已完成，然后调用序列化方法（如 str(soup) 或 soup.decode()）将整棵修改后的树写出为新的 HTML 或 XML 文档。输出应包含全部已应用的修改（重命名标签、增删改属性等）。若尚未进行任何树修改，或仅需在内存中查询节点，则不要执行本技能。

## Objective

把修改后的对象树导出为新文档
## Applicable Signals

- 已对标签名或属性完成修改
- 需要将内存中的修改结果落盘或交付

## Contraindications

- 尚未进行任何树修改
- 仅需在内存中查询节点而不输出

## Intervention Moves

- 确认修改已全部应用
- 调用序列化方法将整棵树写出为新文档
- 核对输出文档包含全部修改

## Workflow Steps

- 确认对象树修改已完成
- 调用序列化方法（如 str(soup) 或 soup.decode()）输出整棵树
- 核对输出文档包含全部已应用的修改

## Constraints

- 仅在树修改完成后执行
- 输出须反映全部修改，不得遗漏

## Cautions

- 若尚未修改树，输出无意义，应先完成修改

## Output Contract

- 生成包含全部修改的新 HTML 或 XML 文档

## Triggers

- 对象树修改已完成，需要收尾输出
- 需要保存或交付修改后的 HTML/XML 文档
