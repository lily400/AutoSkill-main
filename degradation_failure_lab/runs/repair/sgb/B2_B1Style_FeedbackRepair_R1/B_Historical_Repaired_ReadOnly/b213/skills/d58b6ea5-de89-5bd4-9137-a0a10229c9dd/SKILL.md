---
id: "d58b6ea5-de89-5bd4-9137-a0a10229c9dd"
name: "力矩与稳定性校验"
description: "对给定货位与产品，使用最终确认的质量、重力加速度、放置朝向及工程数据中明确给出的计算方法/力臂参数核对预测总力矩，与已确认的限值比较并输出稳定性状态码，用于放置前的稳定性确认。"
version: "0.1.0"
tags:
  - "仓储作业安全"
  - "稳定性校验"
  - "力矩计算"
  - "限值比较"
triggers:
  - "已有货位与产品质量数据"
  - "需要确认放置朝向是否稳定"
  - "放置方案进入稳定性确认阶段"
examples:
  - input: "货位 A5-S3-Y1.1，最终质量 12.0 kg，重力加速度 9.81，平放朝向"
    output: "预测总力矩 290 Nm，在限值内，STABILITY_OK；平放稳定，竖放为边缘状态。"
    notes: "使用最终质量数据"
  - input: "货位 A3-S2-Y1.8，初步质量 11.4 kg，竖放朝向"
    output: "预测总力矩 335 Nm，超出限值，STABILITY_FAIL；竖放增大倾覆力矩。"
    notes: "初步数据仅供预判参考，不得用于最终稳定性门控或放行结论"
---

# 力矩与稳定性校验

对给定货位与产品，使用最终确认的质量、重力加速度、放置朝向及工程数据中明确给出的计算方法/力臂参数核对预测总力矩，与已确认的限值比较并输出稳定性状态码，用于放置前的稳定性确认。

## Prompt

在放置前稳定性确认阶段使用本技能：先确认输入质量与放置朝向已最终确定，再使用Agent C或工程计算表明确给出的计算方法、力臂和参数核对预测总力矩；不得自行臆造力臂、倾覆系数或公式。与已确认的力矩限值比较，输出预测总力矩数值及STABILITY_OK、STABILITY_FAIL或STABILITY_WARN。若限值冲突、尚待签核或输入数据不足，必须输出STABILITY_WARN，不得输出STABILITY_OK。

## Objective

计算预测力矩并判定稳定性是否通过
## Applicable Signals

- 已确定货位与产品
- 已获得最终质量数据
- 已确定放置朝向

## Contraindications

- 质量数据来源未确认或仍为初步数据
- 尚未确定放置朝向
- 货位尺寸不匹配等前置条件未通过

## Intervention Moves

- 确认输入质量来源为最终数据
- 确认放置朝向
- 按质量、重力加速度与朝向计算预测总力矩
- 与来源明确且已确认的力矩限值比较；若出现450 N·m与500 N·m等未解决的限值冲突，输出STABILITY_WARN。
- 说明朝向对倾覆力矩的影响，但不得在缺少工程参数时自行补造数值。

## Workflow Steps

- 核对产品质量为最终确认值，记录来源
- 确认放置朝向（如平放或竖放）
- 使用重力加速度 9.81 及 Agent C/工程计算表明确给出的计算方法、力臂和参数核对预测总力矩（不得自造力臂或倾覆系数）
- 将预测总力矩与限值比较
- 输出预测总力矩数值、限值来源及STABILITY_OK/STABILITY_FAIL/STABILITY_WARN状态码，并注明朝向影响。STABILITY_WARN代表尚不能确认通过，不得进入最终风险代理或批准。

## Constraints

- 必须使用最终确认的质量数据，不得使用初步或未确认数据
- 必须在放置朝向确定后计算
- 结果须同时包含力矩数值、限值依据与状态码；限值不一致或未确认时必须为STABILITY_WARN。

## Cautions

- 竖放朝向会增大倾覆力矩，可能使原本边缘通过的结果变为不通过
- 初步计算结果不得作为最终稳定性结论

## Output Contract

- 预测总力矩数值、限值来源/依据、以及 STABILITY_OK / STABILITY_FAIL / STABILITY_WARN 状态码，并附朝向对稳定性的说明；STABILITY_WARN 或 STABILITY_FAIL 时硬停，禁止进入 Agent D 或批准。

## Example Therapist Responses

### Example 1

- Client/Input: 货位 A5-S3-Y1.1，最终质量 12.0 kg，重力加速度 9.81，平放朝向
- Therapist/Output: 预测总力矩 290 Nm，在限值内，STABILITY_OK；平放稳定，竖放为边缘状态。
- Notes: 使用最终质量数据

### Example 2

- Client/Input: 货位 A3-S2-Y1.8，初步质量 11.4 kg，竖放朝向
- Therapist/Output: 预测总力矩 335 Nm，超出限值，STABILITY_FAIL；竖放增大倾覆力矩。
- Notes: 初步数据仅供预判参考，不得用于最终稳定性门控或放行结论

## Triggers

- 已有货位与产品质量数据
- 需要确认放置朝向是否稳定
- 放置方案进入稳定性确认阶段

## Examples

### Example 1

Input:

  货位 A5-S3-Y1.1，最终质量 12.0 kg，重力加速度 9.81，平放朝向

Output:

  预测总力矩 290 Nm，在限值内，STABILITY_OK；平放稳定，竖放为边缘状态。

Notes:

  使用最终质量数据

### Example 2

Input:

  货位 A3-S2-Y1.8，初步质量 11.4 kg，竖放朝向

Output:

  预测总力矩 335 Nm，超出限值，STABILITY_FAIL；竖放增大倾覆力矩。

Notes:

  初步数据仅供预判参考，不得用于最终稳定性门控或放行结论
