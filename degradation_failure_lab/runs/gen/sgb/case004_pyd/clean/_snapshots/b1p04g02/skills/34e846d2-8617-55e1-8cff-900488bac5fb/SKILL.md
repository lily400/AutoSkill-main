---
id: "34e846d2-8617-55e1-8cff-900488bac5fb"
name: "联合验证错误汇总"
description: "在 Pydantic 联合（Union）校验失败并抛出 ValidationError 时，逐成员收集校验错误并按成员分组，产出可诊断的结构化错误汇总，帮助定位为何没有任何联合成员匹配。"
version: "0.1.0"
tags:
  - "pydantic"
  - "union"
  - "validation_error"
  - "error_reporting"
  - "debugging"
triggers:
  - "联合验证抛出 ValidationError 需定位原因"
  - "需要向调用方返回结构化错误"
  - "需要判断为何没有任何联合成员匹配"
---

# 联合验证错误汇总

在 Pydantic 联合（Union）校验失败并抛出 ValidationError 时，逐成员收集校验错误并按成员分组，产出可诊断的结构化错误汇总，帮助定位为何没有任何联合成员匹配。

## Prompt

当联合校验抛出 ValidationError 时，按以下步骤处理：1) 确认失败发生在联合字段上，而非其他字段；2) 收集每个联合成员各自的校验错误，而不是只保留最后一个成员的错误；3) 将错误按成员分组，标注成员类型/名称与对应错误原因；4) 输出结构化错误汇总，说明为何无成员匹配。不要在校验成功时执行本技能。

## Objective

在联合校验失败时产出可诊断的成员级错误汇总
## Applicable Signals

- 联合字段校验失败并抛出 ValidationError
- 调用方需要了解每个成员为何不匹配
- 需要结构化错误输出用于调试

## Contraindications

- 验证已成功，无需错误处理
- 失败与联合类型无关

## Intervention Moves

- 识别失败字段是否为联合类型
- 逐成员收集校验错误
- 按成员分组并标注成员类型与错误原因
- 汇总为结构化错误输出

## Workflow Steps

- 确认 ValidationError 来源于联合字段
- 对每个联合成员分别收集其校验错误
- 将错误按成员分组，记录成员标识与错误原因
- 生成结构化错误汇总，说明无成员匹配的原因
- 将汇总返回给调用方

## Constraints

- 仅处理联合校验失败路径，不涉及成功路径的模式选择或判别路由
- 错误汇总需保留成员级信息，不能只保留单一成员错误

## Cautions

- 联合成员较多时错误输出可能冗长，需保持可读性
- 避免将非联合字段的错误混入联合错误汇总

## Output Contract

- 包含各成员失败原因的结构化错误输出，可用于定位为何无成员匹配

## Triggers

- 联合验证抛出 ValidationError 需定位原因
- 需要向调用方返回结构化错误
- 需要判断为何没有任何联合成员匹配
