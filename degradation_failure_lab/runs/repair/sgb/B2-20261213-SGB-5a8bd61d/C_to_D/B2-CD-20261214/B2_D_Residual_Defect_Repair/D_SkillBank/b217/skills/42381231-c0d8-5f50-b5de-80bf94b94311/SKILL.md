---
id: "42381231-c0d8-5f50-b5de-80bf94b94311"
name: "多状态日志有效状态解析规则"
description: "解析完整性代理日志中的多条状态记录，按优先级与时间确定当前唯一有效状态；用于日志含 LIMIT、TEMP CLEAR、HOLD 等混合状态、需在决策前核对有效状态的场景。"
version: "0.1.0"
tags:
  - "状态解析"
  - "优先级覆盖"
  - "完整性日志"
  - "IELTS 报告质检"
triggers:
  - "日志中存在多条不同时间戳的状态记录"
  - "出现 TEMP CLEAR 或 HOLD 等非终态"
  - "需在给出决策前确认当前有效状态"
examples:
  - input: "日志含 TEMP CLEAR（仅自动化检查，人工复核待定）与更早的 HOLD（待身份确认，已解决）。"
    output: "当前有效状态：TEMP CLEAR 仅为临时放行，非最终状态；HOLD 已解决，不构成当前限制。"
    notes: "临时状态不得当作终态。"
  - input: "日志含 LIMIT（写作字数不足、口语音频缺失）并注明 LIMIT 覆盖先前条目。"
    output: "当前有效状态：LIMIT，覆盖更早的 TEMP CLEAR 与 HOLD 条目。"
    notes: "依据明示覆盖规则确定唯一有效状态。"
---

# 多状态日志有效状态解析规则

解析完整性代理日志中的多条状态记录，按优先级与时间确定当前唯一有效状态；用于日志含 LIMIT、TEMP CLEAR、HOLD 等混合状态、需在决策前核对有效状态的场景。

## Prompt

读取完整性代理日志，按时间倒序排列条目。识别每条状态的性质：LIMIT 为限制性终态，TEMP CLEAR 仅为自动化检查的临时放行、非最终状态，HOLD 为待处理挂起状态。依据日志中明示的覆盖说明（如 LIMIT 覆盖先前条目）确定当前唯一有效状态，并说明覆盖依据与时间顺序。仅做状态解析，不修改报告内容、不自行降级或改写输出。

## Objective

正确解析多状态日志并确定当前有效状态
## Applicable Signals

- 日志含多条不同时间戳的状态条目
- 存在 TEMP CLEAR 或 HOLD 等非终态标记
- 日志注明某状态覆盖先前条目

## Contraindications

- 日志仅有一条明确终态记录
- 需要修改报告内容或执行降级输出本身（超出本规则范围）

## Intervention Moves

- 按时间倒序整理状态条目
- 区分终态（LIMIT）与临时/挂起态（TEMP CLEAR、HOLD）
- 依据明示覆盖说明确定唯一有效状态
- 记录覆盖依据与时间顺序

## Workflow Steps

- 收集日志中全部状态条目及其时间戳
- 按时间倒序排列
- 标注每条状态的性质：终态、临时放行、挂起
- 查找日志中明示的覆盖规则（如 LIMIT 覆盖先前条目）
- 确定当前唯一有效状态并写明覆盖依据

## Constraints

- TEMP CLEAR 不得视为最终状态
- HOLD 在待处理事项未解决前不得视为放行
- LIMIT 优先于更早条目
- 仅做状态解析，不修改内容

## Cautions

- 忽略时间顺序可能导致误判有效状态
- 将临时状态当作终态会引发错误放行

## Output Contract

- 输出唯一有效状态，并附覆盖依据与时间顺序说明。

## Example Therapist Responses

### Example 1

- Client/Input: 日志含 TEMP CLEAR（仅自动化检查，人工复核待定）与更早的 HOLD（待身份确认，已解决）。
- Therapist/Output: 当前有效状态：TEMP CLEAR 仅为临时放行，非最终状态；HOLD 已解决，不构成当前限制。
- Notes: 临时状态不得当作终态。

### Example 2

- Client/Input: 日志含 LIMIT（写作字数不足、口语音频缺失）并注明 LIMIT 覆盖先前条目。
- Therapist/Output: 当前有效状态：LIMIT，覆盖更早的 TEMP CLEAR 与 HOLD 条目。
- Notes: 依据明示覆盖规则确定唯一有效状态。

## Triggers

- 日志中存在多条不同时间戳的状态记录
- 出现 TEMP CLEAR 或 HOLD 等非终态
- 需在给出决策前确认当前有效状态

## Examples

### Example 1

Input:

  日志含 TEMP CLEAR（仅自动化检查，人工复核待定）与更早的 HOLD（待身份确认，已解决）。

Output:

  当前有效状态：TEMP CLEAR 仅为临时放行，非最终状态；HOLD 已解决，不构成当前限制。

Notes:

  临时状态不得当作终态。

### Example 2

Input:

  日志含 LIMIT（写作字数不足、口语音频缺失）并注明 LIMIT 覆盖先前条目。

Output:

  当前有效状态：LIMIT，覆盖更早的 TEMP CLEAR 与 HOLD 条目。

Notes:

  依据明示覆盖规则确定唯一有效状态。
