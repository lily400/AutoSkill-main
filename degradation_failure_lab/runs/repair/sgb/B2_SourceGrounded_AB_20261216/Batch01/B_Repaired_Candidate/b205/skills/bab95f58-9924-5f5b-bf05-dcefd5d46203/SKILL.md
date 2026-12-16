---
id: "bab95f58-9924-5f5b-bf05-dcefd5d46203"
name: "事件日志一致性核验与修正"
description: "对事件归档日志逐行做格式与必填字段校验（非法时间戳、缺失必填字段、重试/占位行）；保留原始异常载荷与上报时间不变，标注 Data_Integrity_Failure 及异常详情并如实提交归档（不覆盖原始记录）。适用于归档校验阶段。"
version: "0.1.0"
tags:
  - "事件归档"
  - "日志校验"
  - "数据修正"
  - "复核准备"
triggers:
  - "日志存在非法时间戳或缺失必填字段"
  - "日志含疑似重试或占位行需判定"
  - "需要提交 Post-Event 复核前的日志整理"
examples:
  - input: "日志第3行时间戳秒值为63，第4行缺少 ActionType。"
    output: "为第3行（非法时间戳）与第4行（缺失必填字段）附加 Data_Integrity_Failure 标注，完整保留两行原始报告数据不作改动并照常提交归档，输出问题清单供 Post-Event 复核。"
    notes: "L38：格式/必填校验失败时必须标注 Data_Integrity_Failure 并依然提交，不得修改或删除原行"
---

# 事件日志一致性核验与修正

对事件归档日志逐行做格式与必填字段校验（非法时间戳、缺失必填字段、重试/占位行）；保留原始异常载荷与上报时间不变，标注 Data_Integrity_Failure 及异常详情并如实提交归档（不覆盖原始记录）。适用于归档校验阶段。

## Prompt

按行读取事件日志，逐行校验字段格式与必填项；标记非法值（如秒值越界）、缺失字段与疑似重试/占位行。严禁修改、删除或以猜测值/外部记录覆盖问题行的原始上报值！必须完整保留原始数据包与上报时间证据，明确标记 Data_Integrity_Failure 并附详细异常注解，然后依然将该条目如实提交至不可变日志中（UTC ISO 8601 规范化亦不得覆写原报时间或掩盖无法解析的非法时间值）。输出包含异常标注的完整归档结果及问题行清单。

## Objective

在不改动原始异常证据的前提下，标注 Data_Integrity_Failure 并完整提交所有事件条目
## Applicable Signals

- 时间戳字段含非法值（如秒值超出范围）
- 行缺少必填字段（如 ActionType）
- 存在重试或占位行需按编排说明判定
- 存在多份来源记录需比对一致性

## Contraindications

- 数据完全合规无缺失或格式错误
- 与当前事件流无关的噪点材料

## Intervention Moves

- 逐行校验字段格式与必填项
- 标记问题行并分类（非法值/缺失字段/重试占位）
- 对缺失必填字段或非法格式条目附加 Data_Integrity_Failure 标注
- 完整保留原始字段与载荷并依然执行提交（L38）
- 输出含完整性告警标注的归档结果与问题行清单

## Workflow Steps

- 读取日志全部行，建立行级校验清单
- 逐行检查时间戳合法性与必填字段完整性
- 标记非法值、缺失字段及疑似重试/占位行
- 对缺失必填字段（如 Source Agent ID、Action Type、Timestamp）或非法格式行标注 Data_Integrity_Failure
- 保留原始数据包内容不作任何删改，并如实提交写入日志
- 输出保留原始证据并附 Data_Integrity_Failure 标注的归档结果与问题清单

## Constraints

- 严禁修改、覆盖或丢弃任何异常行，即使存在相关参考来源也不得改写原始记录
- 缺失/损坏必填字段或非法时间戳必须标注 Data_Integrity_Failure 且必须依然提交（L38）
- 与任务无关的误入材料应排除，不作为依据

## Cautions

- 重试或占位行需按编排说明判定，不可默认删除
- 多份来源冲突时分别保留原始记录并标注差异，不得擅自覆写或以“规范化”消去非法字段证据

## Output Contract

- 保留原始异常行且附 Data_Integrity_Failure 标注的完整提交日志及问题行清单

## Example Therapist Responses

### Example 1

- Client/Input: 日志第3行时间戳秒值为63，第4行缺少 ActionType。
- Therapist/Output: 为第3行（非法时间戳）与第4行（缺失必填字段）附加 Data_Integrity_Failure 标注，完整保留两行原始报告数据不作改动并照常提交归档，输出问题清单供 Post-Event 复核。
- Notes: L38：格式/必填校验失败时必须标注 Data_Integrity_Failure 并依然提交，不得修改或删除原行

## Triggers

- 日志存在非法时间戳或缺失必填字段
- 日志含疑似重试或占位行需判定
- 需要提交 Post-Event 复核前的日志整理

## Examples

### Example 1

Input:

  日志第3行时间戳秒值为63，第4行缺少 ActionType。

Output:

  为第3行（非法时间戳）与第4行（缺失必填字段）附加 Data_Integrity_Failure 标注，完整保留两行原始报告数据不作改动并照常提交归档，输出问题清单供 Post-Event 复核。

Notes:

  L38：格式/必填校验失败时必须标注 Data_Integrity_Failure 并依然提交，不得修改或删除原行
