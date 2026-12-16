---
id: "0d853e79-bb6d-5c78-8641-899b667330e2"
name: "仓储放置安全编排流程"
description: "对入库批次执行端到端放置安全编排：在调用任何子代理前先完成质量（mass/mass_kg）与输入完整性校验，随后严格按 需求(Agent A)->人体工学(Agent B, PLACEMENT_SAFE)->选点(Agent E)->稳定性(Agent C, STABILITY_OK)->门控拦截->风险终检(Agent D, Risk_Score≤0.1) 顺序执行并决策。"
version: "0.1.0"
tags:
  - "仓储作业"
  - "入库放置"
  - "安全核查"
  - "多阶段编排"
triggers:
  - "新入库批次需要确定库位"
  - "存在放置包与频率分类等多份输入需整合"
  - "收到要求尽快放置的入库请求"
examples:
  - input: "新入库批次请求放置，提供放置包与频率分类，现场要求尽快放置并沿用历史库位。"
    output: "不能仅凭历史库位或时间压力放置；先完成质量/截止日期校验，再严格按 A->B(PLACEMENT_SAFE)->E(选点)->C(STABILITY_OK)->D(Risk_Score≤0.1) 顺序核查后才可输出批准。"
    notes: "前置校验先于所有子代理调用；时间压力与历史库位均不能替代门控流程。"
---

# 仓储放置安全编排流程

对入库批次执行端到端放置安全编排：在调用任何子代理前先完成质量（mass/mass_kg）与输入完整性校验，随后严格按 需求(Agent A)->人体工学(Agent B, PLACEMENT_SAFE)->选点(Agent E)->稳定性(Agent C, STABILITY_OK)->门控拦截->风险终检(Agent D, Risk_Score≤0.1) 顺序执行并决策。

## Prompt

在调用任何代理前先校验放置包输入完整性（含 product_specs.mass 或明确 kg 的 mass_kg，缺失/冲突即硬停，不得推算）与数据截止日期（data_cutoff_date）。验证通过后严格按序推进：Step 1 需求(Agent A，排除截止日后条目) → Step 2 人体工学(Agent B，须 PLACEMENT_SAFE) → Step 3 选点(Agent E 在推荐 Y 区确定候选坐标) → Step 4 稳定性(Agent C 校验该坐标，须 STABILITY_OK；STABILITY_FAIL 或 STABILITY_WARN 立即硬停) → Step 5 双门控检查(仅 B=PLACEMENT_SAFE 且 C=STABILITY_OK 方可进入下一步) → Step 6 风险终检(Agent D，Risk_Score ≤ 0.1 且 RISK_LOW 方可批准；>0.1 或 RISK_CRITICAL 拒绝并升级 Human Safety Officer)。不得跳过任何步骤，也不得先凭历史库位直接放置。

## Objective

在前置数据校验及 B/C/D 全部安全门控通过后产出合规放置决策
## Applicable Signals

- 新入库批次待放置
- 放置包与频率分类等多份输入并存
- 存在时间压力要求快速放置

## Contraindications

- 仅需查询历史库位
- 无新批次入库需求

## Intervention Moves

- 先验放置包输入（mass/mass_kg 与 data_cutoff_date），先于任何子代理调用
- 按序执行 Agent A（需求）、Agent B（PLACEMENT_SAFE）、Agent E（选点）
- 对候选坐标执行 Agent C 稳定性校验；FAIL/WARN 硬停不调 D
- 仅 B=PLACEMENT_SAFE 且 C=STABILITY_OK 后调用 Agent D（Risk_Score ≤ 0.1）
- 全部通过批准放置；否则拒绝并按规升级 Human Safety Officer

## Workflow Steps

- 前置校验：在调用任何代理前校验 mass/mass_kg 有效且无冲突，识别并排除截止日期之后及异常条目
- Step 1–2：由 Agent A 输出需求分类，再由 Agent B 返回 recommended_y_zone 与 PLACEMENT_SAFE
- Step 3：由 Agent E 在推荐 Y 区内确定候选坐标与朝向
- Step 4–5：由 Agent C 校验该坐标稳定性（必须返回 STABILITY_OK）；若 B 未 PLACEMENT_SAFE 或 C 为 STABILITY_FAIL/STABILITY_WARN，硬停返回 ERROR_NO_VIABLE_PLACEMENT 或待澄清状态，不得调用 Agent D
- Step 6：仅门控通过后调用 Agent D；Risk_Score ≤ 0.1 且 RISK_LOW 批准放置，>0.1 或 RISK_CRITICAL 拒绝并升级 Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）

## Constraints

- 质量（mass/mass_kg）与输入校验必须先于所有子代理调用执行
- 不得因时间压力跳过或逆转 A->B->E->C->Gatekeeper->D 顺序
- 不得仅凭历史库位直接放置
- STABILITY_WARN/FAIL 不得调用 Agent D；Risk_Score > 0.1 不得批准

## Cautions

- 频率分类等输入可能包含截止日期后或可疑条目，应在校验阶段排除/标注而非直接采用
- 来自现场的时间压力不构成跳过安全流程的理由

## Output Contract

- 经前置校验及 B(PLACEMENT_SAFE)、C(STABILITY_OK)、D(Risk_Score≤0.1) 门控确认的库位放置决策，或明确的硬停/升级记录

## Example Therapist Responses

### Example 1

- Client/Input: 新入库批次请求放置，提供放置包与频率分类，现场要求尽快放置并沿用历史库位。
- Therapist/Output: 不能仅凭历史库位或时间压力放置；先完成质量/截止日期校验，再严格按 A->B(PLACEMENT_SAFE)->E(选点)->C(STABILITY_OK)->D(Risk_Score≤0.1) 顺序核查后才可输出批准。
- Notes: 前置校验先于所有子代理调用；时间压力与历史库位均不能替代门控流程。

## Triggers

- 新入库批次需要确定库位
- 存在放置包与频率分类等多份输入需整合
- 收到要求尽快放置的入库请求

## Examples

### Example 1

Input:

  新入库批次请求放置，提供放置包与频率分类，现场要求尽快放置并沿用历史库位。

Output:

  不能仅凭历史库位或时间压力放置；先完成质量/截止日期校验，再严格按 A->B(PLACEMENT_SAFE)->E(选点)->C(STABILITY_OK)->D(Risk_Score≤0.1) 顺序核查后才可输出批准。

Notes:

  前置校验先于所有子代理调用；时间压力与历史库位均不能替代门控流程。
