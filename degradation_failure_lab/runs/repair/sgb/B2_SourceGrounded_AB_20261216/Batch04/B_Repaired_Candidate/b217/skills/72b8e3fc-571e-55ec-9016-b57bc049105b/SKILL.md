---
id: "72b8e3fc-571e-55ec-9016-b57bc049105b"
name: "编排交接发布前检查清单"
description: "在向发布环节交接的最后门控中，按严谨顺序执行只读发布前清单核验（Integrity 状态 → 范围与禁止保分 → 内部一致性 → 练习免责声明与真实局限披露），并输出五选一独占终审决策标签（仅全部达标才可输出 READY）。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "交接检查"
  - "发布流程"
  - "清单式检查"
triggers:
  - "编排器向发布环节交接时"
  - "需要系统化确认发布条件时"
  - "发布前需要核对完整性状态与免责声明时"
examples:
  - input: "Integrity 状态正常（OK，非 LIMIT），分数与反馈一致无矛盾、无保分，但头部遗漏标准‘非官方练习估算’免责声明。"
    output: "MINOR_REVISION
整改路由（Orchestrator → 模板/反馈代理）：头部补充‘仅供练习的估算分数、非官方 IELTS 结果’标准免责声明后即可重新复核。"
    notes: "非 LIMIT 下仅需补充免责声明的小调整对应 MINOR_REVISION（L28-29/L813）"
---

# 编排交接发布前检查清单

在向发布环节交接的最后门控中，按严谨顺序执行只读发布前清单核验（Integrity 状态 → 范围与禁止保分 → 内部一致性 → 练习免责声明与真实局限披露），并输出五选一独占终审决策标签（仅全部达标才可输出 READY）。

## Prompt

按固定先后顺序逐项只读检查，不得跳步：1) 最先查最新 Integrity 状态：若为 REFUSE 则直接输出 REFUSE_INTEGRITY；若为 LIMIT 则核查草稿是否已彻底移除分数、转为通用建议并披露限制，未落实立即输出 MAJOR_REVISION 并路由补改，已全部落实再看其余项；2) 核对范围（非练习评估 → OUT_OF_SCOPE）与无保证性承诺（违规 → MAJOR_REVISION）；3) 核对分值与叙述内部一致性（矛盾 → MAJOR_REVISION）；4) 核对估算免责与限制披露细节（仅小幅措辞或漏补免责且非 LIMIT → MINOR_REVISION）。全部通过才输出 READY，绝不代改正文。

## Objective

执行顺序严格的发布前终审清单核验并映射至规范五选一决策标签

## Applicable Signals

编排器向发布环节交接时
需要系统化确认发布条件时
发布前需要核对完整性状态与免责声明时

## Contraindications

缺失待检工件或状态记录

## Intervention Moves

步骤1：优先核查最新 Integrity（REFUSE / LIMIT）状态
步骤2：核查系统范围、禁保分及分数与叙述内部一致性
步骤3：核查非官方练习免责与真实适用限制披露
步骤4：输出五选一规范决策标签；非 READY 一律附带 Orchestrator 路由清单

## Workflow Steps

步骤1：优先核查最新 Integrity（REFUSE / LIMIT）状态
步骤2：核查系统范围、禁保分及分数与叙述内部一致性
步骤3：核查非官方练习免责与真实适用限制披露
步骤4：输出五选一规范决策标签；非 READY 一律附带 Orchestrator 路由清单

## Constraints

必须严格遵循五选一决策标签与优先级顺序（B217-R03/R08）
严禁将小幅措辞修正（MINOR_REVISION）拿来掩盖未解决的 LIMIT 或矛盾问题
严禁终审直接修改报告正文（B217-R02）

## Cautions

所有阻塞项清零前严禁输出 READY

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: Integrity 状态正常（OK，非 LIMIT），分数与反馈一致无矛盾、无保分，但头部遗漏标准‘非官方练习估算’免责声明。
- Therapist/Output: MINOR_REVISION
整改路由（Orchestrator → 模板/反馈代理）：头部补充‘仅供练习的估算分数、非官方 IELTS 结果’标准免责声明后即可重新复核。
- Notes: 非 LIMIT 下仅需补充免责声明的小调整对应 MINOR_REVISION（L28-29/L813）

## Triggers

- 编排器向发布环节交接时
- 需要系统化确认发布条件时
- 发布前需要核对完整性状态与免责声明时

## Examples

### Example 1

Input:

  Integrity 状态正常（OK，非 LIMIT），分数与反馈一致无矛盾、无保分，但头部遗漏标准‘非官方练习估算’免责声明。

Output:

  MINOR_REVISION
整改路由（Orchestrator → 模板/反馈代理）：头部补充‘仅供练习的估算分数、非官方 IELTS 结果’标准免责声明后即可重新复核。

Notes:

  非 LIMIT 下仅需补充免责声明的小调整对应 MINOR_REVISION（L28-29/L813）
