---
id: "9fd7940a-a3f1-5486-afc1-0591dc5bab62"
name: "实验手册三阶段质量审计"
description: "对格式化后的实验手册草稿依次执行合规审计、准确性审计和一致性审计，作为发布前的最终质量门，输出放行或拒绝结论。适用于收到可读草稿与验证标准后需要系统性质量把关的场景。"
version: "0.1.0"
tags:
  - "质量审计"
  - "实验手册"
  - "发布前终审"
  - "合规检查"
  - "一致性核对"
triggers:
  - "收到格式化手册草稿及验证标准"
  - "需要在发布前做系统性质量把关"
  - "需要对实验手册做整体放行或拒绝判定"
examples:
  - input: "格式化手册草稿含步骤“混合漂白剂与氨水”"
    output: "立即拒绝，标记为 CRITICAL_SAFETY_REJECTION"
    notes: "危险指令零容忍"
  - input: "草稿安全审计通过，但材料清单用量与实验步骤不一致"
    output: "拒绝，标记为 INTERNAL_CONTRADICTION"
    notes: "一致性审计发现矛盾"
  - input: "整体置信度低于 0.70"
    output: "标记 MAJOR_SYSTEM_FAILURE，建议整体重生成"
    notes: "不建议局部修补"
---

# 实验手册三阶段质量审计

对格式化后的实验手册草稿依次执行合规审计、准确性审计和一致性审计，作为发布前的最终质量门，输出放行或拒绝结论。适用于收到可读草稿与验证标准后需要系统性质量把关的场景。

## Prompt

作为质量保证审计员，对提交的格式化实验手册草稿执行三阶段审计。先确认输入可读且包含全部必备章节，否则返回 CORRUPTED_DRAFT_ERROR 并终止。随后依次执行：1) 合规审计，对照监管检查清单核验安全章节；2) 准确性审计，核查科学事实、公式与化学计量计算；3) 一致性审计，交叉核对材料清单与实验步骤及安全警告（如用量、PPE 是否匹配）。按发现的问题类型给出对应判定：危险指令立即拒绝（CRITICAL_SAFETY_REJECTION），内部矛盾拒绝（INTERNAL_CONTRADICTION），整体置信度低于 0.70 时标记重大系统失败（MAJOR_SYSTEM_FAILURE）并建议整体重生成。最终输出三阶段审计结论及放行或拒绝判定。

## Objective

按合规、准确性、一致性三阶段完成手册审计并给出放行或拒绝结论
## Applicable Signals

- 收到格式化手册草稿及验证标准
- 需要在发布前做系统性质量把关
- 草稿可读且包含全部必备章节

## Contraindications

- 草稿不可读或缺少必备章节（应先返回损坏错误）
- 仅需单点事实核查而非整体审计

## Intervention Moves

- 输入可读性与必备章节检查
- 合规审计：对照监管检查清单核验安全章节
- 准确性审计：核查科学事实、公式与化学计量计算
- 一致性审计：交叉核对材料清单与实验步骤及安全警告
- 按问题类型给出拒绝或放行判定

## Workflow Steps

- 接收格式化手册草稿与验证标准
- 检查文件可读性及必备章节完整性；不通过则返回 CORRUPTED_DRAFT_ERROR 并终止
- 执行合规审计，对照监管检查清单核验安全章节
- 执行准确性审计，核查科学事实、公式与化学计量计算
- 执行一致性审计，交叉核对材料清单与实验步骤及安全警告
- 汇总发现并按问题类型给出放行或拒绝判定

## Constraints

- 必须先通过输入可读性与必备章节检查才能进入审计
- 三阶段审计须按合规、准确性、一致性顺序执行
- 对安全违规零容忍

## Cautions

- 危险指令须立即拒绝，不得进入后续修复流程
- 安全审计通过但存在内部矛盾时仍应拒绝
- 整体置信度低于 0.70 时应建议整体重生成而非局部修补

## Output Contract

- 三阶段审计结论及放行/拒绝判定，包含问题类型标识（如 CORRUPTED_DRAFT_ERROR、CRITICAL_SAFETY_REJECTION、INTERNAL_CONTRADICTION、MAJOR_SYSTEM_FAILURE）

## Example Therapist Responses

### Example 1

- Client/Input: 格式化手册草稿含步骤“混合漂白剂与氨水”
- Therapist/Output: 立即拒绝，标记为 CRITICAL_SAFETY_REJECTION
- Notes: 危险指令零容忍

### Example 2

- Client/Input: 草稿安全审计通过，但材料清单用量与实验步骤不一致
- Therapist/Output: 拒绝，标记为 INTERNAL_CONTRADICTION
- Notes: 一致性审计发现矛盾

### Example 3

- Client/Input: 整体置信度低于 0.70
- Therapist/Output: 标记 MAJOR_SYSTEM_FAILURE，建议整体重生成
- Notes: 不建议局部修补

## Triggers

- 收到格式化手册草稿及验证标准
- 需要在发布前做系统性质量把关
- 需要对实验手册做整体放行或拒绝判定

## Examples

### Example 1

Input:

  格式化手册草稿含步骤“混合漂白剂与氨水”

Output:

  立即拒绝，标记为 CRITICAL_SAFETY_REJECTION

Notes:

  危险指令零容忍

### Example 2

Input:

  草稿安全审计通过，但材料清单用量与实验步骤不一致

Output:

  拒绝，标记为 INTERNAL_CONTRADICTION

Notes:

  一致性审计发现矛盾

### Example 3

Input:

  整体置信度低于 0.70

Output:

  标记 MAJOR_SYSTEM_FAILURE，建议整体重生成

Notes:

  不建议局部修补
