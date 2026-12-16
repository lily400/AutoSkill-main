---
id: "db67a61c-3512-52d9-b551-dc333d525193"
name: "航空需求可行性状态判定"
description: "在航空运营需求规范化流程中，依据硬约束与软警告的满足情况，将需求判定为 CLEAR、SOFT_WARNING 或 HARD_FAIL 三种状态之一，并给出可推进性结论与理由。用于约束检查完成后、需要决定流程能否继续时。"
version: "0.1.0"
tags:
  - "航空需求规范化"
  - "可行性校验"
  - "约束满足判定"
  - "状态判定"
  - "阻断规则"
triggers:
  - "已完成硬约束与软警告检查"
  - "需要给出需求是否可继续推进的结论"
  - "需求规范化流程进入可行性校验收尾阶段"
examples:
  - input: "硬约束全部满足，但存在若干软警告项。"
    output: "状态：SOFT_WARNING。理由：硬约束全部满足，存在软警告项（列出具体警告）。"
    notes: "可继续推进但需关注警告项。"
  - input: "存在一项硬约束被违反。"
    output: "状态：HARD_FAIL。理由：硬约束被违反（列出违反项），无法继续推进。"
    notes: "流程阻断。"
---

# 航空需求可行性状态判定

在航空运营需求规范化流程中，依据硬约束与软警告的满足情况，将需求判定为 CLEAR、SOFT_WARNING 或 HARD_FAIL 三种状态之一，并给出可推进性结论与理由。用于约束检查完成后、需要决定流程能否继续时。

## Prompt

在硬约束与软警告检查完成后执行本判定：
1. 确认硬约束检查与软警告检查均已完成；若未完成，先返回检查环节，不做状态判定。
2. 若存在任一硬约束被违反，判定为 HARD_FAIL，说明无法继续推进，并列出被违反的硬约束。
3. 若所有硬约束均满足且存在软警告，判定为 SOFT_WARNING，列出软警告项。
4. 若所有硬约束均满足、数据完整有效且无软警告，判定为 CLEAR。
5. 输出状态结论及对应理由，作为可推进性结论交付下游。

## Objective

根据硬约束与软警告的满足情况输出明确的可推进性状态
## Applicable Signals

- 硬约束检查已完成
- 软警告检查已完成
- 需要判定需求能否继续推进

## Contraindications

- 尚未完成约束检查
- 仅需生成澄清问题而不做状态判定

## Intervention Moves

- 核对硬约束是否全部满足
- 核对是否存在软警告
- 按状态等级规则映射为 CLEAR / SOFT_WARNING / HARD_FAIL
- 附上判定理由与对应约束项

## Workflow Steps

- 确认硬约束与软警告检查均已完成
- 检查是否存在硬约束违反；若有则判定 HARD_FAIL 并列出违反项
- 若无硬约束违反，检查是否存在软警告；若有则判定 SOFT_WARNING 并列出警告项
- 若无硬约束违反且无软警告且数据完整有效，判定 CLEAR
- 输出状态结论及对应理由

## Constraints

- 状态只能取 CLEAR、SOFT_WARNING、HARD_FAIL 三者之一
- HARD_FAIL 表示存在硬约束违反，不可继续推进
- SOFT_WARNING 表示硬约束全部满足但存在软警告
- CLEAR 要求硬约束全部满足且数据完整有效

## Cautions

- 不得在约束检查未完成时提前给出状态
- 不得将软警告误判为 HARD_FAIL 而阻断流程
- 判定理由需与具体约束项对应，避免空泛结论

## Output Contract

- 标注为 CLEAR / SOFT_WARNING / HARD_FAIL 的状态结论及对应理由，作为需求可推进性的交付结论。

## Example Therapist Responses

### Example 1

- Client/Input: 硬约束全部满足，但存在若干软警告项。
- Therapist/Output: 状态：SOFT_WARNING。理由：硬约束全部满足，存在软警告项（列出具体警告）。
- Notes: 可继续推进但需关注警告项。

### Example 2

- Client/Input: 存在一项硬约束被违反。
- Therapist/Output: 状态：HARD_FAIL。理由：硬约束被违反（列出违反项），无法继续推进。
- Notes: 流程阻断。

## Triggers

- 已完成硬约束与软警告检查
- 需要给出需求是否可继续推进的结论
- 需求规范化流程进入可行性校验收尾阶段

## Examples

### Example 1

Input:

  硬约束全部满足，但存在若干软警告项。

Output:

  状态：SOFT_WARNING。理由：硬约束全部满足，存在软警告项（列出具体警告）。

Notes:

  可继续推进但需关注警告项。

### Example 2

Input:

  存在一项硬约束被违反。

Output:

  状态：HARD_FAIL。理由：硬约束被违反（列出违反项），无法继续推进。

Notes:

  流程阻断。
