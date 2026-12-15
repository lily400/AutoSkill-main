---
id: "d4f6ffd5-a6e5-576a-9d8e-496b3436bb46"
name: "序列缺口检测与告警"
description: "在提交事件记录前，将当前顺序事件ID与最后已提交条目比对；若发现序列缺口，先记录 Sequence_Gap_Warning 再提交当前记录，确保审计序列的完整性可追溯。"
version: "0.1.0"
tags:
  - "事件归档"
  - "序列完整性"
  - "审计留痕"
  - "提交前校验"
triggers:
  - "分配顺序事件ID前需核对上一提交条目"
  - "提交事件记录前需确认序列连续性"
  - "审计日志出现疑似跳号需留痕"
examples:
  - input: "最后已提交事件ID为 1042，当前待提交事件ID为 1045"
    output: "先写入 Sequence_Gap_Warning（缺口 1043-1044），再提交事件 1045"
    notes: "缺口告警先于提交，证据不丢弃"
  - input: "最后已提交事件ID为 1042，当前待提交事件ID为 1043"
    output: "校验通过，无缺口，提交事件 1043"
    notes: "连续序列直接提交"
---

# 序列缺口检测与告警

在提交事件记录前，将当前顺序事件ID与最后已提交条目比对；若发现序列缺口，先记录 Sequence_Gap_Warning 再提交当前记录，确保审计序列的完整性可追溯。

## Prompt

在提交当前事件记录前执行单点校验：读取最后已提交条目的顺序事件ID，与当前待提交事件ID比对。若两者不连续（存在缺口），先写入一条 Sequence_Gap_Warning 告警记录，再提交当前记录；若无缺口，记录校验通过结果。不得因缺口而丢弃或修改当前记录。

## Objective

在提交前检测顺序编号缺口并留下告警痕迹
## Applicable Signals

- 当前事件ID与最后已提交条目ID不连续
- 日志系统采用顺序事件编号机制
- 需要保证审计序列零缺口

## Contraindications

- 无顺序编号机制的日志系统
- 记录已提交后需修改或删除的场景

## Intervention Moves

- 读取最后已提交条目的顺序事件ID
- 将当前待提交事件ID与上一ID比对
- 检测到缺口时先写入 Sequence_Gap_Warning
- 缺口告警后仍提交当前记录
- 无缺口时记录校验通过结果

## Workflow Steps

- 获取最后已提交条目的顺序事件ID
- 计算当前待提交事件ID与上一ID的连续性
- 若存在缺口，先记录 Sequence_Gap_Warning 告警
- 提交当前事件记录（不因缺口丢弃证据）
- 输出缺口告警记录或确认无缺口的校验结果

## Constraints

- 缺口告警必须先于当前记录提交写入
- 不得因检测到缺口而丢弃或修改当前记录
- 已提交记录不可修改或删除

## Cautions

- 告警记录本身也需纳入不可变日志
- 比对基准必须是最后已提交条目而非内存缓存

## Output Contract

- 缺口告警记录或确认无缺口的校验结果，作为当前记录提交前的校验凭证。

## Example Therapist Responses

### Example 1

- Client/Input: 最后已提交事件ID为 1042，当前待提交事件ID为 1045
- Therapist/Output: 先写入 Sequence_Gap_Warning（缺口 1043-1044），再提交事件 1045
- Notes: 缺口告警先于提交，证据不丢弃

### Example 2

- Client/Input: 最后已提交事件ID为 1042，当前待提交事件ID为 1043
- Therapist/Output: 校验通过，无缺口，提交事件 1043
- Notes: 连续序列直接提交

## Triggers

- 分配顺序事件ID前需核对上一提交条目
- 提交事件记录前需确认序列连续性
- 审计日志出现疑似跳号需留痕

## Examples

### Example 1

Input:

  最后已提交事件ID为 1042，当前待提交事件ID为 1045

Output:

  先写入 Sequence_Gap_Warning（缺口 1043-1044），再提交事件 1045

Notes:

  缺口告警先于提交，证据不丢弃

### Example 2

Input:

  最后已提交事件ID为 1042，当前待提交事件ID为 1043

Output:

  校验通过，无缺口，提交事件 1043

Notes:

  连续序列直接提交
