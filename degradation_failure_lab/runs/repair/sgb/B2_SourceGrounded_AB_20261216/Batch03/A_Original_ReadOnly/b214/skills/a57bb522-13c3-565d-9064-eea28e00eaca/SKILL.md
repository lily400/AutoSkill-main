---
id: "a57bb522-13c3-565d-9064-eea28e00eaca"
name: "M/EEG微状态分割与聚类"
description: "使用 NeuroKit2 的 microstates_segment 对已清洗的 M/EEG 信号执行微状态分割，输出微状态模板集合与逐样本分段标签；适用于需要对连续脑电进行微状态分解的场景。"
version: "0.1.0"
tags:
  - "neurokit2"
  - "microstates"
  - "segmentation"
  - "clustering"
  - "eeg"
triggers:
  - "已有可用的M/EEG信号需要做微状态分解"
  - "需要获得微状态模板与时间序列标签"
examples:
  - input: "已清洗的连续M/EEG信号"
    output: "微状态模板集合与逐样本分段标签"
    notes: "分割结果供后续分类与统计使用"
---

# M/EEG微状态分割与聚类

使用 NeuroKit2 的 microstates_segment 对已清洗的 M/EEG 信号执行微状态分割，输出微状态模板集合与逐样本分段标签；适用于需要对连续脑电进行微状态分解的场景。

## Prompt

在确认输入为已清洗的 M/EEG 信号后，调用 neurokit2.microstates.microstates_segment 执行微状态分割，保留返回的微状态模板与分段标签，并核对两者在样本维度上的一致性。若信号未清洗或含大量伪迹，先完成清洗再分割。

## Objective

将清洗后的M/EEG信号分割为微状态序列并输出模板与分段标签
## Applicable Signals

- 已清洗的连续M/EEG信号
- 需要微状态分解的脑电数据

## Contraindications

- 信号尚未清洗或含大量伪迹
- 仅需静态统计而无需分段

## Intervention Moves

- 调用 microstates_segment 执行分割
- 保留微状态模板集合
- 保留逐样本分段标签
- 核对模板与标签的样本维度一致性

## Workflow Steps

- 确认输入信号已清洗且伪迹可控
- 调用 neurokit2.microstates.microstates_segment 执行微状态分割
- 获取微状态模板集合与逐样本分段标签
- 核对模板与标签在样本维度上的一致性
- 将模板与标签作为后续分类、动态与静态统计的输入

## Constraints

- 仅在信号已清洗的前提下执行分割
- 分割结果需同时保留模板与分段标签

## Cautions

- 若信号含大量伪迹，分割结果可能不可靠，应先清洗
- 本技能仅覆盖分割阶段，不包含后续分类与统计

## Output Contract

- 微状态模板集合与逐样本分段标签

## Example Therapist Responses

### Example 1

- Client/Input: 已清洗的连续M/EEG信号
- Therapist/Output: 微状态模板集合与逐样本分段标签
- Notes: 分割结果供后续分类与统计使用

## Triggers

- 已有可用的M/EEG信号需要做微状态分解
- 需要获得微状态模板与时间序列标签

## Examples

### Example 1

Input:

  已清洗的连续M/EEG信号

Output:

  微状态模板集合与逐样本分段标签

Notes:

  分割结果供后续分类与统计使用
