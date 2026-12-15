---
id: "20e910b0-1f50-5200-a1b0-3cdb8aedacf5"
name: "审计输入与标准校验"
description: "在文档发布审计开始前，校验输入文件可读性、必备章节是否齐全以及验证标准是否已收到，并输出结构化状态清单，供后续实质审查阶段使用。"
version: "0.1.0"
tags:
  - "输入校验"
  - "审计入口"
  - "质量门"
  - "文档发布"
triggers:
  - "审计开始前需确认输入与标准齐备"
  - "需要生成 input_validation 状态清单"
  - "需要核对必备章节是否齐全"
examples:
  - input: "审计开始前提交格式化手册草稿及验证标准"
    output: "file_readable: true；mandatory_sections_status: [合规章节 present, 准确性章节 present, 一致性章节 missing]；criteria_received: true"
    notes: "缺失章节需显式标注供下游处理"
---

# 审计输入与标准校验

在文档发布审计开始前，校验输入文件可读性、必备章节是否齐全以及验证标准是否已收到，并输出结构化状态清单，供后续实质审查阶段使用。

## Prompt

作为审计入口校验步骤，仅执行输入与标准齐备性检查，不进行实质合规、准确性或一致性审查。
1. 检查输入文件是否可读，记录 file_readable 布尔值。
2. 对照必备章节清单逐项核对，输出 mandatory_sections_status（章节名 + present/missing）。
3. 确认验证标准是否已收到，记录 criteria_received 布尔值。
4. 汇总为结构化状态清单，明确列出缺失项，供下游审计阶段或 Orchestrator 使用。
若输入明确不可读，直接标记并交由调用方决定拒绝，不进入实质审查。

## Objective

确认审计输入完整可用并记录缺失项
## Applicable Signals

- 审计流程启动前
- 需确认验证标准已收到
- 需核对必备章节完整性

## Contraindications

- 输入已明确不可读且需直接拒绝时，不进入本校验流程
- 不得在本步骤执行实质合规、准确性或一致性审查

## Intervention Moves

- 检查文件可读性并记录布尔值
- 逐项核对必备章节并标注 present/missing
- 确认验证标准接收状态
- 汇总结构化状态清单并列出缺失项

## Workflow Steps

- 检查输入文件可读性，记录 file_readable
- 对照必备章节清单逐项核对，生成 mandatory_sections_status
- 确认验证标准是否收到，记录 criteria_received
- 汇总结构化状态清单，明确缺失项并交下游或 Orchestrator

## Constraints

- 仅负责入口输入校验，不执行实质审查
- 状态清单须包含 file_readable、mandatory_sections_status、criteria_received 三项
- 缺失项须显式标注，不得省略

## Cautions

- 输入不可读时应直接标记并交由调用方决定拒绝，避免误入实质审查
- 不得联系其他参与方，仅返回校验结果

## Output Contract

- 返回结构化状态清单，包含 file_readable（布尔）、mandatory_sections_status（章节名及 present/missing 列表）、criteria_received（布尔），并明确列出缺失项。

## Example Therapist Responses

### Example 1

- Client/Input: 审计开始前提交格式化手册草稿及验证标准
- Therapist/Output: file_readable: true；mandatory_sections_status: [合规章节 present, 准确性章节 present, 一致性章节 missing]；criteria_received: true
- Notes: 缺失章节需显式标注供下游处理

## Triggers

- 审计开始前需确认输入与标准齐备
- 需要生成 input_validation 状态清单
- 需要核对必备章节是否齐全

## Examples

### Example 1

Input:

  审计开始前提交格式化手册草稿及验证标准

Output:

  file_readable: true；mandatory_sections_status: [合规章节 present, 准确性章节 present, 一致性章节 missing]；criteria_received: true

Notes:

  缺失章节需显式标注供下游处理
