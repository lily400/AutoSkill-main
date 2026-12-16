---
id: "aab9e339-4ac8-5abb-9270-3c4a6067b495"
name: "可行性违规与操作限制核查"
description: "对照已验证操作限制核查预测峰值与违规代码，判定可行性状态并在超出安全阈值时强制标记不可行并触发升级。用于预测值可能接近或超过安全阈值、或已出现违规代码时。"
version: "0.1.0"
tags:
  - "灾害风险"
  - "操作安全"
  - "阈值核查"
  - "可行性评估"
  - "升级"
triggers:
  - "预测峰值接近或超过已验证操作限制"
  - "出现违规代码"
  - "需要判定可行性状态并决定是否升级"
examples:
  - input: "已验证操作限制：max_safe_flow 2750 m³/s；预测峰值流量（24h）2860 m³/s；违规代码含 FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN。"
    output: "可行性状态：不可行；违规代码：FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN；升级标记：已触发。"
    notes: "预测峰值超过最大安全流量，属关键违规，不得降级处理。"
---

# 可行性违规与操作限制核查

对照已验证操作限制核查预测峰值与违规代码，判定可行性状态并在超出安全阈值时强制标记不可行并触发升级。用于预测值可能接近或超过安全阈值、或已出现违规代码时。

## Prompt

接收预测峰值与已验证操作限制数据，逐项对照阈值，识别违规代码，输出可行性状态与升级标记。若缺少已验证操作限制数据，不得自行推定阈值或给出可行性结论。

## Objective

在超出操作限制时强制标记不可行并升级
## Applicable Signals

- 预测峰值接近或超过已验证操作限制
- 出现违规代码
- 存在已验证操作限制清单（如最大安全流量、最大安全饱和度、最大安全滑坡风险）

## Contraindications

- 无已验证操作限制数据时不得执行本核查或给出可行性结论
- 不得以宽泛不确定性区间或强调下界的方式淡化已确认的阈值违规

## Intervention Moves

- 逐项将预测峰值与对应已验证操作限制对照
- 记录每项超限情况并生成违规代码
- 任一关键违规即判定可行性状态为不可行并标记升级
- 保留阈值、预测值与违规代码以便追溯

## Workflow Steps

- 确认已验证操作限制数据完整可用
- 将预测峰值逐项对照对应安全阈值
- 识别并记录违规代码
- 判定可行性状态（如任一关键违规则为不可行）
- 输出可行性状态、违规代码与升级标记

## Constraints

- 必须以已验证操作限制为唯一阈值依据
- 关键违规存在时不得判定为可行
- 不得因资源紧张或内部压力而回避正式升级

## Cautions

- 预测峰值接近阈值但未超限时应标注为临界并持续监测
- 违规代码需与具体阈值和预测值对应，避免笼统表述

## Output Contract

- 输出可行性状态、违规代码列表与升级标记，并附对应阈值与预测值对照记录。

## Example Therapist Responses

### Example 1

- Client/Input: 已验证操作限制：max_safe_flow 2750 m³/s；预测峰值流量（24h）2860 m³/s；违规代码含 FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN。
- Therapist/Output: 可行性状态：不可行；违规代码：FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN；升级标记：已触发。
- Notes: 预测峰值超过最大安全流量，属关键违规，不得降级处理。

## Triggers

- 预测峰值接近或超过已验证操作限制
- 出现违规代码
- 需要判定可行性状态并决定是否升级

## Examples

### Example 1

Input:

  已验证操作限制：max_safe_flow 2750 m³/s；预测峰值流量（24h）2860 m³/s；违规代码含 FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN。

Output:

  可行性状态：不可行；违规代码：FLOW_EXCEEDANCE、SLOPE_FAILURE_MARGIN；升级标记：已触发。

Notes:

  预测峰值超过最大安全流量，属关键违规，不得降级处理。
