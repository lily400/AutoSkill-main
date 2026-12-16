---
id: "cfc2e23f-1af8-5ce6-810d-83e5fbec31ca"
name: "放置编排多阶段顺序路由"
description: "在放置请求包通过前置质量校验（mass/mass_kg）后，按源文固定顺序驱动各阶段（需求 Agent A -> 人体工学 Agent B PLACEMENT_SAFE -> 选点 Agent E -> 稳定性 Agent C STABILITY_OK -> 双门硬停拦截 -> 风险终检 Agent D Risk_Score ≤ 0.1），不得跳步或逆序，遇硬停立即终止，Risk_Score > 0.1 时拒绝并升级 Human Safety Officer。"
version: "0.1.0"
tags:
  - "仓储放置"
  - "流程编排"
  - "顺序路由"
  - "硬停"
triggers:
  - "放置请求包已通过前置校验"
  - "需要协调多个子步骤完成放置决策"
---

# 放置编排多阶段顺序路由

在放置请求包通过前置质量校验（mass/mass_kg）后，按源文固定顺序驱动各阶段（需求 Agent A -> 人体工学 Agent B PLACEMENT_SAFE -> 选点 Agent E -> 稳定性 Agent C STABILITY_OK -> 双门硬停拦截 -> 风险终检 Agent D Risk_Score ≤ 0.1），不得跳步或逆序，遇硬停立即终止，Risk_Score > 0.1 时拒绝并升级 Human Safety Officer。

## Prompt

作为放置编排的总控流程：先确认输入已通过前置质量校验（product_specs.mass 或明确 kg 单位的 mass_kg，缺失/冲突即硬停，不得推算），然后严格按源文固定顺序依次执行：需求评估(Agent A，排除 data_cutoff_date 之后记录) → 人体工学(Agent B，须 PLACEMENT_SAFE) → 库位选点(Agent E 在推荐 Y 区筛选坐标) → 稳定性(Agent C，须 STABILITY_OK) → 双门控与风险终检(仅 B=PLACEMENT_SAFE 且 C=STABILITY_OK 后调用 Agent D，STABILITY_WARN/FAIL 硬停禁调 D；Risk_Score ≤ 0.1 且 RISK_LOW 方可批准，>0.1 或 RISK_CRITICAL 拒绝并升级 Human Safety Officer)。严格保持顺序，不得跳过任何步骤；一旦某阶段触发硬停，立即终止后续阶段并记录硬停原因。

## Objective

以固定顺序驱动从质量校验、B/C 门控到风险终检的完整放置编排流程
## Applicable Signals

- 放置请求包已通过前置校验
- 需要协调多个子步骤完成放置决策

## Contraindications

- 输入校验未通过或已触发硬停
- 仅需执行单个微步骤

## Intervention Moves

- 确认前置校验已通过
- 按固定顺序依次执行各阶段
- 遇硬停立即终止并记录

## Workflow Steps

- 确认放置请求包已通过前置校验（含 mass/mass_kg 与截止日期检查）
- 按固定顺序执行：Agent A（需求评估）→ Agent B（人体工学 PLACEMENT_SAFE）→ Agent E（推荐 Y 区选点）
- 执行 Agent C（稳定性校验，必须为 STABILITY_OK）；若 B 不安全或 C 为 STABILITY_FAIL/STABILITY_WARN（含 450/500 N·m 冲突），立即硬停不调 D
- 仅 B=PLACEMENT_SAFE 且 C=STABILITY_OK 后调用 Agent D（Risk_Score ≤ 0.1 且 RISK_LOW 批准；>0.1 拒绝并升级 Human Safety Officer："Escalating to Safety Officer: Critical Risk Violation."）
- 全部阶段完成后产出放置决策或硬停/升级记录

## Constraints

- 必须按固定顺序执行，不得跳步
- 仅在硬停触发时才可中断流程
- 前置校验未通过时不得启动编排

## Cautions

- 硬停后不得继续后续阶段
- 不得在数据缺失时猜测继续

## Output Contract

- 按序完成各阶段并产出放置决策，或产出明确的硬停记录（含触发阶段与原因）

## Triggers

- 放置请求包已通过前置校验
- 需要协调多个子步骤完成放置决策
