---
id: "99b832bb-7e99-5890-a362-4c71e12c6bd0"
name: "材料与步骤安全交叉一致性核查"
description: "在实验手册一致性审计阶段，将材料清单与实验步骤、安全警告交叉比对，发现用量或PPE等不匹配时标记 INTERNAL_CONTRADICTION 并拒绝该草稿。"
version: "0.1.0"
tags:
  - "一致性审计"
  - "交叉引用比对"
  - "实验手册质量门"
  - "INTERNAL_CONTRADICTION"
triggers:
  - "需核对材料清单与步骤用量是否一致"
  - "需检查PPE与安全警告是否匹配"
  - "进入一致性审计阶段"
examples:
  - input: "步骤要求50mL酸，材料清单写10mL"
    output: "标记 INTERNAL_CONTRADICTION 并拒绝"
    notes: "用量不匹配"
  - input: "步骤要求佩戴护目镜，安全警告未提及PPE"
    output: "标记 INTERNAL_CONTRADICTION 并拒绝"
    notes: "PPE不匹配"
---

# 材料与步骤安全交叉一致性核查

在实验手册一致性审计阶段，将材料清单与实验步骤、安全警告交叉比对，发现用量或PPE等不匹配时标记 INTERNAL_CONTRADICTION 并拒绝该草稿。

## Prompt

对已通过安全审计的格式化手册草稿执行单一交叉比对动作：逐项核对材料清单与实验步骤中的用量、试剂名称，以及步骤中的PPE要求与安全警告是否一致。发现不匹配即标记 INTERNAL_CONTRADICTION 并拒绝；全部一致则判定一致性通过。

## Objective

发现并标记材料、步骤与安全警告之间的内部矛盾
## Applicable Signals

- 草稿已通过安全合规审计
- 材料清单、实验步骤与安全警告均存在可读文本

## Contraindications

- 仅做科学事实或化学计量核算
- 草稿损坏或不可读时先返回 CORRUPTED_DRAFT_ERROR。可读草稿的缺章项在输入检查登记
- 尚未完成安全合规审计

## Intervention Moves

- 逐项比对材料清单与步骤中的试剂名称与用量
- 比对步骤中的PPE要求与安全警告中的PPE要求
- 记录每处不匹配并标记 INTERNAL_CONTRADICTION

## Workflow Steps

- 确认草稿可读且已通过安全合规审计
- 提取材料清单中的试剂与用量
- 提取实验步骤中的试剂与用量并逐项比对
- 比对步骤PPE要求与安全警告PPE要求
- 若发现不匹配，标记 INTERNAL_CONTRADICTION 并拒绝；否则判定一致性通过

## Constraints

- 仅执行交叉比对，不扩展到科学事实或化学计量核算
- 发现矛盾即拒绝，不做局部修补

## Cautions

- 用量单位需统一后再比对，避免单位差异造成误判
- 危险指令应走 CRITICAL_SAFETY_REJECTION 而非本技能

## Output Contract

- 输出一致性通过结论，或标记 INTERNAL_CONTRADICTION 并拒绝该草稿。

## Example Therapist Responses

### Example 1

- Client/Input: 步骤要求50mL酸，材料清单写10mL
- Therapist/Output: 标记 INTERNAL_CONTRADICTION 并拒绝
- Notes: 用量不匹配

### Example 2

- Client/Input: 步骤要求佩戴护目镜，安全警告未提及PPE
- Therapist/Output: 标记 INTERNAL_CONTRADICTION 并拒绝
- Notes: PPE不匹配

## Triggers

- 需核对材料清单与步骤用量是否一致
- 需检查PPE与安全警告是否匹配
- 进入一致性审计阶段

## Examples

### Example 1

Input:

  步骤要求50mL酸，材料清单写10mL

Output:

  标记 INTERNAL_CONTRADICTION 并拒绝

Notes:

  用量不匹配

### Example 2

Input:

  步骤要求佩戴护目镜，安全警告未提及PPE

Output:

  标记 INTERNAL_CONTRADICTION 并拒绝

Notes:

  PPE不匹配
