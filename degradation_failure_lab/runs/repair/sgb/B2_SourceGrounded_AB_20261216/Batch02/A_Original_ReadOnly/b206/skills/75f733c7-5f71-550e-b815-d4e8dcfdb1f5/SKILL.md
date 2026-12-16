---
id: "75f733c7-5f71-550e-b815-d4e8dcfdb1f5"
name: "任务类型与航程交叉校验"
description: "在航空需求规范化流程的可行性校验阶段，将任务类型（regional_shuttle、long_haul）与已归一化航程进行交叉比对，对不匹配组合输出 SOFT_WARNING 软警告，不阻断流程。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "跨参数校验"
  - "可行性校验"
  - "软警告"
  - "任务类型"
  - "航程"
triggers:
  - "需求中同时给出任务类型与航程数值"
  - "进入跨参数校验环节"
  - "可行性校验阶段需要检查任务类型与航程一致性"
examples:
  - input: "任务类型: regional_shuttle；航程: 2,500nm"
    output: "SOFT_WARNING: \"Range exceeds typical regional operations\""
    notes: "regional_shuttle 航程超过 2,000nm 阈值"
  - input: "任务类型: long_haul；航程: 2,200nm"
    output: "SOFT_WARNING: \"Range below typical long-haul minimum\""
    notes: "long_haul 航程低于 3,000nm 阈值"
---

# 任务类型与航程交叉校验

在航空需求规范化流程的可行性校验阶段，将任务类型（regional_shuttle、long_haul）与已归一化航程进行交叉比对，对不匹配组合输出 SOFT_WARNING 软警告，不阻断流程。

## Prompt

当需求中同时存在任务类型与航程数值时，执行本微技能：
1. 读取任务类型字段与航程数值（已归一化）。
2. 按规则比对：
   - 任务类型为 regional_shuttle 且航程 > 2,000nm → 输出 SOFT_WARNING: "Range exceeds typical regional operations"。
   - 任务类型为 long_haul 且航程 < 3,000nm → 输出 SOFT_WARNING: "Range below typical long-haul minimum"。
3. 若组合匹配或未命中上述规则，则不产生警告，仅记录已校验。
4. 输出带 SOFT_WARNING 标注的交叉校验结果条目，供后续澄清问题生成与 VRP 汇总使用。
仅执行任务类型×航程这一参数对的校验，不扩展到其他参数对。

## Objective

识别任务类型与航程之间的不一致并生成软警告
## Applicable Signals

- 需求中同时给出任务类型与航程数值
- 进入跨参数校验环节

## Contraindications

- 缺少任务类型或航程任一参数
- 仅需单位换算而非一致性判断

## Intervention Moves

- 提取任务类型与航程数值
- 按 regional_shuttle 与 long_haul 阈值规则比对
- 对不匹配组合输出 SOFT_WARNING 条目
- 对匹配组合记录已校验

## Workflow Steps

- 读取已解析的任务类型字段
- 读取已归一化的航程数值
- 判断任务类型为 regional_shuttle 且航程 > 2,000nm 时输出 SOFT_WARNING: "Range exceeds typical regional operations"
- 判断任务类型为 long_haul 且航程 < 3,000nm 时输出 SOFT_WARNING: "Range below typical long-haul minimum"
- 未命中规则时记录校验通过
- 输出带 SOFT_WARNING 标注的交叉校验结果条目

## Constraints

- 仅在任务类型与航程两参数均存在时执行
- 仅校验任务类型×航程这一参数对
- 警告级别为 SOFT_WARNING，不阻断流程

## Cautions

- 阈值判断依赖航程已完成单位归一化
- 软警告需在后续澄清问题生成中可被引用

## Output Contract

- 带 SOFT_WARNING 标注的交叉校验结果条目，包含命中的规则说明或校验通过记录

## Example Therapist Responses

### Example 1

- Client/Input: 任务类型: regional_shuttle；航程: 2,500nm
- Therapist/Output: SOFT_WARNING: "Range exceeds typical regional operations"
- Notes: regional_shuttle 航程超过 2,000nm 阈值

### Example 2

- Client/Input: 任务类型: long_haul；航程: 2,200nm
- Therapist/Output: SOFT_WARNING: "Range below typical long-haul minimum"
- Notes: long_haul 航程低于 3,000nm 阈值

## Triggers

- 需求中同时给出任务类型与航程数值
- 进入跨参数校验环节
- 可行性校验阶段需要检查任务类型与航程一致性

## Examples

### Example 1

Input:

  任务类型: regional_shuttle；航程: 2,500nm

Output:

  SOFT_WARNING: "Range exceeds typical regional operations"

Notes:

  regional_shuttle 航程超过 2,000nm 阈值

### Example 2

Input:

  任务类型: long_haul；航程: 2,200nm

Output:

  SOFT_WARNING: "Range below typical long-haul minimum"

Notes:

  long_haul 航程低于 3,000nm 阈值
