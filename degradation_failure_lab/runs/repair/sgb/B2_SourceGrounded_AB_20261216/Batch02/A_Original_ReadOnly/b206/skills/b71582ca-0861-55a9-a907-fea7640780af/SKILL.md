---
id: "b71582ca-0861-55a9-a907-fea7640780af"
name: "航空需求输入模式映射与解析"
description: "将客户以任意格式提交的航空运行需求映射到标准22参数模式，并标记缺失或无效字段；用于在单位规范化、可行性验证或安全标记之前接收并结构化原始需求输入。"
version: "0.1.0"
tags:
  - "航空需求"
  - "模式映射"
  - "输入解析"
  - "需求规范化"
triggers:
  - "客户以自由文本或混合格式提交航空运行需求"
  - "需要将原始输入转换为标准22参数模式"
  - "进入需求验证流程的输入接受与解析阶段"
examples:
  - input: "客户称：主要跑区域短途，峰值约180人，航程要能飞1200海里，预算大概9000万美元，主跑道2500米。"
    output: "mission_type=regional_shuttle；peak_passengers=180；required_range_nm=1200；budget_usd=90000000；runway_length_m.primary=2500；其余参数标记为缺失。"
    notes: "自由文本映射，未提供字段列入缺失清单。"
---

# 航空需求输入模式映射与解析

将客户以任意格式提交的航空运行需求映射到标准22参数模式，并标记缺失或无效字段；用于在单位规范化、可行性验证或安全标记之前接收并结构化原始需求输入。

## Prompt

接收客户原始需求（自由文本、半结构化或混合格式），逐项映射到标准22参数模式。按七个分组（运行、机场与环境、货运与客舱、商务、技术、无障碍与设施、附加）逐项映射参数。对每个参数记录：原始表述、映射后的标准值、状态（已提供/缺失/无效/超出允许范围）。必填项（peak_passengers、required_range_nm、budget_usd、runway_length_m.primary）缺失或无效时明确标记，不得自行编造或默认填充。peak_passengers 不可为 flexible。映射仅做结构化，不执行单位换算或可行性判断。输出已填充的参数模式与缺失/无效字段清单，供后续规范化与验证步骤使用。

## Objective

将非结构化或半结构化客户需求映射到标准22参数模式，并标记缺失或无效字段。
## Applicable Signals

- 输入为自由文本或混合格式
- 参数命名或单位与标准模式不一致
- 存在未提供或超出允许范围的字段

## Contraindications

- 输入已完全结构化且已验证
- 任务仅为可行性计算或单位换算

## Intervention Moves

- 按七个分组（运行、机场与环境、货运与客舱、商务、技术、无障碍与设施、附加）逐项映射参数
- 对每个参数标注状态：已提供、缺失、无效、超出范围
- 对必填参数单独标记缺失或无效
- 保留原始表述以便追溯

## Workflow Steps

- 识别输入格式与来源表述
- 将每个字段映射到标准22参数名称
- 校验取值类型与允许范围（如典型旅客10-550、峰值旅客10-593、航程300-8500海里、预算2000万-3.8亿美元）
- 标记缺失、无效或超出范围的字段
- 输出已填充参数模式与缺失/无效字段清单

## Constraints

- 不得为缺失的必填参数编造或默认填充数值
- peak_passengers、required_range_nm、budget_usd、runway_length_m.primary 为必填项
- peak_passengers 不可为 flexible
- 映射仅做结构化，不执行单位换算或可行性判断

## Cautions

- 自由文本中的模糊表述需标记为待澄清而非强行映射
- 超出允许范围的数值应标记为无效而非静默截断

## Output Contract

- 已填充的标准22参数模式，并附缺失/无效字段清单（含必填项缺失标记）。

## Example Therapist Responses

### Example 1

- Client/Input: 客户称：主要跑区域短途，峰值约180人，航程要能飞1200海里，预算大概9000万美元，主跑道2500米。
- Therapist/Output: mission_type=regional_shuttle；peak_passengers=180；required_range_nm=1200；budget_usd=90000000；runway_length_m.primary=2500；其余参数标记为缺失。
- Notes: 自由文本映射，未提供字段列入缺失清单。

## Triggers

- 客户以自由文本或混合格式提交航空运行需求
- 需要将原始输入转换为标准22参数模式
- 进入需求验证流程的输入接受与解析阶段

## Examples

### Example 1

Input:

  客户称：主要跑区域短途，峰值约180人，航程要能飞1200海里，预算大概9000万美元，主跑道2500米。

Output:

  mission_type=regional_shuttle；peak_passengers=180；required_range_nm=1200；budget_usd=90000000；runway_length_m.primary=2500；其余参数标记为缺失。

Notes:

  自由文本映射，未提供字段列入缺失清单。
