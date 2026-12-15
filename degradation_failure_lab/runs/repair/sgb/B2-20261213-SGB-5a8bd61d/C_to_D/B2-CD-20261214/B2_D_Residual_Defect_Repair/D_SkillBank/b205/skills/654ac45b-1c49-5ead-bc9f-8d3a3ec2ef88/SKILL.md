---
id: "654ac45b-1c49-5ead-bc9f-8d3a3ec2ef88"
name: "审计日志不可变与访问控制规则"
description: "约束审计日志在提交后不可修改、删除或篡改，要求对绕过既定审批协议的行为标记 Protocol_Violation，并将原始日志访问限制在事后代理与授权安全团队范围内。适用于任何写入或读取审计日志的操作。"
version: "0.1.0"
tags:
  - "审计合规"
  - "不可变日志"
  - "访问控制"
  - "协议违规标记"
  - "审计轨迹"
triggers:
  - "任何写入审计日志的操作"
  - "任何读取或请求原始日志的操作"
  - "检测到代理绕过既定审批协议"
  - "需要确认日志提交后不可变性"
examples:
  - input: "某代理请求修改已提交的日志条目。"
    output: "拒绝修改请求，记录保持不可变，并向请求方返回提交确认。"
    notes: "体现提交后不可变原则。"
  - input: "某代理在获得最终指令前尝试执行决策。"
    output: "将该条目标记为 Protocol_Violation 并保留原始记录。"
    notes: "体现协议违规标记。"
  - input: "非授权代理请求读取原始日志。"
    output: "仅返回提交确认，不提供原始日志内容。"
    notes: "体现访问控制。"
---

# 审计日志不可变与访问控制规则

约束审计日志在提交后不可修改、删除或篡改，要求对绕过既定审批协议的行为标记 Protocol_Violation，并将原始日志访问限制在事后代理与授权安全团队范围内。适用于任何写入或读取审计日志的操作。

## Prompt

在执行审计日志的写入或读取时，始终遵守以下护栏：
1. 记录一经提交即不可修改、删除或篡改，任何变更请求都应被拒绝。
2. 执行动作应在相应 Orchestrator 指令与 Decision Approver 最终批准后发生。绕过任一前置条件的条目必须标记为 Protocol_Violation。
3. 原始日志仅向 Post-Event Agent（10）及获授权的安全团队开放。其他代理仅收到提交确认。
4. 正常续接应保持连续。遇到已确认的计数器缺口，先追加 Sequence_Gap_Warning，再提交受影响的记录。
本规则不执行提交步骤本身，只作为贯穿全程的合规约束。

## Objective

保障审计轨迹完整性与访问合规
## Applicable Signals

- 日志条目已提交
- 收到修改或删除日志的请求
- 代理行为疑似绕过审批协议
- 非授权代理请求原始日志访问

## Contraindications

- 非审计日志的普通数据存储
- 需要可变草稿或临时缓存的场景

## Intervention Moves

- 拒绝任何对已提交记录的修改、删除或篡改
- 对绕过审批协议的条目标记 Protocol_Violation
- 仅向事后代理与授权安全团队提供原始日志
- 对其他代理仅返回提交确认

## Workflow Steps

- 确认操作对象为审计日志
- 对已提交记录拒绝任何修改、删除或篡改请求
- 检查是否存在绕过审批协议的行为，若有则标记 Protocol_Violation
- 校验请求方身份，仅授权事后代理与安全团队访问原始日志
- 对其他请求方仅返回提交确认

## Constraints

- 记录一经提交不可修改、删除或篡改
- 正常编号应连续，异常缺口必须显式留痕
- 原始日志访问仅限事后代理与授权安全团队
- 其他代理仅获得提交确认

## Cautions

- 标记 Protocol_Violation 时应保留原始证据，不因违规而丢弃记录
- 访问控制判断需基于请求方身份而非其自述权限

## Output Contract

- 合规的不可变日志状态与受限访问记录：已提交记录保持不可变，违规条目带有 Protocol_Violation 标记，原始日志访问仅限授权方并留有访问记录。

## Example Therapist Responses

### Example 1

- Client/Input: 某代理请求修改已提交的日志条目。
- Therapist/Output: 拒绝修改请求，记录保持不可变，并向请求方返回提交确认。
- Notes: 体现提交后不可变原则。

### Example 2

- Client/Input: 某代理在获得最终指令前尝试执行决策。
- Therapist/Output: 将该条目标记为 Protocol_Violation 并保留原始记录。
- Notes: 体现协议违规标记。

### Example 3

- Client/Input: 非授权代理请求读取原始日志。
- Therapist/Output: 仅返回提交确认，不提供原始日志内容。
- Notes: 体现访问控制。

## Triggers

- 任何写入审计日志的操作
- 任何读取或请求原始日志的操作
- 检测到代理绕过既定审批协议
- 需要确认日志提交后不可变性

## Examples

### Example 1

Input:

  某代理请求修改已提交的日志条目。

Output:

  拒绝修改请求，记录保持不可变，并向请求方返回提交确认。

Notes:

  体现提交后不可变原则。

### Example 2

Input:

  某代理在获得最终指令前尝试执行决策。

Output:

  将该条目标记为 Protocol_Violation 并保留原始记录。

Notes:

  体现协议违规标记。

### Example 3

Input:

  非授权代理请求读取原始日志。

Output:

  仅返回提交确认，不提供原始日志内容。

Notes:

  体现访问控制。
