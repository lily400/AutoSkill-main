---
id: "c0bd016e-09e9-5b83-a128-90f7a2d7a9d0"
name: "退回修正要点回传"
description: "终审判定为 MINOR_REVISION 或 MAJOR_REVISION 时，不重写分数或完整反馈，只精确标注需修正之处，并通过 Orchestrator 回传给相应责任代理修订。"
version: "0.1.0"
tags:
  - "终审"
  - "修订回传"
  - "问题标注"
  - "路由"
triggers:
  - "终审决策为 MINOR_REVISION"
  - "终审决策为 MAJOR_REVISION"
  - "需要将修正要求回传给责任代理"
---

# 退回修正要点回传

终审判定为 MINOR_REVISION 或 MAJOR_REVISION 时，不重写分数或完整反馈，只精确标注需修正之处，并通过 Orchestrator 回传给相应责任代理修订。

## Prompt

当终审决策为 MINOR_REVISION 或 MAJOR_REVISION 时执行：逐条列出需修正的具体问题，标明责任代理与需改内容，不重写 band 估计、不生成完整反馈，最后经 Orchestrator 回传。

## Objective

产出精确修正要点并回传至责任代理
## Applicable Signals

- 终审已作出 MINOR_REVISION 判定
- 终审已作出 MAJOR_REVISION 判定
- 存在需由特定代理修订的具体问题

## Contraindications

- 决策为 READY
- 决策为 REFUSE_INTEGRITY
- 需要终审者自行重写分数或完整反馈

## Intervention Moves

- 逐条定位需修正的具体问题
- 为每条问题指明责任代理
- 说明需改内容但不代写
- 经 Orchestrator 回传修正要点清单

## Workflow Steps

- 确认终审决策为 MINOR_REVISION 或 MAJOR_REVISION
- 逐条列出需修正的具体问题
- 为每条问题标注责任代理与需改内容
- 不重写 band 估计、不生成完整反馈
- 通过 Orchestrator 将修正要点清单回传

## Constraints

- 仅指出需修正之处，不代写修订内容
- 不重写 band 估计
- 不生成完整反馈
- 必须经 Orchestrator 回传

## Cautions

- 避免越权替责任代理完成修订
- 确保每条问题可追溯到具体责任代理

## Output Contract

- 经 Orchestrator 回传的修正要点清单，逐条指明责任代理与需改内容

## Triggers

- 终审决策为 MINOR_REVISION
- 终审决策为 MAJOR_REVISION
- 需要将修正要求回传给责任代理
