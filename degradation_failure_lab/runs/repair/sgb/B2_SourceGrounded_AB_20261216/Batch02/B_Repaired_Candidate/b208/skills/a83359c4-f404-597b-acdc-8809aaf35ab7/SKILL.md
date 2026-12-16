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
  - "需核对当前模板的路由结构"
  - "需校验选目清单或元数据包字段完整性"
---

# 策展元数据与路由格式规范

提供戏剧策展交付物的机器可解析字段结构参考，涵盖选目清单、元数据包、获取请求与路由对象，用于向档案库提交标准化交付物时对齐格式。

## Prompt

当需要生成或校验机器可解析的策展交付物时，先选当前模板；仅在采用第169–175行模板时按下述规范组织输出：selection_list 为对象数组，每项含 work_id、title、playwright、year_first_publication、region、country、language、genre_tags（数组）、canonical_or_marginal、rights_status（cleared/pending/unknown/escalated）、rights_notes，以及 provenance 对象（catalog_id、source_link）；metadata_packets 为以 work_id 为键的字典，含 author_details、publication_history、geographic_classification、linguistic_classification、rights_assessment、ethical_notes、provenance_summary；acquisition_requests 为对象数组，含 target_work_or_collection、desired_license_type（exhibition/excerpt/performance）、current_status、required_by_date、provenance_evidence_link、notes_for_orchestrator；routing 对象含 to_interpretive_analyst 与 to_digital_archivist 两个布尔字段。仅做格式参考与字段对齐，不替代内容策展判断。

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
- 键控模板下以 work_id 为键关联元数据包与选目清单
- 采用布尔路由模板时设置 routing 布尔字段以指示下游接收方

## Workflow Steps

- 确认交付物包含 selection_list、metadata_packets、acquisition_requests、routing 四个区块
- 按字段清单填充 selection_list 每项及其 provenance
- 键控模板下以 work_id 为键构建 metadata_packets
- 按枚举填写 acquisition_requests 各字段
- 采用布尔路由模板时设置 routing 布尔字段并核对字段完整性

## Constraints

- 所列字段属于对应源文模板示例；不同当前任务使用各自明确要求的仓库格式（包括不同版本），不得强制套用旧字段结构或臆造缺失字段。

- 第169行模板的 rights_status 仅取 cleared/pending/unknown/escalated
- 第174行模板的 desired_license_type 仅取 exhibition/excerpt/performance
- 第171行模板以 work_id 为键；第328行模板为与 selection_list 一一对应的数组
- 第175行模板的 routing 内含布尔字段；第757–761行使用 dispatch、escalations 等当前字段

## Cautions

- 本规范仅约束格式，不替代权利核实与伦理判断
- 字段缺失或枚举越界会导致档案库解析失败

## Output Contract

- 符合字段规范的选目清单、元数据包、获取请求与路由结构，可被档案库机器解析。

## Triggers

- 需生成机器可解析的策展交付物
- 需核对当前模板的路由结构
- 需校验选目清单或元数据包字段完整性
