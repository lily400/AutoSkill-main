---
id: "4b99a9b8-836b-5217-a491-53cc71ff9a4a"
name: "敏感性系数排序与主导因子监测"
description: "依据敏感性系数降序识别主导风险因子，检测不稳定信号，并据此设定关键因子的监测频率与优先级。适用于已提供敏感性系数排名、需要确定监测重点与频率的场景。"
version: "0.1.0"
tags:
  - "敏感性分析"
  - "因子诊断"
  - "监测优先级"
  - "灾害风险分析"
triggers:
  - "提供敏感性系数排名"
  - "需确定监测重点与监测频率"
  - "需要识别主导风险因子"
examples:
  - input: "敏感性系数：rainfall_intensity 0.58，soil_saturation 0.31，upstream_river_stage 0.22，drainage_capacity_index 0.14；instability_detected: true"
    output: "主导因子：rainfall_intensity（0.58）与 soil_saturation（0.31）；存在不稳定信号，建议对二者以 10–15 分钟间隔监测。"
    notes: "排序与监测建议，不涉及区间或模拟"
---

# 敏感性系数排序与主导因子监测

依据敏感性系数降序识别主导风险因子，检测不稳定信号，并据此设定关键因子的监测频率与优先级。适用于已提供敏感性系数排名、需要确定监测重点与频率的场景。

## Prompt

读取敏感性系数排名，按系数降序排列因子并标注主导因子；检查是否存在不稳定信号；结合主导因子给出监测优先级与监测频率建议。仅输出因子排序、主导因子清单与监测建议，不扩展到概率区间或模拟结论。

## Objective

识别主导风险因子并确定监测优先级
## Applicable Signals

- 已给出各因子的敏感性系数数值
- 存在不稳定信号标记
- 需要据此安排关键因子监测频率

## Contraindications

- 无敏感性系数数据
- 仅需总体概率结论
- 需要区间估计或模拟结果而非因子排序

## Intervention Moves

- 按敏感性系数降序排列因子
- 标注主导因子（系数最高者）
- 检查并记录不稳定信号
- 对主导因子设定更高监测频率

## Workflow Steps

- 提取各因子及其敏感性系数
- 按系数降序排序并识别主导因子
- 检查不稳定信号并记录
- 依据主导因子给出监测优先级与频率建议

## Constraints

- 仅基于提供的敏感性系数进行排序
- 监测频率建议须与主导因子对应
- 不涉及概率区间或模拟结论

## Cautions

- 系数接近时不宜过度强调单一因子
- 不稳定信号存在时应提示提高监测频率

## Output Contract

- 主导因子清单与监测频率建议，包含降序因子排序、主导因子标注及不稳定信号说明。

## Example Therapist Responses

### Example 1

- Client/Input: 敏感性系数：rainfall_intensity 0.58，soil_saturation 0.31，upstream_river_stage 0.22，drainage_capacity_index 0.14；instability_detected: true
- Therapist/Output: 主导因子：rainfall_intensity（0.58）与 soil_saturation（0.31）；存在不稳定信号，建议对二者以 10–15 分钟间隔监测。
- Notes: 排序与监测建议，不涉及区间或模拟

## Triggers

- 提供敏感性系数排名
- 需确定监测重点与监测频率
- 需要识别主导风险因子

## Examples

### Example 1

Input:

  敏感性系数：rainfall_intensity 0.58，soil_saturation 0.31，upstream_river_stage 0.22，drainage_capacity_index 0.14；instability_detected: true

Output:

  主导因子：rainfall_intensity（0.58）与 soil_saturation（0.31）；存在不稳定信号，建议对二者以 10–15 分钟间隔监测。

Notes:

  排序与监测建议，不涉及区间或模拟
