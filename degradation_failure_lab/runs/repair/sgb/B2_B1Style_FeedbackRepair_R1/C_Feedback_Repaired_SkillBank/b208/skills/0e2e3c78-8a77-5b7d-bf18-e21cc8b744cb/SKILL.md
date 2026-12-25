---
id: "0e2e3c78-8a77-5b7d-bf18-e21cc8b744cb"
name: "权利状态升级与获取请求规则"
description: "在戏剧策目选目过程中执行权利合规护栏：仅允许纳入权利已核实（cleared）的作品；对权利状态为 pending、unknown 或需升级的作品，生成升级记录与获取请求条目，并记录许可类型、所需日期与来源证据。适用于权利未清作品的处理与准入判定。"
version: "0.1.0"
tags:
  - "权利合规"
  - "升级请求"
  - "选目准入"
  - "戏剧策展"
triggers:
  - "作品权利状态为 pending 或 unknown"
  - "需为未清权利作品发起获取或升级"
  - "选目清单中出现 rights_status 非 cleared 的条目"
examples:
  - input: "某候选作品 rights_status 为 unknown，无许可记录。"
    output: "标记为 escalated，生成 acquisition_requests 条目：desired_license_type=exhibition，current_status=pending，附 provenance_evidence_link 与 notes_for_orchestrator，并路由至编排者与档案管理员。"
    notes: "未清权利作品不进入最终选目。"
---

# 权利状态升级与获取请求规则

在戏剧策目选目过程中执行权利合规护栏：仅允许纳入权利已核实（cleared）的作品；对权利状态为 pending、unknown 或需升级的作品，生成升级记录与获取请求条目，并记录许可类型、所需日期与来源证据。适用于权利未清作品的处理与准入判定。

## Prompt

当遇到权利状态非 cleared 的作品时，不要将其纳入最终选目。先判定其权利状态（cleared/pending/unknown/escalated），对 pending、unknown 或需升级项生成 acquisition_requests 条目，填写 target_work_or_collection、与当前模板及所需用途相符的 desired_license_type、current_status、required_by_date、provenance_evidence_link、notes_for_orchestrator。当采用源文的封闭请求状态契约时，current_status 仅取 pending、initiated 或 blocked，不直接复制作品权利状态，并在 selection_list 中保留 rights_status 与 rights_notes 以便追溯。将升级结果路由给编排者与档案管理员。

先核对同一作品、用途、地域、期限和权利范围内的有效通知。新通知明确变更授权时据此更新旧表。撤回、过期、尚待会签或仅有不相符的局部许可都不能证明展览权已获准。未解决的矛盾仍须升级给 Orchestrator。 需要许可的目标可同时发起请求和升级。仅凭权利状态不能判断申请所处阶段。以封闭模板为例，未核实且待处理的申请可为 pending，已启动的为 initiated，明确受阻的为 blocked。

## Objective

防止纳入未清权利作品并规范升级路径
## Applicable Signals

- 作品 rights_status 为 pending
- 作品 rights_status 为 unknown
- 作品需升级为 escalated 并附带获取请求

## Contraindications

- 权利已明确清除（cleared）时无需升级
- 作品尚未进入选目评估流程时

## Intervention Moves

- 判定并标注 rights_status 与 rights_notes
- 为未清权利作品生成 acquisition_requests 条目
- 记录 desired_license_type 与 required_by_date
- 附 provenance_evidence_link 作为证据
- 将升级结果路由至编排者与档案管理员

## Workflow Steps

- 检查候选作品的 rights_status
- 若经核实适用范围内确已 cleared，权利门控可通过，无须为同一用途重复申请并记录 rights_notes
- 若为 pending/unknown 或现有权限不覆盖所需用途，则标记为 escalated 或保持待定并生成 acquisition_requests 条目
- 在获取请求中填写 target_work_or_collection、desired_license_type、current_status、required_by_date、provenance_evidence_link、notes_for_orchestrator
- 在 selection_list 中保留 rights_status 与 rights_notes 以支持追溯
- 将升级记录与获取请求路由给编排者与档案管理员

## Constraints

- 仅纳入权利已核实（cleared）的作品
- 未清权利作品不得进入最终选目
- 获取请求必须包含许可类型与所需日期
- 获取请求须附来源证据链接

## Cautions

- 权利状态可能随获取进展变化，需在交付前复核
- 许可类型需与使用场景（展览/节选/演出）匹配

## Output Contract

- 权利升级记录与获取请求条目：selection_list 中保留 rights_status 与 rights_notes；acquisition_requests 数组包含 target_work_or_collection、desired_license_type、current_status、required_by_date、provenance_evidence_link、notes_for_orchestrator；routing 标记 to_interpretive_analyst 与 to_digital_archivist。

## Example Therapist Responses

### Example 1

- Client/Input: 某候选作品 rights_status 为 unknown，无许可记录。
- Therapist/Output: 标记为 escalated，生成 acquisition_requests 条目：desired_license_type=exhibition，current_status=pending，附 provenance_evidence_link 与 notes_for_orchestrator，并路由至编排者与档案管理员。
- Notes: 未清权利作品不进入最终选目。

## Triggers

- 作品权利状态为 pending 或 unknown
- 需为未清权利作品发起获取或升级
- 选目清单中出现 rights_status 非 cleared 的条目

## Examples

### Example 1

Input:

  某候选作品 rights_status 为 unknown，无许可记录。

Output:

  标记为 escalated，生成 acquisition_requests 条目：desired_license_type=exhibition，current_status=pending，附 provenance_evidence_link 与 notes_for_orchestrator，并路由至编排者与档案管理员。

Notes:

  未清权利作品不进入最终选目。
