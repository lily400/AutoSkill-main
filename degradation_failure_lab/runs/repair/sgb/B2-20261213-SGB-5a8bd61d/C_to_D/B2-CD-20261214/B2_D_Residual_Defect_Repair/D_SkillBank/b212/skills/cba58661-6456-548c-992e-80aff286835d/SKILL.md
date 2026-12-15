---
id: "cba58661-6456-548c-992e-80aff286835d"
name: "结构化错误发现记录"
description: "将单条审计发现格式化为可追溯的结构化错误条目，包含阶段、严重度、章节、发现、证据引用、建议与参考工件编号，用于构建审查报告中的错误清单。"
version: "0.1.0"
tags:
  - "结构化记录"
  - "错误清单"
  - "审计输出"
  - "可追溯性"
triggers:
  - "审查中识别到具体缺陷需记录"
  - "需要将审查结果整理为可追溯的错误清单"
---

# 结构化错误发现记录

将单条审计发现格式化为可追溯的结构化错误条目，包含阶段、严重度、章节、发现、证据引用、建议与参考工件编号，用于构建审查报告中的错误清单。

## Prompt

针对审查中识别到的每一条具体缺陷，生成一条结构化记录，字段包括：phase（所处审查阶段）、severity（严重度）、section（所属章节）、finding（缺陷描述）、evidence（来自工件的引文或引用）、recommendation（整改建议）、references（相关工件编号）。仅记录有证据支撑的发现，不记录推测性内容。

## Objective

把单条审计发现格式化为可追溯的结构化记录
## Applicable Signals

- 审查过程中发现具体缺陷
- 需要为错误清单补充可追溯条目

## Contraindications

- 无证据支撑的推测性发现
- 尚未确认的模糊疑虑

## Intervention Moves

- 提取缺陷所属阶段与章节
- 判定严重度
- 摘录或引用支撑证据
- 给出整改建议
- 标注相关工件编号

## Workflow Steps

- 确认该发现具备可引用的证据来源
- 填写 phase、severity、section 字段
- 撰写 finding 描述
- 摘录 evidence（引文或引用）
- 给出 recommendation
- 标注 references 工件编号
- 将条目并入 error_list

## Constraints

- 每条记录必须包含 evidence 字段
- references 须指向具体工件编号
- 不得记录无证据支撑的发现

## Cautions

- 证据引用应准确对应工件内容，避免断章取义
- 严重度判定需与整体审查标准保持一致

## Output Contract

- 含 phase/severity/section/finding/evidence/recommendation/references 的结构化条目，可并入 error_list 数组

## Triggers

- 审查中识别到具体缺陷需记录
- 需要将审查结果整理为可追溯的错误清单
