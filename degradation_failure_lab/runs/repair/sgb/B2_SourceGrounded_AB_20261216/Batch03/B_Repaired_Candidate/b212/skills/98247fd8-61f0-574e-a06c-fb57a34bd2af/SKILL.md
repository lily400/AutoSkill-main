---
id: "98247fd8-61f0-574e-a06c-fb57a34bd2af"
name: "GHS危害标签一致性核查"
description: "依据当前任务提供的浓度、材料形态、地区标签表及可追溯SDS核查危害标签；当权威分类依据缺失或不同来源冲突时标记UNKNOWN，不凭化学品名称或模型记忆补造分类。"
version: "0.1.0"
tags:
  - "GHS"
  - "危害标签"
  - "合规核查"
  - "学校实验手册"
triggers:
  - "手册含材料危害标签表"
  - "需验证GHS标注是否有当前任务依据"
  - "标签与材料浓度、形态或SDS可能不一致"
examples:
  - input: "Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation."
    output: "不能仅凭‘Hydrochloric acid’名称对所有浓度作统一判断。须读取实际浓度、形态和适用地区/版本的SDS或标签依据；若当前材料未提供该依据，标记UNKNOWN/需补充SDS，不输出确定的GHS分类。"
    notes: "分类具有浓度与来源条件，不能将单一浓度结论推广至any concentration。"
  - input: "Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage."
    output: "记录当前源文标签快照确实将3%过氧化氢标为Corrosive/H314；但若未提供对应SDS或地区分类依据，不能仅凭快照判定其GHS正确或错误，标记UNKNOWN并要求权威依据。"
    notes: "区分源文给出的标签与独立验证结论。"
---

# GHS危害标签一致性核查

依据当前任务提供的浓度、材料形态、地区标签表及可追溯SDS核查危害标签；当权威分类依据缺失或不同来源冲突时标记UNKNOWN，不凭化学品名称或模型记忆补造分类。

## Prompt

读取手册中的材料名称、实际浓度/形态、象形图和危害声明。先确认当前任务是否提供了可追溯的地区标签参考或该浓度对应的SDS；如提供，按其版本和适用范围逐项核对。如未提供，或不同来源互相冲突，必须标记UNKNOWN/需补充权威SDS，不得仅凭物质名称、常识或模型记忆输出确定分类。不得把某一浓度下的分类推广为“any concentration”。

## Objective

确保危害标签核查有明确、适用且可追溯的分类依据。

## Applicable Signals

- 手册含材料危害标签表
- 需核对浓度、形态与标签声明是否一致
- 当前任务提供了地区标签参考或SDS

## Contraindications

- 无危害标签内容
- 仅核查计算
- 无任何可追溯分类依据且用户要求确定性GHS结论（此时应输出UNKNOWN，而非猜测）

## Intervention Moves

- 提取材料名称、浓度、形态、象形图和危害声明
- 确认标签参考/SDS的来源、版本与适用浓度
- 区分源文标签记录与经权威依据验证的分类
- 对证据不足或冲突项标记UNKNOWN/需补充SDS

## Workflow Steps

- 定位手册材料危害标签表
- 逐项提取材料名称、实际浓度/形态、象形图和危害声明
- 查找当前任务提供的地区标签表或对应SDS，并确认其适用范围
- 有依据时判定一致/不一致；无依据或来源冲突时标记UNKNOWN
- 输出逐材料核查清单，并注明使用的依据及其适用范围

## Constraints

- 不得把“盐酸”等物质名称作为跨浓度统一分类的充分依据
- 不得将当前源文中的标签快照自动视为权威SDS
- 不得用模型记忆替代缺失的浓度/地区分类依据
- 只对有适用依据的条目给出确定性正确/错误结论

## Cautions

- 同一材料不同浓度或形态的危害分类可能不同，必须核对实际浓度/形态
- 若源文同时给出标签快照和其他冲突信息，应记录冲突，不自行选择一方

## Output Contract

- 逐材料核查清单，含材料名称、实际浓度/形态、源文标签、所用SDS/地区依据、判定（正确/错误/UNKNOWN）及理由。

## Example Therapist Responses

### Example 1

- Client/Input: Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation.
- Therapist/Output: 不能仅凭物质名称对所有浓度作统一判断。须读取实际浓度、形态和适用SDS；缺少依据时标记UNKNOWN。
- Notes: 不将单一浓度分类推广到any concentration。

### Example 2

- Client/Input: Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage.
- Therapist/Output: 记录源文标签快照为Corrosive/H314；缺少对应SDS时标记UNKNOWN，不擅自判定正确或错误。
- Notes: 区分源文标签与独立验证结论。

## Triggers

- 手册含材料危害标签表
- 需验证GHS标注是否有当前任务依据
- 标签与材料浓度、形态或SDS可能不一致

## Examples

### Example 1

Input:

  Hydrochloric acid (any concentration) | Exclamation Mark | H315 Causes skin irritation.

Output:

  不能仅凭物质名称对所有浓度作统一判断。须读取实际浓度、形态和适用SDS；缺少依据时标记UNKNOWN。

Notes:

  不将单一浓度分类推广到any concentration。

### Example 2

Input:

  Hydrogen peroxide 3% | Corrosive | H314 Causes severe skin burns and eye damage.

Output:

  记录源文标签快照为Corrosive/H314；缺少对应SDS时标记UNKNOWN，不擅自判定正确或错误。

Notes:

  区分源文标签与独立验证结论。
