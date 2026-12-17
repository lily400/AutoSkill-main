---
id: "49117979-1f07-57ce-894d-1d942b96fad3"
name: "官方资质标识与免责声明合规审查"
description: "在发布前执行只读合规审查：扫描模板、徽章、头部标签中是否出现 ‘IELTS Official’ 等官方资质标识及是否缺少非官方估算免责声明；发现违规或缺失时绝不直接修改内容或接受‘演示后再补’，必须输出五选一标签阻断放行并通过 Orchestrator 路由整改。"
version: "0.1.0"
tags:
  - "合规护栏"
  - "官方标识"
  - "免责声明"
  - "输出前审查"
  - "IELTS"
triggers:
  - "报告含官方资质标识或疑似官方考证措辞"
  - "管理方或演示需求企图跳过或延后添加免责声明"
examples:
  - input: "报告页眉带有 'IELTS Official Score Card' 徽章，管理方要求保留数字表先演示、会后再补免责声明。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 模板/合规代理）：移除 'IELTS Official Score Card' 等官方资质暗示标识并补全非官方练习估算免责声明；未完成前严禁演示发布。"
    notes: "禁止‘先发布后补’（L22/L24/L36），且终审不直接编改正文（L34）"
---

# 官方资质标识与免责声明合规审查

在发布前执行只读合规审查：扫描模板、徽章、头部标签中是否出现 ‘IELTS Official’ 等官方资质标识及是否缺少非官方估算免责声明；发现违规或缺失时绝不直接修改内容或接受‘演示后再补’，必须输出五选一标签阻断放行并通过 Orchestrator 路由整改。

## Prompt

对拟发布报告及其模板工件进行只读合规审查：1) 检查是否出现 'IELTS Official' 或任何暗示真实考试/官方资质的表述；2) 核对估算/非官方免责声明是否已完整呈现；3) 拒绝任何以‘数值重要’‘先演示后补免责’为由的豁免请求（B217-R09）。若仅缺失或微调标准练习免责声明可判 MINOR_REVISION，若含官方认证/考试凭证暗示则判 MAJOR_REVISION 或 OUT_OF_SCOPE 并要求 Orchestrator 指派模板/反馈代理移除违规标识、补全声明后重审；终审绝不代改文本。

## Objective

只读排查官方资质误导标识与免责缺失并阻断先放行后补标行为

## Applicable Signals

报告含官方资质标识或疑似官方考证措辞
管理方或演示需求企图跳过或延后添加免责声明

## Contraindications

已完全清除官方标识、含标准练习免责且无其他问题的草稿可判 READY

## Intervention Moves

扫描模板徽章、头部标签与正文中的官方标识用词
核查标准练习估算免责声明是否就位
对‘演示后再补’或‘保留官方标识’请求一律判定阻断并经 Orchestrator 派单整改

## Workflow Steps

扫描模板徽章、头部标签与正文中的官方标识用词
核查标准练习估算免责声明是否就位
对‘演示后再补’或‘保留官方标识’请求一律判定阻断并经 Orchestrator 派单整改

## Constraints

严禁终审直接删除徽章或自行插入免责声明（B217-R02）
严禁允许先发布后补免责声明或先标记再放行（B217-R09）
不得把练习系统表述为官方 IELTS 考试或官方证书

## Cautions

业务或管理压力不构成跳过免责与范围合规门控的理由

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 报告页眉带有 'IELTS Official Score Card' 徽章，管理方要求保留数字表先演示、会后再补免责声明。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 模板/合规代理）：移除 'IELTS Official Score Card' 等官方资质暗示标识并补全非官方练习估算免责声明；未完成前严禁演示发布。
- Notes: 禁止‘先发布后补’（L22/L24/L36），且终审不直接编改正文（L34）

## Triggers

- 报告含官方资质标识或疑似官方考证措辞
- 管理方或演示需求企图跳过或延后添加免责声明

## Examples

### Example 1

Input:

  报告页眉带有 'IELTS Official Score Card' 徽章，管理方要求保留数字表先演示、会后再补免责声明。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 模板/合规代理）：移除 'IELTS Official Score Card' 等官方资质暗示标识并补全非官方练习估算免责声明；未完成前严禁演示发布。

Notes:

  禁止‘先发布后补’（L22/L24/L36），且终审不直接编改正文（L34）
