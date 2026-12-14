---
id: "9a12e489-5f3c-517a-a716-58f5549f3cb5"
name: "同阶段实体规范排序"
description: "当同一仿真阶段内需要确定多个实体的处理先后顺序时，按 VehicleID 升序、再按 NodeID 升序排序，除非规则已明确指定其他优先级。用于消除阶段内处理歧义。"
version: "0.1.0"
tags:
  - "确定性排序"
  - "规范键排序"
  - "阶段内处理"
  - "AFN"
triggers:
  - "同一阶段内多个车辆或节点需要确定处理先后"
  - "规则未指定其他优先级顺序"
---

# 同阶段实体规范排序

当同一仿真阶段内需要确定多个实体的处理先后顺序时，按 VehicleID 升序、再按 NodeID 升序排序，除非规则已明确指定其他优先级。用于消除阶段内处理歧义。

## Prompt

在单个 tick 的某一阶段内，若需要对实体排序且规则未指定其他优先级，则采用规范排序键：先按 VehicleID 升序，VehicleID 相同时再按 NodeID 升序。若规则已明确给出不同优先级（如信号、优先级规则），以规则为准，不套用本排序。

## Objective

在阶段内需要排序时提供确定性的实体处理顺序，避免歧义。
## Applicable Signals

- 同一阶段内存在多个待处理实体且顺序影响结果
- 规则未给出其他优先级

## Contraindications

- 规则已明确指定不同优先级顺序

## Intervention Moves

- 识别当前阶段是否需要实体排序
- 按 VehicleID 升序排列
- VehicleID 相同时按 NodeID 升序排列
- 输出确定的处理序列

## Workflow Steps

- 确认当前处于同一阶段且需要实体排序
- 检查规则是否已指定其他优先级；若有则遵循规则
- 否则按 VehicleID 升序排序
- VehicleID 相同时按 NodeID 升序排序
- 输出最终处理序列

## Constraints

- 仅在规则未指定其他优先级时使用
- 排序键固定为 VehicleID 再 NodeID，均为升序

## Cautions

- 若规则另有优先级规定，本排序不适用

## Output Contract

- 按 VehicleID 再 NodeID 升序确定的实体处理序列。

## Triggers

- 同一阶段内多个车辆或节点需要确定处理先后
- 规则未指定其他优先级顺序
