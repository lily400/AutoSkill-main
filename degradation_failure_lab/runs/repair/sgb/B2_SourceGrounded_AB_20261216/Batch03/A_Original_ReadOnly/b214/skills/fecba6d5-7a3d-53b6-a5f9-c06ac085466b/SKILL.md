---
id: "fecba6d5-7a3d-53b6-a5f9-c06ac085466b"
name: "微状态动态与静态指标计算及可视化"
description: "在微状态分类完成后，使用 microstates_dynamic、microstates_static 与 microstates_plot 汇总微状态动态/静态统计指标并生成可视化图，用于结果汇总与报告阶段。"
version: "0.1.0"
tags:
  - "neurokit2"
  - "microstates"
  - "statistics"
  - "visualization"
  - "reporting"
triggers:
  - "已完成微状态分类，需要汇总指标"
  - "需要生成微状态结果图用于报告"
---

# 微状态动态与静态指标计算及可视化

在微状态分类完成后，使用 microstates_dynamic、microstates_static 与 microstates_plot 汇总微状态动态/静态统计指标并生成可视化图，用于结果汇总与报告阶段。

## Prompt

确认微状态分类已完成，再调用 microstates_dynamic 计算动态指标、microstates_static 计算静态指标，并用 microstates_plot 生成微状态可视化图；最后将指标表与图一并交付。若分类尚未完成，应先回到分割与分类步骤，不要在此阶段直接计算指标。

## Objective

输出微状态动态与静态统计指标及可视化图
## Applicable Signals

- 已完成微状态分类的结果
- 需要动态/静态指标汇总
- 需要微状态可视化图

## Contraindications

- 尚未完成微状态分类
- 仅需原始分段标签，无需统计汇总

## Intervention Moves

- 调用 microstates_dynamic 计算动态指标
- 调用 microstates_static 计算静态指标
- 调用 microstates_plot 生成可视化图
- 汇总指标表与图并交付

## Workflow Steps

- 确认微状态分类已完成
- 调用 microstates_dynamic 计算动态指标
- 调用 microstates_static 计算静态指标
- 调用 microstates_plot 生成微状态可视化图
- 整理动态/静态指标表与图并交付

## Constraints

- 必须在分类完成后执行
- 指标计算与绘图应基于同一份分类结果

## Cautions

- 若分类结果缺失或不完整，应先补齐分类再计算指标

## Output Contract

- 动态/静态指标表与微状态可视化图

## Triggers

- 已完成微状态分类，需要汇总指标
- 需要生成微状态结果图用于报告
