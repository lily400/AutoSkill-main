---
id: "3a153723-1b2e-5753-beb2-8ac6176f9512"
name: "阶段内实体规范排序规则"
description: "当同一仿真阶段内需要确定多个实体的处理先后顺序，且规则未另行指定优先级时，按 VehicleID 升序、再按 NodeID 升序确定确定性处理序列，以消除同阶段内处理顺序的歧义。"
version: "0.1.0"
tags:
  - "确定性排序"
  - "规范键排序"
  - "阶段内处理"
  - "AFN仿真"
triggers:
  - "同一阶段内多个实体需要确定处理先后"
  - "规则未指定其他优先级"
  - "需要消除同阶段内处理顺序的歧义"
---

# 阶段内实体规范排序规则

当同一仿真阶段内需要确定多个实体的处理先后顺序，且规则未另行指定优先级时，按 VehicleID 升序、再按 NodeID 升序确定确定性处理序列，以消除同阶段内处理顺序的歧义。

## Prompt

在某一阶段内需要为实体排序时，先按 VehicleID 升序排列；VehicleID 相同时再按 NodeID 升序排列。若规则已为该阶段或该实体类型明确指定了不同优先级，则遵循该优先级，不套用本规范排序。输出最终确定的实体处理序列。

## Objective

在阶段内以规范顺序确定性地处理实体
## Applicable Signals

- 同一阶段内多个实体需要确定处理先后
- 规则未指定其他优先级

## Contraindications

- 规则已明确指定不同优先级
- 实体无需排序

## Intervention Moves

- 按 VehicleID 升序排列实体
- VehicleID 相同时按 NodeID 升序排列
- 输出确定的实体处理序列

## Workflow Steps

- 确认当前处于同一阶段且需要实体排序
- 确认规则未对该阶段指定其他优先级
- 按 VehicleID 升序排序
- 对 VehicleID 相同的实体按 NodeID 升序排序
- 输出最终实体处理序列

## Constraints

- 仅在规则未指定其他优先级时使用本规范排序
- 排序键顺序固定为 VehicleID 优先、NodeID 次之

## Cautions

- 若规则已明确指定不同优先级，应遵循该优先级而非本规范排序

## Output Contract

- 按 VehicleID 再 NodeID 升序确定的实体处理序列

## Triggers

- 同一阶段内多个实体需要确定处理先后
- 规则未指定其他优先级
- 需要消除同阶段内处理顺序的歧义
