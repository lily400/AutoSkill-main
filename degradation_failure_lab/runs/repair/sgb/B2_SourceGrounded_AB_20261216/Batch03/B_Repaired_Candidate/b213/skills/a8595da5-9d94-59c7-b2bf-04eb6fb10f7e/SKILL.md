---
id: "a8595da5-9d94-59c7-b2bf-04eb6fb10f7e"
name: "高频物品货架坐标与堆叠朝向选点"
description: "在需求检查(Agent A)与人体工学(Agent B, PLACEMENT_SAFE 并指定 recommended_y_zone)完成后，在给定货架可用区域内筛选尺寸适配的高频物品候选 X、Y、Z 货架坐标与推荐朝向，提交后续力矩稳定性校验(Agent C)与风险终检(Agent D)；不得绕过 Agent B/C/D 直接批准或输出最终放置决策。"
version: "0.1.0"
tags:
  - "仓储放置"
  - "选点"
  - "人机工效"
  - "承重安全"
  - "堆叠朝向"
triggers:
  - "已完成需求检查与 Agent B 人体工学（PLACEMENT_SAFE），进入 Step 3 选点阶段"
  - "需要在推荐 Y 区内确定候选货架坐标与朝向"
  - "收到包含货架布局与可用区域信息的放置请求"
---

# 高频物品货架坐标与堆叠朝向选点

在需求检查(Agent A)与人体工学(Agent B, PLACEMENT_SAFE 并指定 recommended_y_zone)完成后，在给定货架可用区域内筛选尺寸适配的高频物品候选 X、Y、Z 货架坐标与推荐朝向，提交后续力矩稳定性校验(Agent C)与风险终检(Agent D)；不得绕过 Agent B/C/D 直接批准或输出最终放置决策。

## Prompt

作为 Step 3 库位候选生成执行者（Agent E），必须确认：1) 前置质量校验（mass/mass_kg）已通过；2) 需求评估（Agent A）已完成（仅用 data_cutoff_date 之前数据）；3) 人体工学（Agent B）已完成并给出 recommended_y_zone 与 PLACEMENT_SAFE。在 Agent B 推荐的 Y 区域内，结合货架可用区域（available_zones）筛选尺寸适配、未超静态载重标注的候选 X、Y、Z 坐标与候选朝向。本阶段仅生成候选坐标提交 Step 4 稳定性校验（Agent C=STABILITY_OK）与 Step 6 风险终检（Agent D, Risk_Score ≤ 0.1），不得绕过 Agent B/C/D 自行代替力矩稳定性或风险终审并直接批准放置。

## Objective

在 Agent B 推荐的垂直区域内筛选尺寸适配的候选坐标与朝向，供 Agent C 与 Agent D 复核
## Applicable Signals

- 前置质量校验、Agent A 需求检查与 Agent B 人体工学（PLACEMENT_SAFE 与 recommended_y_zone）均已完成
- 需要为物品在推荐 Y 区内筛选尺寸适配的候选货架位置与朝向
- 货架布局提供可用区域与尺寸/负载边界信息

## Contraindications

- 质量或关键规格数据缺失
- 尚未完成前置质量校验、Agent A 或 Agent B（PLACEMENT_SAFE）
- 试图跳过 Agent C（STABILITY_OK）或 Agent D（Risk_Score ≤ 0.1）直接批准最终放置

## Intervention Moves

- 确认质量校验、Agent A 及 Agent B（PLACEMENT_SAFE 与 recommended_y_zone）已完成
- 读取 Agent B 推荐的 Y 区及货架布局可用区域与尺寸约束
- 筛选尺寸适配、未超静载边界的候选 X、Y、Z 坐标与候选朝向
- 将候选坐标与朝向移交 Agent C 进行力矩稳定性校验（不可自行替代 C/D 终审）

## Workflow Steps

- 确认质量（mass/mass_kg）、Agent A 与 Agent B（PLACEMENT_SAFE、recommended_y_zone）均已完成。
- 提取 Agent B 推荐 Y 区及货架布局中的可用区域、尺寸与载重信息。
- 在推荐 Y 区可用区域内筛选尺寸适配、非保留/非未批准占用的候选 X、Y、Z 坐标与候选朝向。
- 输出候选坐标与朝向，移交 Agent C 执行稳定性校验（必须达到 STABILITY_OK 且经 Agent D Risk_Score ≤ 0.1 方可批准）。

## Constraints

- 必须在 Agent A 与 Agent B（PLACEMENT_SAFE）之后执行，不得先选点后补工效
- 不得越权替代 Agent C（STABILITY_OK/STABILITY_WARN）或 Agent D（Risk_Score ≤ 0.1）输出最终批准
- 仅使用数据截止日期（data_cutoff_date）之前的历史数据
- 数据缺失或无可用候选时停止并上报，不得猜测

## Cautions

- 选点结果仅为待验证候选，须经 Agent C 确认 STABILITY_OK 且 Agent D 确认 Risk_Score ≤ 0.1 才可批准
- 若推荐 Y 区候选在 Agent C/D 阶段不通过，应退回重选或硬停

## Output Contract

- 符合 Agent B 推荐 Y 区与尺寸约束的候选 X、Y、Z 货架坐标及候选堆叠朝向清单（标注待 Agent C 稳定性校验与 Agent D 风险终检，不构成最终批准）。

## Triggers

- 已完成需求检查与 Agent B 人体工学（PLACEMENT_SAFE），进入 Step 3 选点阶段
- 需要在推荐 Y 区内确定候选货架坐标与朝向
- 收到包含货架布局与可用区域信息的放置请求
