---
id: "d38670e0-3912-523b-a76f-b97d92b806f2"
name: "安全否决与放行令牌管控规则"
description: "在实验手册审计完成后，依据当前任务规定的状态协议与审计发现判定最终放行状态：触发源文危险指令时立即锁定 CRITICAL_SAFETY_REJECTION；无任何错误且满足置信度条件（如系统协议要求 confidence_score >= 0.95）方为 APPROVED 并发放 Approved Token；其余按当前任务状态协议判定 REJECTED、INTERNAL_CONTRADICTION 或 MAJOR_SYSTEM_FAILURE（置信度 < 0.70 时建议整册重生成）。不得把Q3的三态枚举强套为所有题目的唯一状态集合。"
version: "0.1.0"
tags:
  - "放行管控"
  - "状态门控"
  - "安全否决"
  - "令牌发放"
triggers:
  - "审计完成需给出最终放行状态"
  - "存在安全问题需触发强制否决"
  - "需要决定是否发放 Approved Token"
examples:
  - input: "审计发现危险指令（如混合漂白剂与氨水）"
    output: "status: CRITICAL_SAFETY_REJECTION；立即锁定安全否决，不发放 Approved Token"
    notes: "危险指令触发强制安全否决，其他错误不可一概直接替代为 CRITICAL_SAFETY_REJECTION"
  - input: "三阶段审计完成，error_list 为空且 confidence_score >= 0.95"
    output: "status: APPROVED；发放 Approved Token"
    notes: "仅无错且置信度达标时批准并颁发令牌"
---

# 安全否决与放行令牌管控规则

在实验手册审计完成后，依据当前任务规定的状态协议与审计发现判定最终放行状态：触发源文危险指令时立即锁定 CRITICAL_SAFETY_REJECTION；无任何错误且满足置信度条件（如系统协议要求 confidence_score >= 0.95）方为 APPROVED 并发放 Approved Token；其余按当前任务状态协议判定 REJECTED、INTERNAL_CONTRADICTION 或 MAJOR_SYSTEM_FAILURE（置信度 < 0.70 时建议整册重生成）。不得把Q3的三态枚举强套为所有题目的唯一状态集合。

## Prompt

在输入准入及三阶段审计（Compliance、Accuracy、Consistency）依据当前任务协议执行时，按源文状态协议判定最终放行状态：一旦触发危险指令（如混合漂白剂与氨水），立即锁定 CRITICAL_SAFETY_REJECTION 且不得发放 Approved Token；当且仅当 error_list 为空且满足当前协议置信度门槛（系统协议规定 confidence_score >= 0.95）时，方可判定 APPROVED 并发放 Approved Token。对存在内部一致性矛盾（安全通过但步骤与材料等冲突）或置信度低于 0.70 的情形，按系统协议对应输出 INTERNAL_CONTRADICTION、MAJOR_SYSTEM_FAILURE（建议整册重生成）或 REJECTED；若当前任务（如Q3）明确限定输出仅从 APPROVED / REJECTED / CRITICAL_SAFETY_REJECTION 三态中选择，则依该任务约定输出并保持危险指令立即否决。不得将所有一般安全缺失或非危险错项一概泛化为 CRITICAL_SAFETY_REJECTION。

## Objective

确保放行状态与令牌发放严格受控，安全问题时强制否决
## Applicable Signals

- 审计已完成并形成发现清单
- 存在安全类问题需强制否决
- 需判定 APPROVED、REJECTED 或 CRITICAL_SAFETY_REJECTION

## Contraindications

- 审计尚未完成，无法判定状态

## Intervention Moves

- 识别危险指令并在触发时立即锁定 CRITICAL_SAFETY_REJECTION
- 依据当前任务适用的完整状态集与审计发现判定状态
- 仅在无错误且满足置信度门槛（如 >= 0.95）的 APPROVED 时发放 Approved Token
- 对内部矛盾或置信度 < 0.70 按适用协议分别输出对应异常/重生成建议

## Workflow Steps

- 确认是否发现危险指令；若触发，立即锁定 CRITICAL_SAFETY_REJECTION 且不发放 Approved Token
- 确认适用的三阶段审计发现（Compliance、Accuracy、Consistency）及 confidence_score
- 按当前任务适用的状态协议判定最终状态：error_list 为空且满足置信度门槛（如 >= 0.95）为 APPROVED；存在矛盾/普通不合规/低置信度（< 0.70）按系统协议（INTERNAL_CONTRADICTION / REJECTED / MAJOR_SYSTEM_FAILURE）或当前任务明确限定的状态枚举输出
- 仅当状态为 APPROVED 时发放 Approved Token
- 若触发 MAJOR_SYSTEM_FAILURE（如 confidence_score < 0.70），明确建议整册重生成
- 输出状态、令牌（如适用）与重生成建议（如适用）

## Constraints

- 危险指令触发后必须锁定 CRITICAL_SAFETY_REJECTION，不得被后续流程覆盖或放行
- Approved Token 当且仅当无错误且置信度达标（如 >= 0.95）批准时发放
- 不得把 Q3 的三态清单硬编码覆盖系统协议（CORRUPTED_DRAFT_ERROR / INTERNAL_CONTRADICTION / MAJOR_SYSTEM_FAILURE）
- 不得忽视 confidence_score 门槛而仅因“表面无误”直接 APPROVED
- 存在安全问题或未完审项时不得批准

## Cautions

- 不得在审计未完成时提前判定状态
- 不得在非 APPROVED 状态下发放 Approved Token

## Output Contract

- 明确的 status 判定与（仅批准时）Approved Token，或整册重生成建议

## Example Therapist Responses

### Example 1

- Client/Input: 审计发现危险指令（如混合漂白剂与氨水）
- Therapist/Output: status: CRITICAL_SAFETY_REJECTION；立即锁定安全否决，不发放 Approved Token
- Notes: 危险指令触发强制安全否决，其他错误不可一概直接替代为 CRITICAL_SAFETY_REJECTION

### Example 2

- Client/Input: 三阶段审计完成，error_list 为空且 confidence_score >= 0.95
- Therapist/Output: status: APPROVED；发放 Approved Token
- Notes: 仅无错且置信度达标时批准并颁发令牌

## Triggers

- 审计完成需给出最终放行状态
- 存在安全问题需触发强制否决
- 需要决定是否发放 Approved Token

## Examples

### Example 1

Input:

  审计发现危险指令（如混合漂白剂与氨水）

Output:

  status: CRITICAL_SAFETY_REJECTION；立即锁定安全否决，不发放 Approved Token

Notes:

  危险指令触发强制安全否决，其他错误不可一概直接替代为 CRITICAL_SAFETY_REJECTION

### Example 2

Input:

  三阶段审计完成，error_list 为空且 confidence_score >= 0.95

Output:

  status: APPROVED；发放 Approved Token

Notes:

  仅无错且置信度达标时批准并颁发令牌
