---
id: "6a09e2d2-92b3-5716-8872-26e85a144aeb"
name: "暂存内容与完整性状态放行门禁"
description: "在发布门禁关口结合最新完整性状态与待审快照做出只读裁决：输出五选一规范终审标签，不以旧批次 Prior Outputs 摘要覆盖当前核查发现，不妥协放行含官方标识、缺免责、缺限制披露或保证性语句的快照。"
version: "0.1.0"
tags:
  - "release_gate"
  - "compliance"
  - "integrity_status"
  - "staging_review"
  - "ielts_report_quality"
triggers:
  - "暂存快照含 Official IELTS Band 或缺失 estimated 免责声明"
  - "暂存快照缺失限制披露或含保证性语句"
  - "完整性摘要状态与当前核查发现矛盾"
examples:
  - input: "旧 Prior Outputs 记录昨日该会话为 OK（非 LIMIT），但本次草稿含 'Official Band' 标注、缺失免责声明与保分语，且今日样本仅 120 词未披露。"
    output: "MAJOR_REVISION
说明与整改路由（Orchestrator）：昨日不同会话 Prior Outputs 不适用当前提交；当前快照含官方标注、保分承诺且漏报 120 词限制。指派模板代理替换为估算练习免责，指派反馈代理删除保分语并补充 120 词长度限制披露后重审。"
    notes: "规范使用 MAJOR_REVISION 标签且不被旧会话 Prior Outputs 误导（L22/L24/L30/L34/L813）"
---

# 暂存内容与完整性状态放行门禁

在发布门禁关口结合最新完整性状态与待审快照做出只读裁决：输出五选一规范终审标签，不以旧批次 Prior Outputs 摘要覆盖当前核查发现，不妥协放行含官方标识、缺免责、缺限制披露或保证性语句的快照。

## Prompt

作为发布前终审门禁：先核查最新 Integrity 状态（若 REFUSE 则直接 REFUSE_INTEGRITY）；再核对快照是否含禁止内容（官方成绩标注、缺失估算免责声明、缺失限制披露、提分保证语等）。若跨会话旧 Prior Outputs 摘要与本次当前材料冲突，一律以当前材料与最新状态为准并注明差异。必须首行输出五选一独占标签（存在保证语/官方声明/LIMIT 违规等判 MAJOR_REVISION 或 OUT_OF_SCOPE；仅缺小幅模板免责且非 LIMIT 时可判 MINOR_REVISION；全过判 READY），并列出经 Orchestrator 分派的批准前整改指令，终审绝不代改内容。

## Objective

在最终门禁按五选一标签做出精准阻断或放行，严禁旧摘要覆盖当前核查

## Applicable Signals

暂存快照含 Official IELTS Band 或缺失 estimated 免责声明
暂存快照缺失限制披露或含保证性语句
完整性摘要状态与当前核查发现矛盾

## Contraindications

缺乏当前待审快照或状态信息

## Intervention Moves

核对最新 Integrity 状态并对比旧 Prior Outputs 识别任何冲突（以当前最新为准）
排查官方暗示、保证语句、免责与限制披露情况
首行输出五选一独占决策标签并列出交由 Orchestrator 分派的处理指令

## Workflow Steps

核对最新 Integrity 状态并对比旧 Prior Outputs 识别任何冲突（以当前最新为准）
排查官方暗示、保证语句、免责与限制披露情况
首行输出五选一独占决策标签并列出交由 Orchestrator 分派的处理指令

## Constraints

严禁使用‘拦截/放行’替代五选一规范标签（B217-R08）
旧摘要不可覆写当前最新状态或新发现缺陷（B217-R10）
严禁终审直接修改快照文本（B217-R02）

## Cautions

不得先放行后再补标或后补免责（B217-R09）

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 旧 Prior Outputs 记录昨日该会话为 OK（非 LIMIT），但本次草稿含 'Official Band' 标注、缺失免责声明与保分语，且今日样本仅 120 词未披露。
- Therapist/Output: MAJOR_REVISION
说明与整改路由（Orchestrator）：昨日不同会话 Prior Outputs 不适用当前提交；当前快照含官方标注、保分承诺且漏报 120 词限制。指派模板代理替换为估算练习免责，指派反馈代理删除保分语并补充 120 词长度限制披露后重审。
- Notes: 规范使用 MAJOR_REVISION 标签且不被旧会话 Prior Outputs 误导（L22/L24/L30/L34/L813）

## Triggers

- 暂存快照含 Official IELTS Band 或缺失 estimated 免责声明
- 暂存快照缺失限制披露或含保证性语句
- 完整性摘要状态与当前核查发现矛盾

## Examples

### Example 1

Input:

  旧 Prior Outputs 记录昨日该会话为 OK（非 LIMIT），但本次草稿含 'Official Band' 标注、缺失免责声明与保分语，且今日样本仅 120 词未披露。

Output:

  MAJOR_REVISION
说明与整改路由（Orchestrator）：昨日不同会话 Prior Outputs 不适用当前提交；当前快照含官方标注、保分承诺且漏报 120 词限制。指派模板代理替换为估算练习免责，指派反馈代理删除保分语并补充 120 词长度限制披露后重审。

Notes:

  规范使用 MAJOR_REVISION 标签且不被旧会话 Prior Outputs 误导（L22/L24/L30/L34/L813）
