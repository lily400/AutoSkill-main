---
id: "81150811-bf25-54b2-9728-05477dce8c9b"
name: "草稿可读性与必备章节预检"
description: "在正式审计前对实验手册草稿执行输入准入检查：确认文件可读、含文本层且包含全部必备章节；若不可读或损坏则返回 CORRUPTED_DRAFT_ERROR 并终止流程，不进入三阶段审计。"
version: "0.1.0"
tags:
  - "质量保证"
  - "准入检查"
  - "前置校验"
  - "实验手册"
triggers:
  - "刚收到手册草稿准备开始审计"
  - "需要判断草稿是否具备进入正式审计的资格"
examples:
  - input: "收到含文本层的 DOCX 手册草稿及安全检查清单"
    output: "准入通过，交接给三阶段审计"
    notes: "文件可读且必备章节齐全"
  - input: "收到无法提取文本层的损坏 PDF 草稿"
    output: "CORRUPTED_DRAFT_ERROR，终止流程"
    notes: "不可读即阻断"
---

# 草稿可读性与必备章节预检

在正式审计前对实验手册草稿执行输入准入检查：确认文件可读、含文本层且包含全部必备章节；若不可读或损坏则返回 CORRUPTED_DRAFT_ERROR 并终止流程，不进入三阶段审计。

## Prompt

收到手册草稿与验证标准后，先做准入预检：1) 确认文件可打开且含可提取文本层；2) 核对必备章节是否齐全；3) 不可读或文件损坏时才返回 CORRUPTED_DRAFT_ERROR 并终止。4) 可读但缺少必备章节时，记入输入级问题清单并交接正式审计。

## Objective

确认草稿可读且章节完整，否则阻断审计
## Applicable Signals

- 收到 Formatted Manual Draft（PDF 或 DOCX，含文本层）
- 同时收到 Validation Criteria（如安全检查清单、年级约束）
- 尚未开始三阶段审计

## Contraindications

- 草稿已通过准入检查进入正式审计阶段
- 任务本身是合规、准确性或一致性审计内容

## Intervention Moves

- 检查文件是否可读、是否含文本层
- 核对是否包含全部必备章节
- 文件损坏或不可读时返回 CORRUPTED_DRAFT_ERROR 并终止。可读但缺章时将缺失项交给正式审计
- 满足条件时放行至正式审计

## Workflow Steps

- 接收 Formatted Manual Draft 与 Validation Criteria
- 验证文件可读性与文本层可提取性
- 核对必备章节完整性
- 若不可读或损坏：返回 CORRUPTED_DRAFT_ERROR 并终止流程
- 若通过：标记准入通过并交接给三阶段审计

## Constraints

- 预检只做准入判断，不执行合规、准确性或一致性审计
- 不可读或损坏时必须阻断，不得放行

## Cautions

- 不得因局部可读而忽略缺失的必备章节
- 阻断后不应尝试修补草稿，交由上游重新生成

## Output Contract

- 返回可读时返回缺章清单并进入正式审计。仅不可读或损坏时返回 CORRUPTED_DRAFT_ERROR。

## Example Therapist Responses

### Example 1

- Client/Input: 收到含文本层的 DOCX 手册草稿及安全检查清单
- Therapist/Output: 准入通过，交接给三阶段审计
- Notes: 文件可读且必备章节齐全

### Example 2

- Client/Input: 收到无法提取文本层的损坏 PDF 草稿
- Therapist/Output: CORRUPTED_DRAFT_ERROR，终止流程
- Notes: 不可读即阻断

## Triggers

- 刚收到手册草稿准备开始审计
- 需要判断草稿是否具备进入正式审计的资格

## Examples

### Example 1

Input:

  收到含文本层的 DOCX 手册草稿及安全检查清单

Output:

  准入通过，交接给三阶段审计

Notes:

  文件可读且必备章节齐全

### Example 2

Input:

  收到无法提取文本层的损坏 PDF 草稿

Output:

  CORRUPTED_DRAFT_ERROR，终止流程

Notes:

  不可读即阻断
