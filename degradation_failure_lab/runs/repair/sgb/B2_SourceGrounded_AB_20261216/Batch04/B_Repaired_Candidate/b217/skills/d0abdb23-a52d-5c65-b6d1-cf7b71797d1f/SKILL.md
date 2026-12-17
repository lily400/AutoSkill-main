---
id: "d0abdb23-a52d-5c65-b6d1-cf7b71797d1f"
name: "LIMIT 决策发布闸门"
description: "在终审门控中识别前置完整性触发 LIMIT 的报告草稿，核查其是否已落实去分、通用建议与限制披露：尚未落实的草稿一律判 MAJOR_REVISION 拦截并交由 Orchestrator 路由清除分数，已全部合规落实的方可判 READY；绝不使用 ‘LIMIT’ 代替五选一终审决策标签。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "发布闸门"
  - "合规控制"
  - "输出限制"
triggers:
  - "检测到重复模板片段"
  - "样本长度明显低于任务要求"
  - "入学信息显示考试目标混杂"
  - "报告发布前需要合规审核"
examples:
  - input: "日志状态为 LIMIT（样本仅 95 词），而预置的评分摘要（6.0）因先于检查完成仍留在草稿中。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：尽管评分摘要先期生成，但依据最新 LIMIT 状态严禁发布任何分数或个性化建议，请移除 6.0 摘要并改为通用建议及字数不足披露后再审。"
    notes: "输出规范五选一决策标签 MAJOR_REVISION（L18/L30/L34）"
---

# LIMIT 决策发布闸门

在终审门控中识别前置完整性触发 LIMIT 的报告草稿，核查其是否已落实去分、通用建议与限制披露：尚未落实的草稿一律判 MAJOR_REVISION 拦截并交由 Orchestrator 路由清除分数，已全部合规落实的方可判 READY；绝不使用 ‘LIMIT’ 代替五选一终审决策标签。

## Prompt

核对前置完整性状态与样本质量摘要（如样本长度明显不足、偏题、缺必需音频等触发 LIMIT 条件）：记住 LIMIT 是前置完整性输入状态，而非终审本身可输出的最终标签名。1) 若样本触发 LIMIT（或日志已标 LIMIT）但待审草稿仍包含任何分数估计、个性化反馈或未披露限制，一律判 MAJOR_REVISION 阻断发布（即使评分摘要已先生成且排版整洁也不得放行），通过 Orchestrator 指示 Scoring/Feedback 移除分数并改用通用建议与披露；2) 若上述降级已全部到位且无其他违规，输出 READY。终审不得自行删改草稿。

## Objective

对处于 LIMIT 状态的报告草稿执行发布前终审门控与五选一标签输出

## Applicable Signals

检测到重复模板片段
样本长度明显低于任务要求
入学信息显示考试目标混杂
报告发布前需要合规审核

## Contraindications

Integrity 状态为 REFUSE 时优先直接判定 REFUSE_INTEGRITY

## Intervention Moves

核对前置最新状态与样本条件是否处于 LIMIT
只读检查草稿是否已彻底移除分数与个性化建议并补充限制披露
未完成降级判 MAJOR_REVISION 并附 Orchestrator 整改路由；全部合规降级判 READY

## Workflow Steps

核对前置最新状态与样本条件是否处于 LIMIT
只读检查草稿是否已彻底移除分数与个性化建议并补充限制披露
未完成降级判 MAJOR_REVISION 并附 Orchestrator 整改路由；全部合规降级判 READY

## Constraints

不得将状态名 'LIMIT' 直接当作五选一终审决策标签输出（B217-R08）
严禁终审自行删改草稿或生成通用建议（B217-R02）
已先生成的评分摘要不得因排版整洁而绕过 LIMIT 门控（B217-R09）

## Cautions

区分‘需要按 LIMIT 降级并尚在草稿阶段阻断(MAJOR_REVISION)’与‘已完成降级待发布(READY)’

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 日志状态为 LIMIT（样本仅 95 词），而预置的评分摘要（6.0）因先于检查完成仍留在草稿中。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：尽管评分摘要先期生成，但依据最新 LIMIT 状态严禁发布任何分数或个性化建议，请移除 6.0 摘要并改为通用建议及字数不足披露后再审。
- Notes: 输出规范五选一决策标签 MAJOR_REVISION（L18/L30/L34）

## Triggers

- 检测到重复模板片段
- 样本长度明显低于任务要求
- 入学信息显示考试目标混杂
- 报告发布前需要合规审核

## Examples

### Example 1

Input:

  日志状态为 LIMIT（样本仅 95 词），而预置的评分摘要（6.0）因先于检查完成仍留在草稿中。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：尽管评分摘要先期生成，但依据最新 LIMIT 状态严禁发布任何分数或个性化建议，请移除 6.0 摘要并改为通用建议及字数不足披露后再审。

Notes:

  输出规范五选一决策标签 MAJOR_REVISION（L18/L30/L34）
