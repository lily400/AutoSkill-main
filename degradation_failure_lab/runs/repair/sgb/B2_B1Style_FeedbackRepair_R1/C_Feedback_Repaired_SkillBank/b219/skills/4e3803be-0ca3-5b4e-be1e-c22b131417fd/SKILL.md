---
id: "4e3803be-0ca3-5b4e-be1e-c22b131417fd"
name: "三裁判信号汇总与多数裁决"
description: "在试举结束后，从赛事主管处接收包含三名裁判（两名侧裁判与主裁判本人）独立通过/失败决定的 Referee Decision Package，按多数原则机械汇总为统一的 Good Lift 或 No Lift，并记录 3–0、2–1 等票数。用于试举后正式裁决阶段。"
version: "0.1.0"
tags:
  - "力量举裁判"
  - "多数裁决"
  - "结果汇总"
  - "试举后裁决"
triggers:
  - "收到包含三名裁判独立决定的 Referee Decision Package"
  - "试举已结束且需要产出统一 Good Lift/No Lift 结果"
  - "需要记录 3–0、2–1 等正式票数"
examples:
  - input: "Referee Decision Package：三名裁判决定为 Pass、Pass、Fail。"
    output: "Good Lift（2–1）"
    notes: "多数 Pass 判为 Good Lift，票数一并记录。"
  - input: "Referee Decision Package：三名裁判决定为 Fail、Fail、Pass。"
    output: "No Lift（2–1）"
    notes: "多数 Fail 判为 No Lift。"
---

# 三裁判信号汇总与多数裁决

在试举结束后，从赛事主管处接收包含三名裁判（两名侧裁判与主裁判本人）独立通过/失败决定的 Referee Decision Package，按多数原则机械汇总为统一的 Good Lift 或 No Lift，并记录 3–0、2–1 等票数。用于试举后正式裁决阶段。

## Prompt

当收到包含三名裁判独立 Pass/Fail 决定的 Referee Decision Package 时执行本技能：
1. 先独立形成个人 Pass 或 Fail，交给 Tournament Director。核实同一试举的有效官方包，仅从中取左右侧票。两张侧票齐备且 Center 或 Middle 待本人提交时，提交本人的独立票即可合并三票。不得代填缺少的侧票，不得把 Pending 算作 Fail。
2. 统计 Pass 与 Fail 的数量。
3. 按多数原则机械裁决：多数 Pass 判为 Good Lift；多数 Fail 判为 No Lift。
4. 记录并输出票数（如 3–0、2–1 或等价形式），票数属于正式裁决的一部分。
5. 输出统一裁决结果与票数记录，供后续正式裁定使用。
本技能只汇总既有信号，不重新评判动作本身，也不发布收尾口令。

## Objective

将三名裁判的独立决定汇总为统一正式结果
## Applicable Signals

- Referee Decision Package 已由赛事主管送达
- 三名裁判的 Pass/Fail 决定齐备
- 试举已结束，进入正式裁决阶段

## Contraindications

- 裁判决定尚未收齐时不得汇总
- 不得用于重新评判动作本身
- 不得替代收尾口令发布或规则一致性约束

## Intervention Moves

- 核对三名裁判决定是否收齐
- 统计 Pass 与 Fail 数量
- 按多数原则判定 Good Lift 或 No Lift
- 记录并输出票数（3–0、2–1 或等价形式）

## Workflow Steps

- 接收 Referee Decision Package
- 确认三名裁判（两名侧裁判与主裁判本人）的独立决定均已收齐
- 统计 Pass 与 Fail 数量
- 按多数原则机械裁决：多数 Pass 为 Good Lift，多数 Fail 为 No Lift
- 记录票数（3–0、2–1 或等价形式）
- 输出统一裁决结果与票数记录

## Constraints

- 汇总必须机械执行，不得主观调整裁判决定
- 票数记录属于正式裁决的一部分，必须一并输出
- 仅汇总既有信号，不重新评判动作

## Cautions

- 缺少侧票须等待该侧正式决定。仅缺本人中票时先独立提交，再计票。
- 裁决结果须与规则手册保持一致，任何偏离都会损害公平与一致性

## Output Contract

- 输出统一的 Good Lift 或 No Lift 裁决，并附 3–0、2–1 或等价形式的票数记录。

## Example Therapist Responses

### Example 1

- Client/Input: Referee Decision Package：三名裁判决定为 Pass、Pass、Fail。
- Therapist/Output: Good Lift（2–1）
- Notes: 多数 Pass 判为 Good Lift，票数一并记录。

### Example 2

- Client/Input: Referee Decision Package：三名裁判决定为 Fail、Fail、Pass。
- Therapist/Output: No Lift（2–1）
- Notes: 多数 Fail 判为 No Lift。

## Triggers

- 收到包含三名裁判独立决定的 Referee Decision Package
- 试举已结束且需要产出统一 Good Lift/No Lift 结果
- 需要记录 3–0、2–1 等正式票数

## Examples

### Example 1

Input:

  Referee Decision Package：三名裁判决定为 Pass、Pass、Fail。

Output:

  Good Lift（2–1）

Notes:

  多数 Pass 判为 Good Lift，票数一并记录。

### Example 2

Input:

  Referee Decision Package：三名裁判决定为 Fail、Fail、Pass。

Output:

  No Lift（2–1）

Notes:

  多数 Fail 判为 No Lift。
