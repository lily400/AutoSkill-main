---
id: "6cc5cd84-851c-5f4c-b7a1-ff10adf96d17"
name: "微状态数据清洗与峰值提取"
description: "在M/EEG微状态分割前，使用microstates_clean对信号进行预处理清洗，并使用microstates_peaks定位全局场功率峰值点；适用于分割前的数据准备阶段。"
version: "0.1.0"
tags:
  - "neurokit2"
  - "microstates"
  - "preprocessing"
  - "peak_detection"
  - "eeg"
triggers:
  - "微状态分割前需要去除伪迹或标准化"
  - "需要定位全局场功率峰值"
---

# 微状态数据清洗与峰值提取

在M/EEG微状态分割前，使用microstates_clean对信号进行预处理清洗，并使用microstates_peaks定位全局场功率峰值点；适用于分割前的数据准备阶段。

## Prompt

在微状态分割之前执行本微技能：先调用microstates_clean对M/EEG数据进行清洗与标准化，再调用microstates_peaks定位全局场功率峰值点，输出清洗后的信号与峰值索引，供后续分割步骤使用。仅执行清洗与峰值提取，不进行分割、分类或统计。

## Objective

清洗M/EEG数据并定位微状态峰值点
## Applicable Signals

- 微状态分割前需要去除伪迹或标准化
- 需要定位全局场功率峰值

## Contraindications

- 数据已清洗且峰值已提供
- 仅需最终统计结果

## Intervention Moves

- 调用microstates_clean对M/EEG数据进行清洗与标准化
- 调用microstates_peaks定位全局场功率峰值点

## Workflow Steps

- 确认输入为待处理的M/EEG数据且尚未完成清洗与峰值提取
- 调用microstates_clean进行清洗与标准化
- 调用microstates_peaks提取全局场功率峰值索引
- 输出清洗后的信号与峰值索引，交由后续分割步骤

## Constraints

- 仅执行清洗与峰值提取，不进行分割、分类或统计
- 输入数据须为尚未清洗或尚未提取峰值的M/EEG数据

## Cautions

- 若数据已清洗且峰值已提供，应跳过本步骤
- 若仅需最终统计结果，不应调用本微技能

## Output Contract

- 返回清洗后的信号与峰值索引，作为分割步骤的输入。

## Triggers

- 微状态分割前需要去除伪迹或标准化
- 需要定位全局场功率峰值
