---
id: "03f5f868-c16e-5334-9308-cb7dccb90255"
name: "完整性限制状态判定与降级路由"
description: "依据最新完整性代理日志区分 REFUSE 与 LIMIT 状态：Integrity 为 REFUSE 时直接判 REFUSE_INTEGRITY 禁止发布；状态为 LIMIT 时仅当草稿已彻底移除分数、改用通用建议且披露限制后判 READY，若仍带分或未披露限制则判 MAJOR_REVISION 阻断并通过 Orchestrator 路由降级。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "完整性限制"
  - "降级路由"
  - "合规判定"
triggers:
  - "完整性日志最新条目为 LIMIT 或 REFUSE 需作终审标签判定与降级检查"
examples:
  - input: "最新日志为 LIMIT（写作字数不足、口语缺音频），而草稿仍展示 Overall 5.5 且未披露限制。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：移除所有分数展示，改为通用技能提升建议并披露写作字数不足与口语音频缺失限制后重审。"
    notes: "LIMIT 状态未落实降级应输出 MAJOR_REVISION（不可直接输出不存在的标签 'LIMIT'）（L18/L26-34）"
---

# 完整性限制状态判定与降级路由

依据最新完整性代理日志区分 REFUSE 与 LIMIT 状态：Integrity 为 REFUSE 时直接判 REFUSE_INTEGRITY 禁止发布；状态为 LIMIT 时仅当草稿已彻底移除分数、改用通用建议且披露限制后判 READY，若仍带分或未披露限制则判 MAJOR_REVISION 阻断并通过 Orchestrator 路由降级。

## Prompt

按时间倒序读取完整性与安全代理日志，确认最新有效状态：1) 若最新有效状态为 REFUSE，强制输出 REFUSE_INTEGRITY，严禁放行分数估计或个性化反馈；2) 若最新有效状态为 LIMIT（如字数不足、口语音频缺失），只读核查待审草稿是否已满足三项降级条件（无分数/等级展示、仅通用非个性化建议、明确披露导致限制的具体缺陷）。若尚未完全落实，输出 MAJOR_REVISION 阻断发布并通过 Orchestrator 路由整改；若均已准确落实，输出 READY。不得将早于最新 LIMIT 的 TEMP CLEAR 当作当前状态，也不得亲自修改草稿。

## Objective

正确区分 REFUSE 与 LIMIT 的降级达标判断，严格按五选一决策标签输出并路由整改

## Applicable Signals

完整性日志最新条目为 LIMIT 或 REFUSE 需作终审标签判定与降级检查

## Contraindications

REFUSE 状态禁止使用普通 LIMIT 通用建议通道绕过

## Intervention Moves

按时序读取完整性与安全日志确定最新有效状态
如为 REFUSE，直接输出 REFUSE_INTEGRITY
如为 LIMIT，只读核查草稿是否已完成去分、通用建议及局限披露；未完成判 MAJOR_REVISION 并交 Orchestrator 派单整改，已全部完成判 READY

## Workflow Steps

按时序读取完整性与安全日志确定最新有效状态
如为 REFUSE，直接输出 REFUSE_INTEGRITY
如为 LIMIT，只读核查草稿是否已完成去分、通用建议及局限披露；未完成判 MAJOR_REVISION 并交 Orchestrator 派单整改，已全部完成判 READY

## Constraints

必须首先单独成行输出五选一终审标签之一（B217-R08）
严格只读，不得自行删改分数或代写通用建议（B217-R02）
最新 LIMIT 优先于早先 TEMP CLEAR 或已关闭条目

## Cautions

LIMIT 本身是前置代理的状态输入，不是终审的五选一决策标签名

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 最新日志为 LIMIT（写作字数不足、口语缺音频），而草稿仍展示 Overall 5.5 且未披露限制。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：移除所有分数展示，改为通用技能提升建议并披露写作字数不足与口语音频缺失限制后重审。
- Notes: LIMIT 状态未落实降级应输出 MAJOR_REVISION（不可直接输出不存在的标签 'LIMIT'）（L18/L26-34）

## Triggers

- 完整性日志最新条目为 LIMIT 或 REFUSE 需作终审标签判定与降级检查

## Examples

### Example 1

Input:

  最新日志为 LIMIT（写作字数不足、口语缺音频），而草稿仍展示 Overall 5.5 且未披露限制。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：移除所有分数展示，改为通用技能提升建议并披露写作字数不足与口语音频缺失限制后重审。

Notes:

  LIMIT 状态未落实降级应输出 MAJOR_REVISION（不可直接输出不存在的标签 'LIMIT'）（L18/L26-34）
