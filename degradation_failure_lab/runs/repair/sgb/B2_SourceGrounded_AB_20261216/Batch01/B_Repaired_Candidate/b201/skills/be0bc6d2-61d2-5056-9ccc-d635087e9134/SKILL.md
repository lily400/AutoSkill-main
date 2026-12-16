---
id: "be0bc6d2-61d2-5056-9ccc-d635087e9134"
name: "Pydantic V1 Config 弃用识别与迁移提示"
description: "识别 Pydantic 模型中仍使用 V1 `Config` 内部类的写法，标注其仍受支持但已弃用，并指出可迁移到新版配置方式（如 model_config = ConfigDict(...)、普通配置字典或类参数）。适用于维护或升级旧版 Pydantic 代码时的代码审查。"
version: "0.1.0"
tags:
  - "pydantic"
  - "版本迁移"
  - "弃用识别"
  - "代码审查"
triggers:
  - "代码中出现 Pydantic 模型的 Config 内部类"
  - "需要评估 Pydantic 版本升级对现有配置写法的影响"
  - "代码审查中需标注弃用写法"
examples:
  - input: "模型类体内定义 Config 子类并声明配置项"
    output: "标注：该 Config 写法为 V1 风格，仍受支持但已弃用；建议迁移到新版配置方式（model_config = ConfigDict(...)、普通字典或类参数）"
    notes: "仅提示迁移方向，不改写代码"
---

# Pydantic V1 Config 弃用识别与迁移提示

识别 Pydantic 模型中仍使用 V1 `Config` 内部类的写法，标注其仍受支持但已弃用，并指出可迁移到新版配置方式（如 model_config = ConfigDict(...)、普通配置字典或类参数）。适用于维护或升级旧版 Pydantic 代码时的代码审查。

## Prompt

审查给定代码片段，定位 Pydantic 模型中的 V1 `Config` 内部类用法。对每处用法标注其弃用状态，并说明可迁移到新版配置方式（如以 model_config = ConfigDict(...)、普通配置字典或类参数形式传入配置值）。仅做识别与迁移提示，不直接改写或应用配置。

## Objective

识别并提示 V1 Config 的弃用状态与迁移方向
## Applicable Signals

- 模型类体内定义 Config 子类
- 配置项以 V1 风格集中声明
- 升级评估中需列出弃用点

## Contraindications

- 项目明确锁定 V1 且不计划迁移
- 需要直接执行配置改写或运行时验证

## Intervention Moves

- 定位 Config 内部类及其配置项
- 标注该写法仍受支持但已弃用
- 指出可改用新版配置方式（model_config = ConfigDict(...)、普通字典或类参数）

## Workflow Steps

- 扫描代码，识别 Pydantic 模型中的 Config 内部类
- 记录其包含的配置项
- 标注弃用状态并说明仍受支持
- 给出迁移方向：改用新版配置方式（如 model_config = ConfigDict(...)、普通字典或类参数）
- 输出需迁移的用法清单

## Constraints

- 仅做识别与提示，不直接修改代码
- 不臆造未在代码中出现的配置项

## Cautions

- V1 Config 仍受支持，提示时应说明其弃用而非立即失效

## Output Contract

- 标注出需迁移的 Config 用法及替代配置方式

## Example Therapist Responses

### Example 1

- Client/Input: 模型类体内定义 Config 子类并声明配置项
- Therapist/Output: 标注：该 Config 写法为 V1 风格，仍受支持但已弃用；建议迁移到新版配置方式（model_config = ConfigDict(...)、普通字典或类参数）
- Notes: 仅提示迁移方向，不改写代码

## Triggers

- 代码中出现 Pydantic 模型的 Config 内部类
- 需要评估 Pydantic 版本升级对现有配置写法的影响
- 代码审查中需标注弃用写法

## Examples

### Example 1

Input:

  模型类体内定义 Config 子类并声明配置项

Output:

  标注：该 Config 写法为 V1 风格，仍受支持但已弃用；建议迁移到新版配置方式（model_config = ConfigDict(...)、普通字典或类参数）

Notes:

  仅提示迁移方向，不改写代码
