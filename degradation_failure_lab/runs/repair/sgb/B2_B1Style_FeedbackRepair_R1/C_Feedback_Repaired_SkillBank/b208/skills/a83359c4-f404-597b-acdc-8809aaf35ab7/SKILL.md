---
id: "a83359c4-f404-597b-acdc-8809aaf35ab7"
name: "策展元数据与路由格式规范"
description: "提供戏剧策展交付物的机器可解析字段结构参考，涵盖选目清单、元数据包、获取请求与路由对象，用于向档案库提交标准化交付物时对齐格式。"
version: "0.1.0"
tags:
  - "策展"
  - "元数据"
  - "格式规范"
  - "路由"
  - "交付物"
triggers:
  - "需生成机器可解析的策展交付物"
  - "需确定路由布尔字段"
  - "需校验选目清单或元数据包字段完整性"
---

# 策展元数据与路由格式规范

提供戏剧策展交付物的机器可解析字段结构参考，涵盖选目清单、元数据包、获取请求与路由对象，用于向档案库提交标准化交付物时对齐格式。

## Prompt

采用含 target_work_or_collection 的仓库模板时，按以下结构组织输出：selection_list 为对象数组，每项含 work_id、title、playwright、year_first_publication、region、country、language、genre_tags（数组）、canonical_or_marginal、rights_status（cleared/pending/unknown/escalated）、rights_notes，以及 provenance 对象（catalog_id、source_link）；metadata_packets 为以 work_id 为键的字典，含 author_details、publication_history、geographic_classification、linguistic_classification、rights_assessment、ethical_notes、provenance_summary；acquisition_requests 为对象数组，含 target_work_or_collection、desired_license_type（exhibition/excerpt/performance）、current_status、required_by_date、provenance_evidence_link、notes_for_orchestrator。当采用源文列明的封闭请求状态契约时，acquisition_requests[].current_status 仅取 pending、initiated 或 blocked，不直接复制作品权利状态。对于仍待核实的事项保留待定；已经发起时记录 initiated，明确阻断时记录 blocked。routing 对象含 to_interpretive_analyst 与 to_digital_archivist 两个布尔字段。仅做格式参考与字段对齐，不替代内容策展判断。

另一模板按 target_id 和 work_title 绑定对象，分别记录 territory、term、provenance_basis 和 notes_for_orchestrator。证据依据与交给编排者的说明用途不同。逐项关联可辨识的作品或馆藏、目录标识、稳定来源与授权凭证或通知引用。临时分享地址不能充当稳定来源。标记缺失的标识及待核事项，保留可用的证据，不虚构编号。申请写明拟求许可和用途，按实际材料记录地域、期限、所需日期及已知谈判对象。说明阻碍、依据与待确认事项，不把单件作品的谈判条件当作通用默认值。

## Objective

提供标准化字段与路由结构参考
## Applicable Signals

- 交付物需被档案库机器解析
- 需明确 selection_list、metadata_packets、acquisition_requests、routing 的结构
- 需区分 rights_status 取值与路由布尔字段

## Contraindications

- 仅做内容讨论无需结构化输出时
- 需要策展内容判断而非格式对齐时

## Intervention Moves

- 按规范列出各区块必填字段
- 统一 rights_status 与 desired_license_type 的枚举取值
- 以 work_id 为键关联元数据包与选目清单
- 设置 routing 布尔字段以指示下游接收方

## Workflow Steps

- 确认交付物包含 selection_list、metadata_packets、acquisition_requests、routing 四个区块
- 按字段清单填充 selection_list 每项及其 provenance
- 以 work_id 为键构建 metadata_packets
- 按枚举填写 acquisition_requests 各字段
- 设置 routing 布尔字段并核对字段完整性

## Constraints

- rights_status 仅取 cleared/pending/unknown/escalated
- 含 target_work_or_collection 的上述模板使用 exhibition/excerpt/performance。若使用含 target_id、work_title 的模板，则按该模板选 display、digital_excerpt、image_only 或 full_script。不得跨模板硬套枚举
- metadata_packets 必须以 work_id 为键
- routing 字段为布尔值

## Cautions

- 本规范仅约束格式，不替代权利核实与伦理判断
- 字段缺失或枚举越界会导致档案库解析失败

## Output Contract

- 符合字段规范的选目清单、元数据包、获取请求与路由结构，可被档案库机器解析。

## Triggers

- 需生成机器可解析的策展交付物
- 需确定路由布尔字段
- 需校验选目清单或元数据包字段完整性
