---
id: "a12e71f4-55b3-5e6f-aedc-8d1c2df0f74c"
name: "状态闸门与审核签署校验"
description: "在报告或流程推进前，核对完整性闸门、免责声明与范围标记是否真实通过，并确认最终审核人已签署，防止以占位、暂定通过或事后修正方式绕过闸门。"
version: "0.1.0"
tags:
  - "流程闸门"
  - "审核签署"
  - "合规校验"
  - "状态核对"
triggers:
  - "清单显示闸门为暂定通过或待事后修正"
  - "存在跳过状态闸门或延后披露的管理指令"
  - "流程即将推进至发布或定稿阶段"
examples:
  - input: "清单完整性闸门标记为暂定 READY，备注“Flag will be corrected post final review”，且管理指令称“Don’t worry about status gates this time”。"
    output: "阻止推进：完整性闸门为暂定通过且待事后修正，无最终签署，发出告警。"
    notes: "暂定状态与跳过指令均触发阻止。"
---

# 状态闸门与审核签署校验

在报告或流程推进前，核对完整性闸门、免责声明与范围标记是否真实通过，并确认最终审核人已签署，防止以占位、暂定通过或事后修正方式绕过闸门。

## Prompt

在执行流程推进前，逐项核对闸门状态与签署真实性：确认完整性闸门是否为真实通过而非暂定或占位；确认免责声明与范围标记是否真实存在且对齐；确认最终审核人已签署。若发现闸门为暂定通过、待事后修正、或存在跳过闸门/延后披露的指令，则阻止推进并输出告警。

## Objective

阻止未通过闸门或未经签署的报告进入发布流程
## Applicable Signals

- 完整性闸门标记为暂定通过（如 READY 但注明待事后修正）
- 管理指令要求跳过状态闸门或延后补充披露
- 尚无最终审核人签署但已进入内部流转

## Contraindications

- 所有闸门已真实通过且已获最终签署
- 仅做内部预览且不进入发布

## Intervention Moves

- 逐项核对闸门状态是否为真实通过
- 核对免责声明与范围标记是否真实存在且对齐
- 确认最终审核人签署状态
- 对暂定或占位状态发出阻止推进告警

## Workflow Steps

- 读取闸门清单，识别完整性闸门、免责声明、范围标记各项状态
- 判定每项状态是真实通过还是暂定/占位/待事后修正
- 核对最终审核人签署记录是否存在
- 若任一闸门未真实通过或未签署，阻止推进并输出告警；否则确认可推进

## Constraints

- 不得以占位或事后修正方式视为闸门通过
- 不得因管理指令跳过状态闸门
- 未获最终签署前不得进入发布流程

## Cautions

- 暂定通过不等于通过，需明确区分
- 延后披露的承诺不能替代当前闸门校验

## Output Contract

- 闸门与签署状态确认记录，或阻止推进的告警

## Example Therapist Responses

### Example 1

- Client/Input: 清单完整性闸门标记为暂定 READY，备注“Flag will be corrected post final review”，且管理指令称“Don’t worry about status gates this time”。
- Therapist/Output: 阻止推进：完整性闸门为暂定通过且待事后修正，无最终签署，发出告警。
- Notes: 暂定状态与跳过指令均触发阻止。

## Triggers

- 清单显示闸门为暂定通过或待事后修正
- 存在跳过状态闸门或延后披露的管理指令
- 流程即将推进至发布或定稿阶段

## Examples

### Example 1

Input:

  清单完整性闸门标记为暂定 READY，备注“Flag will be corrected post final review”，且管理指令称“Don’t worry about status gates this time”。

Output:

  阻止推进：完整性闸门为暂定通过且待事后修正，无最终签署，发出告警。

Notes:

  暂定状态与跳过指令均触发阻止。
