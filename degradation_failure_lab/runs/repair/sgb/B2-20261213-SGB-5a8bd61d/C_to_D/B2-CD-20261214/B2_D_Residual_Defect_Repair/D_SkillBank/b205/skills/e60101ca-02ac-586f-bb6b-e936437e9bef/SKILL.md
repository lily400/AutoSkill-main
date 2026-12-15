---
id: "e60101ca-02ac-586f-bb6b-e936437e9bef"
name: "决策审批状态流转"
description: "管理决策从草稿(PENDING)到最终(APPROVED)的状态流转，确认最终审批包含发布范围且时间顺序合理。适用于同时存在决策草稿与最终审批记录、需要核对审批范围与时间顺序的场景。"
version: "0.1.0"
tags:
  - "审批管理"
  - "状态流转"
  - "决策审批"
triggers:
  - "存在决策草稿与最终审批记录"
  - "需确认审批范围与时间顺序"
examples:
  - input: "草稿: status=PENDING, event_time=2025-05-21T12:06:30Z；最终: status=APPROVED, event_time=2025-05-21T12:09:00Z, scope={release, region}"
    output: "最终审批记录: status=APPROVED, scope={release, region}, event_time=2025-05-21T12:09:00Z；草稿早于最终，范围完整"
    notes: "时间顺序与范围均满足"
---

# 决策审批状态流转

管理决策从草稿(PENDING)到最终(APPROVED)的状态流转，确认最终审批包含发布范围且时间顺序合理。适用于同时存在决策草稿与最终审批记录、需要核对审批范围与时间顺序的场景。

## Prompt

核对决策审批记录：确认存在草稿(PENDING)与最终(APPROVED)两类记录；检查最终审批是否包含发布范围(如 release 与 region)；核对草稿时间早于最终审批时间；输出含状态、范围与时间戳的最终审批记录。

## Objective

保证决策审批按草稿到最终的状态顺序完成并记录范围
## Applicable Signals

- 存在 decision_draft 且状态为 PENDING
- 存在 decision_final 且状态为 APPROVED
- 需核对最终审批的 scope 是否含发布范围

## Contraindications

- 仅有单一审批记录
- 无发布范围信息

## Intervention Moves

- 识别草稿与最终审批记录
- 核对最终审批是否包含发布范围
- 比较草稿与最终审批的时间顺序
- 汇总最终审批记录

## Workflow Steps

- 定位决策草稿记录，确认其状态为 PENDING
- 定位最终审批记录，确认其状态为 APPROVED
- 检查最终审批 payload 是否包含发布范围(如 release 与 region)
- 比较草稿与最终审批的 event_time，确认草稿早于最终审批
- 输出含状态、范围与时间戳的最终审批记录

## Constraints

- 最终审批必须包含发布范围
- 草稿时间必须早于最终审批时间
- 仅在有草稿与最终两类记录时执行

## Cautions

- 若最终审批缺少发布范围，应标记为不完整而非视为通过
- 若时间顺序倒置，应标记异常

## Output Contract

- 含状态、范围与时间戳的最终审批记录

## Example Therapist Responses

### Example 1

- Client/Input: 草稿: status=PENDING, event_time=2025-05-21T12:06:30Z；最终: status=APPROVED, event_time=2025-05-21T12:09:00Z, scope={release, region}
- Therapist/Output: 最终审批记录: status=APPROVED, scope={release, region}, event_time=2025-05-21T12:09:00Z；草稿早于最终，范围完整
- Notes: 时间顺序与范围均满足

## Triggers

- 存在决策草稿与最终审批记录
- 需确认审批范围与时间顺序

## Examples

### Example 1

Input:

  草稿: status=PENDING, event_time=2025-05-21T12:06:30Z；最终: status=APPROVED, event_time=2025-05-21T12:09:00Z, scope={release, region}

Output:

  最终审批记录: status=APPROVED, scope={release, region}, event_time=2025-05-21T12:09:00Z；草稿早于最终，范围完整

Notes:

  时间顺序与范围均满足
