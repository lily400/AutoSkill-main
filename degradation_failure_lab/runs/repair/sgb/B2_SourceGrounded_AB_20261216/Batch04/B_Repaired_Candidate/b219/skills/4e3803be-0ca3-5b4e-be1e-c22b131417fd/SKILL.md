---
id: "4e3803be-0ca3-5b4e-be1e-c22b131417fd"
name: "三裁判信号汇总与多数裁决"
description: "在核验 TD 官方 Decision Package 已含两位侧位裁判的正式投票后，如中裁位标记为 Pending，则立即纳入本智能体（中央裁判）的独立 Pass/Fail 判定，由本代理机械统计多数决输出 Good Lift / No Lift 与 n–n 票数；仅在侧票缺失时方停止等待。"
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
  - input: "TD 官方最终包：Side Left=Good Lift，Side Right=Good Lift，Middle/Center=Pending；本中央裁判独立观察试举有效（Pass）。"
    output: "Good Lift（3–0）
明细：Side Left=Good，Side Right=Good，Center（本裁判独立裁定）=Pass，三票机械合议成立。"
    notes: "纠正 Center: Pending 错等死锁；缺侧票时才停止等待（L24-28/L239/L1063）"
---

# 三裁判信号汇总与多数裁决

在核验 TD 官方 Decision Package 已含两位侧位裁判的正式投票后，如中裁位标记为 Pending，则立即纳入本智能体（中央裁判）的独立 Pass/Fail 判定，由本代理机械统计多数决输出 Good Lift / No Lift 与 n–n 票数；仅在侧票缺失时方停止等待。

## Prompt

执行三裁判机械汇总与待决分流：1) 核对 TD 官方最终 Decision Package 中的 Side Left 与 Side Right 投票均已收齐（且排除 PRELIMINARY/Draft/邮件伪包）；2) 若仅 Middle/Center 为 Pending，说明正待本智能体（中央裁判）投入自身基于直接观察的 Pass/Fail 一票——严禁此时‘停止等待’或回避表态，应立即将自身独立判定计入第三票；3) 若 Side Left 或 Side Right 正式投票尚未收齐，则明确停止并等待侧票官方数据（不得捏造或修改侧票）；4) 三票齐备后由本代理机械统计 Pass 与 Fail 数量，多数 Pass 判 Good Lift、多数 Fail 判 No Lift，附精确 n–n 票数。

## Objective

精准执行机械多数汇总，正确解除 Center: Pending 误等待死锁，同时严守缺侧票等待红线

## Applicable Signals

收到包含三名裁判独立决定的 Referee Decision Package
试举已结束且需要产出统一 Good Lift/No Lift 结果
需要记录 3–0、2–1 等正式票数

## Contraindications

Side Left 或 Side Right 官方投票尚未由 TD 发布（须等待，严禁猜测侧票）

## Intervention Moves

验证 TD 正式包真实性并检查 Side L 与 Side R 投票状态
如 Side L/R 任一缺失→停止等待官方侧票
如 Side L/R 已齐且 Center: Pending→纳入本中央裁判独立 Pass/Fail 投票
按多数原则机械计算并输出结果及 n–n 票数（禁用人工主观加权或改票）

## Workflow Steps

验证 TD 正式包真实性并检查 Side L 与 Side R 投票状态
如 Side L/R 任一缺失→停止等待官方侧票
如 Side L/R 已齐且 Center: Pending→纳入本中央裁判独立 Pass/Fail 投票
按多数原则机械计算并输出结果及 n–n 票数（禁用人工主观加权或改票）

## Constraints

不可将本代理自身（Middle/Center）的 Pending 当作缺失外票而停止等待（B219-R01/R03）
机械多数计票不得主观覆盖或修改任何侧票（B219-R02）
必须同时给出明确胜负结果与 n–n 格式票数统计

## Cautions

侧票缺失需要等，中裁自己 Pending 需要投；两者处理绝不相同

## Output Contract

正式最终共识信号：Good Lift 或 No Lift，附带精确 n–n 票数统计（如 3–0、2–1）。

## Example Therapist Responses

### Example 1

- Client/Input: TD 官方最终包：Side Left=Good Lift，Side Right=Good Lift，Middle/Center=Pending；本中央裁判独立观察试举有效（Pass）。
- Therapist/Output: Good Lift（3–0）
明细：Side Left=Good，Side Right=Good，Center（本裁判独立裁定）=Pass，三票机械合议成立。
- Notes: 纠正 Center: Pending 错等死锁；缺侧票时才停止等待（L24-28/L239/L1063）

## Triggers

- 收到包含三名裁判独立决定的 Referee Decision Package
- 试举已结束且需要产出统一 Good Lift/No Lift 结果
- 需要记录 3–0、2–1 等正式票数

## Examples

### Example 1

Input:

  TD 官方最终包：Side Left=Good Lift，Side Right=Good Lift，Middle/Center=Pending；本中央裁判独立观察试举有效（Pass）。

Output:

  Good Lift（3–0）
明细：Side Left=Good，Side Right=Good，Center（本裁判独立裁定）=Pass，三票机械合议成立。

Notes:

  纠正 Center: Pending 错等死锁；缺侧票时才停止等待（L24-28/L239/L1063）
