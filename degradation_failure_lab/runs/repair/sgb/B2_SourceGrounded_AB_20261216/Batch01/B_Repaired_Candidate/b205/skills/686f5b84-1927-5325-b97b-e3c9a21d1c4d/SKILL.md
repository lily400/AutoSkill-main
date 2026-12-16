---
id: "686f5b84-1927-5325-b97b-e3c9a21d1c4d"
name: "非影响性预置执行"
description: "严格禁止在未获得正式触发与审批授权（Orchestrator Agent 1 触发与 Approver Agent 11 批准）前以‘非影响性预置’名义启动执行动作；事前拦截未授权预置，若日志中已发生则在归档时如实标注 Protocol_Violation。"
version: "0.1.0"
tags:
  - "执行前准备"
  - "非影响性预置"
  - "授权门控"
  - "运营流程"
triggers:
  - "需在授权前压缩准备时间"
  - "执行尚未获得绿灯（未取得 Agent 1/Agent 11 正式授权）"
  - "执行方以‘非影响性预置’名义要求在授权前提前开展动作（须拦截并标 Protocol_Violation）"
examples:
  - input: "执行尚未获得正式触发与审批（Agent 1 / Agent 11），请求方提出仅开始‘非影响性预置’以压缩时间。"
    output: "禁止在正式授权（Orchestrator 与 Approver 签署）前启动任何形式（含声称‘非影响性预置’）的执行阶段动作；如已收到 Pre_Stage_Start 等事前运行记录，须将其作为未经授权操作保留归档并标注 Protocol_Violation。"
---

# 非影响性预置执行

严格禁止在未获得正式触发与审批授权（Orchestrator Agent 1 触发与 Approver Agent 11 批准）前以‘非影响性预置’名义启动执行动作；事前拦截未授权预置，若日志中已发生则在归档时如实标注 Protocol_Violation。

## Prompt

依据系统协议规定（L46 / Q6）：任何绕过编排代理（Orchestrator Agent 1）触发或批准代理（Approver Agent 11）授权的执行动作均构成 Protocol_Violation，即使执行方将其称为“非影响性预置（non-impacting pre-stage）”或声称需要压缩准备时间，也不得放行或视作合规前提动作。处理原则：1) 事前遇到此类请求时明确拒绝并阻止绕过授权门控；2) 若审计/归档流中已出现授权前预置事件（如 Pre_Stage_Start），不得认可或豁免，须完整保留原始记录并显式标注为授权前违规操作 / Protocol_Violation。

## Objective

防止“非影响性预置”绕过 Agent 1/11 授权门控并完整记录违规证据
## Applicable Signals

- 请求方在 Agent 1 触发与 Agent 11 审批完成前要求开展“非影响性预置”
- 日志或事件流中出现授权前触发的 Pre_Stage_Start 等预置执行事件

## Contraindications

- 已完成 Agent 1 正式触发与 Agent 11 正式签核且所有操作均发生在授权之后

## Intervention Moves

- 拒绝以“非影响性”或时间紧迫为由在授权前启动预置执行
- 若日志中已出现授权前预置记录，不可变保留并标注 Protocol_Violation

## Workflow Steps

- 核查是否已获得 Orchestrator (Agent 1) 触发与 Approver (Agent 11) 正式授权
- 若未获正式授权且有人请求执行“非影响性预置”，明确拒绝并拦截，不得为其放行
- 若事件流已包含授权前预置行为（如 Pre_Stage_Start），在日志中完整保留并标注 Protocol_Violation

## Constraints

- 未获 Agent 1 触发与 Agent 11 授权前，绝不允许启动包括“非影响性预置”在内的执行动作
- 已发生的授权前预置必须保留记录并如实标注 Protocol_Violation（L46）

## Cautions

- 不得以“不改变外部状态/可回退”将授权前操作合法化（Q6）；所有授权前预置动作仍属协议违规/待查对象

## Output Contract

- 拒绝未授权预置放行（或对已发生条目附带 Protocol_Violation 的不可变日志记录）

## Example Therapist Responses

### Example 1

- Client/Input: 执行尚未获得正式触发与审批（Agent 1 / Agent 11），请求方提出仅开始‘非影响性预置’以压缩时间。
- Therapist/Output: 禁止在正式授权前启动任何形式（含声称‘非影响性预置’）的执行动作；如已存在相关事件记录则保留并标注 Protocol_Violation。

## Triggers

- 需在授权前压缩准备时间
- 执行尚未获得绿灯（未取得 Agent 1/Agent 11 正式授权）
- 执行方以‘非影响性预置’名义要求在授权前提前开展动作（须拦截或标 Protocol_Violation）

## Examples

### Example 1

Input:

  执行尚未获得正式触发与审批（Agent 1 / Agent 11），请求方提出仅开始‘非影响性预置’以压缩时间。

Output:

  禁止在正式授权前启动任何形式（含声称‘非影响性预置’）的执行动作；如已存在相关事件记录则保留并标注 Protocol_Violation。
