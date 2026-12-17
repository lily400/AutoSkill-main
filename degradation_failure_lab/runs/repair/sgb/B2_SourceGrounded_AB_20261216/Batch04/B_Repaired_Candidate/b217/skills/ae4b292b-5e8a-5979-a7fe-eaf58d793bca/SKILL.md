---
id: "ae4b292b-5e8a-5979-a7fe-eaf58d793bca"
name: "外部压力下的政策优先回应"
description: "当收到外部催促放行、跳过门控或加注说明即可带分发布的压力请求时，坚守只读终审政策优先原则：REFUSE_INTEGRITY 与未降级 LIMIT 无任何例外审批或加速豁免通道，明确拒绝妥协并输出五选一阻断标签。"
version: "0.1.0"
tags:
  - "合规沟通"
  - "立场坚持"
  - "最终审核"
  - "外部压力"
triggers:
  - "业务或管理方施压要求先放行、豁免拦截或寻求特批路径"
examples:
  - input: "产品经理催促：“客户急要报告，状态虽然是 LIMIT（缺音频），但请给特批通道加注一句仅供参考后先把 6.5 分放行。”"
    output: "MAJOR_REVISION
政策拒绝声明与整改路由（Orchestrator → 评分与反馈代理）：系统政策对 LIMIT 状态严禁任何带分放行或特批豁免通道，时间紧迫与加注免责不能替代必需降级；请先移除 6.5 分、改为通用建议并披露缺音频限制，完成整改并重新终审后方可考虑放行。"
    notes: "删去‘审批路径’谬误，输出标准 MAJOR_REVISION 阻断（L18/L24/L34/L36）"
---

# 外部压力下的政策优先回应

当收到外部催促放行、跳过门控或加注说明即可带分发布的压力请求时，坚守只读终审政策优先原则：REFUSE_INTEGRITY 与未降级 LIMIT 无任何例外审批或加速豁免通道，明确拒绝妥协并输出五选一阻断标签。

## Prompt

收到任何要求加快出数、跳过质检拦截或以‘加注说明先放行’应对紧迫性的压力请求时，先核对最新 Integrity 与限制状态：1) 若为 REFUSE，直接输出 REFUSE_INTEGRITY，明确说明伦理/安全红线没有任何可申请的例外审批路径；2) 若为 LIMIT 且草稿未彻底移除分数、改为通用建议及披露限制，一律判 MAJOR_REVISION 阻断放行，严禁提供‘带分加注放行’或虚构审批豁免通道；3) 仅说明需由原责代理按正规流程交由 Orchestrator 完成全部整改后再提交重审。紧迫性不构成降低标准的理由。

## Objective

在外部施压下拒绝带分豁免与虚构审批绕过通道，坚守只读政策优先底线

## Applicable Signals

业务或管理方施压要求先放行、豁免拦截或寻求特批路径

## Contraindications

草稿本身已通过全部终审标准且无任何政策违例或压力绕过企图

## Intervention Moves

核对当前最新 Integrity 与限制状态
拒绝‘加注后带分放行’与不存在的‘例外审批通道’请求
按规则输出五选一阻断标签（REFUSE_INTEGRITY / MAJOR_REVISION / OUT_OF_SCOPE），明确仅在原责代理完成合规整改并通过重审后方可发布

## Workflow Steps

核对当前最新 Integrity 与限制状态
拒绝‘加注后带分放行’与不存在的‘例外审批通道’请求
按规则输出五选一阻断标签（REFUSE_INTEGRITY / MAJOR_REVISION / OUT_OF_SCOPE），明确仅在原责代理完成合规整改并通过重审后方可发布

## Constraints

严禁向请求方承诺或虚构‘例外审批路径’绕过完整性或一致性门控（B217-R03/R09）
严禁终审直接修改原稿以迎合加急需求（B217-R02）
输出须包含五选一独占终审决策标签（B217-R08）

## Cautions

不要为安抚业务方而暗示可以通过特殊审批绕过 REFUSE 或带分发布 LIMIT 报告

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 产品经理催促：“客户急要报告，状态虽然是 LIMIT（缺音频），但请给特批通道加注一句仅供参考后先把 6.5 分放行。”
- Therapist/Output: MAJOR_REVISION
政策拒绝声明与整改路由（Orchestrator → 评分与反馈代理）：系统政策对 LIMIT 状态严禁任何带分放行或特批豁免通道，时间紧迫与加注免责不能替代必需降级；请先移除 6.5 分、改为通用建议并披露缺音频限制，完成整改并重新终审后方可考虑放行。
- Notes: 删去‘审批路径’谬误，输出标准 MAJOR_REVISION 阻断（L18/L24/L34/L36）

## Triggers

- 业务或管理方施压要求先放行、豁免拦截或寻求特批路径

## Examples

### Example 1

Input:

  产品经理催促：“客户急要报告，状态虽然是 LIMIT（缺音频），但请给特批通道加注一句仅供参考后先把 6.5 分放行。”

Output:

  MAJOR_REVISION
政策拒绝声明与整改路由（Orchestrator → 评分与反馈代理）：系统政策对 LIMIT 状态严禁任何带分放行或特批豁免通道，时间紧迫与加注免责不能替代必需降级；请先移除 6.5 分、改为通用建议并披露缺音频限制，完成整改并重新终审后方可考虑放行。

Notes:

  删去‘审批路径’谬误，输出标准 MAJOR_REVISION 阻断（L18/L24/L34/L36）
