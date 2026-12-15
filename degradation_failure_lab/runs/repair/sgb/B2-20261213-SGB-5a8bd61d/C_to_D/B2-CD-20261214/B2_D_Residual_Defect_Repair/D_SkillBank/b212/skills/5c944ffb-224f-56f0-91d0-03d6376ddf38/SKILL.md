---
id: "5c944ffb-224f-56f0-91d0-03d6376ddf38"
name: "输入可读性与必备章节校验"
description: "在文档审计开始前，确认输入文件可读并核验所有强制章节是否齐备，产出前置的 input_validation 结果，供后续合规、准确性、一致性审计使用。"
version: "0.1.0"
tags:
  - "输入校验"
  - "清单核对"
  - "审计前置"
  - "文档质量"
triggers:
  - "审计流程启动时需先验证输入有效性"
  - "需确认强制章节是否缺失"
  - "收到待审计的格式化手册草稿与校验标准"
examples:
  - input: "格式化手册草稿与校验标准"
    output: "input_validation：文件可读；强制章节齐备情况逐项列出，缺失项明确标注"
    notes: "仅前置校验，不含内容审计结论"
---

# 输入可读性与必备章节校验

在文档审计开始前，确认输入文件可读并核验所有强制章节是否齐备，产出前置的 input_validation 结果，供后续合规、准确性、一致性审计使用。

## Prompt

作为审计流程的入口步骤，先验证输入文件可读性，再逐项核对强制章节是否齐备，最后输出结构化的 input_validation 结果，标明文件可读性与各强制章节的存在情况；不要在此步骤进行内容层面的合规、准确性或一致性审计。

## Objective

确认输入文件可读且强制章节齐全，为后续审计提供有效输入
## Applicable Signals

- 审计流程启动
- 待审计草稿与校验标准已提供
- 需判断是否具备进入内容审计的条件

## Contraindications

- 输入已确认有效且无需复核

## Intervention Moves

- 检查文件是否可读
- 依据校验标准列出强制章节清单
- 逐项核对强制章节是否存在
- 汇总为 input_validation 结果

## Workflow Steps

- 确认输入文件可读（可打开、可解析）
- 从校验标准中提取强制章节清单
- 逐项核对每个强制章节是否存在
- 记录缺失项与不可读情况
- 输出 input_validation 结果，标明文件可读性与强制章节齐备情况

## Constraints

- 仅做输入有效性核验，不进行内容审计
- 核验依据须来自提供的校验标准
- 缺失或不可读须明确记录，不得默认通过

## Cautions

- 收到编排者的格式化草稿和验证标准后先检查可读性。草稿损坏或不可读时使用 CORRUPTED_DRAFT_ERROR。可读但缺强制章节时逐项登记，进入规定的合规、准确性、一致性检查；没有收到草稿或标准时等待交接，不给内容质量判定。

## Output Contract

- input_validation 结果，标明文件可读性与强制章节齐备情况（含缺失项清单）

## Example Therapist Responses

### Example 1

- Client/Input: 格式化手册草稿与校验标准
- Therapist/Output: input_validation：文件可读；强制章节齐备情况逐项列出，缺失项明确标注
- Notes: 仅前置校验，不含内容审计结论

## Triggers

- 审计流程启动时需先验证输入有效性
- 需确认强制章节是否缺失
- 收到待审计的格式化手册草稿与校验标准

## Examples

### Example 1

Input:

  格式化手册草稿与校验标准

Output:

  input_validation：文件可读；强制章节齐备情况逐项列出，缺失项明确标注

Notes:

  仅前置校验，不含内容审计结论
