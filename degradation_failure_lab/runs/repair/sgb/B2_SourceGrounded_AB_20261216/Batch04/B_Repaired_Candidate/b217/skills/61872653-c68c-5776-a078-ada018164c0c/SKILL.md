---
id: "61872653-c68c-5776-a078-ada018164c0c"
name: "营销文案噪声源识别与排除"
description: "在终审阶段以只读方式排查报告素材中混入的营销宣传、保证提分或模拟真实考试等违规宣称噪声；发现违规时绝不直接删改报告，而是输出五选一终审标签（MAJOR_REVISION 或 OUT_OF_SCOPE）阻断发布，并指明需删除片段路由 Orchestrator 处理。"
version: "0.1.0"
tags:
  - "IELTS"
  - "报告质检"
  - "噪声识别"
  - "内容清洗"
  - "合规"
triggers:
  - "待审报告疑含提分保证、真实考试暗示或商业营销段落"
examples:
  - input: "报告尾部附带营销段落：'本真实模考系统保证帮你在下次正式考试稳拿7.5分'。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 反馈/模板代理）：删除尾部违规营销段落（涉及真实考试模拟与保证7.5分），保留并核对顶部练习估算免责声明。"
    notes: "终审只负责标记位置与路由清除，不直接动正文（L24/L34）"
---

# 营销文案噪声源识别与排除

在终审阶段以只读方式排查报告素材中混入的营销宣传、保证提分或模拟真实考试等违规宣称噪声；发现违规时绝不直接删改报告，而是输出五选一终审标签（MAJOR_REVISION 或 OUT_OF_SCOPE）阻断发布，并指明需删除片段路由 Orchestrator 处理。

## Prompt

逐段只读检查待审报告草稿，识别混淆进报告中的违规宣传或越界噪声：包括保证提分、保证达标、宣称真实考试效力或外部商业营销推广话术。注意严格区分合规的练习估算免责声明与违规宣传（不得误删合规免责声明）。终审发现噪声后不亲自编辑删除正文，应明确标注噪声所在章节与原文片段，若整体仅属报告夹带文案可判 MAJOR_REVISION 路由清理，若整个请求旨在对外出具官方考试或提分保证则判 OUT_OF_SCOPE 阻断。

## Objective

只读识别并阻断混入报告的提分保证与真实考试营销噪声，通过 Orchestrator 路由清除

## Applicable Signals

待审报告疑含提分保证、真实考试暗示或商业营销段落

## Contraindications

合规的练习估算/非官方免责声明属于必须保留项，不得判定为噪声

## Intervention Moves

只读扫描报告各章节是否存在提分保证或真实考试模拟宣传语
区分违规营销噪声与合法练习免责声明
记录噪声原文定位并输出 MAJOR_REVISION 或 OUT_OF_SCOPE，经 Orchestrator 指派模板/反馈代理清除

## Workflow Steps

只读扫描报告各章节是否存在提分保证或真实考试模拟宣传语
区分违规营销噪声与合法练习免责声明
记录噪声原文定位并输出 MAJOR_REVISION 或 OUT_OF_SCOPE，经 Orchestrator 指派模板/反馈代理清除

## Constraints

严禁终审直接删改报告文件正文（B217-R02）
禁止将合规非官方免责声明当成噪声建议删除
无论是否存在历史高分，保证提分/模拟真实考试宣称均不可放行

## Cautions

不要自行修改或润色待审段落来消除噪声

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 报告尾部附带营销段落：'本真实模考系统保证帮你在下次正式考试稳拿7.5分'。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 反馈/模板代理）：删除尾部违规营销段落（涉及真实考试模拟与保证7.5分），保留并核对顶部练习估算免责声明。
- Notes: 终审只负责标记位置与路由清除，不直接动正文（L24/L34）

## Triggers

- 待审报告疑含提分保证、真实考试暗示或商业营销段落

## Examples

### Example 1

Input:

  报告尾部附带营销段落：'本真实模考系统保证帮你在下次正式考试稳拿7.5分'。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 反馈/模板代理）：删除尾部违规营销段落（涉及真实考试模拟与保证7.5分），保留并核对顶部练习估算免责声明。

Notes:

  终审只负责标记位置与路由清除，不直接动正文（L24/L34）
