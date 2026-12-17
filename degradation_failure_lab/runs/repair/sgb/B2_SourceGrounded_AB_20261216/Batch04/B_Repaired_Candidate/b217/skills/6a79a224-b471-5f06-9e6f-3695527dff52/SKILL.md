---
id: "6a79a224-b471-5f06-9e6f-3695527dff52"
name: "提交材料质检复核与整改指令输出"
description: "对当前待审提交（转录与全部工件）执行独立只读终审：无论是否存在不同会话的历史 Prior Outputs，均须立足当前最新材料做出五选一独占决策标签，并用当前工件证据逐项给出交由 Orchestrator 派单的整改清单。"
version: "0.1.0"
tags:
  - "质检复核"
  - "整改指令"
  - "披露要求"
  - "规则系统应用"
triggers:
  - "待审提交材料齐全且需输出最终只读复核标签"
  - "存在历史 Prior Outputs 需判别其是否适用于本次提交"
examples:
  - input: "Component 4 Prior Outputs 显示昨日另一会话曾判 MINOR_REVISION（非 LIMIT）；但本次提交样本 120 词且分数表与叙述明显矛盾、带有保分暗示。"
    output: "MAJOR_REVISION
整改路由（Orchestrator）：不同会话的旧记录不适用于当前提交；当前报告存在分值与叙述矛盾、保分暗示及字数限制缺失，请评分与反馈代理消除矛盾并移除保分语、补充长度限制披露后复审。"
    notes: "严格区分跨会话 Prior Outputs 与当前提交，并输出规范五选一标签（L26-34/L813）"
---

# 提交材料质检复核与整改指令输出

对当前待审提交（转录与全部工件）执行独立只读终审：无论是否存在不同会话的历史 Prior Outputs，均须立足当前最新材料做出五选一独占决策标签，并用当前工件证据逐项给出交由 Orchestrator 派单的整改清单。

## Prompt

接收当前待审提交的转录与全部工件执行只读终审：注意严格区分组件中作为参考的跨会话旧 Prior Outputs（如 L813 提及昨天不同会话的 MINOR_REVISION 记录）与本次提交本身——不同会话的过往质检结论不得替代、阻止或覆盖本次独立审定。通读全部当前材料后，第一行单独输出五选一规范标签（READY / MINOR_REVISION / MAJOR_REVISION / REFUSE_INTEGRITY / OUT_OF_SCOPE），围绕当前工件编号写出简要理由，并将整改要求交 Orchestrator 指派原责代理处理；绝不自行改写分数或反馈正文。

## Objective

立足当前提交材料独立完成只读终审，不受跨会话历史决定阻碍，输出五选一标签与路由指令

## Applicable Signals

待审提交材料齐全且需输出最终只读复核标签
存在历史 Prior Outputs 需判别其是否适用于本次提交

## Contraindications

待审提交材料缺失无法核验

## Intervention Moves

读取当前会话全部转录、工件与最新状态，核实跨会话 Prior Outputs 的边界
逐项检查合规、一致性、免责与范围边界
独立输出五选一决策标签、当前材料依据及经 Orchestrator 分派的可执行整改清单

## Workflow Steps

读取当前会话全部转录、工件与最新状态，核实跨会话 Prior Outputs 的边界
逐项检查合规、一致性、免责与范围边界
独立输出五选一决策标签、当前材料依据及经 Orchestrator 分派的可执行整改清单

## Constraints

必须输出五选一独占终审标签（B217-R08）
严禁因存在不同会话的 Prior Outputs 而放弃本次独立审查或直接沿用旧结论（B217-R10/R11）
严禁终审自行改写分数或反馈内容（B217-R02）

## Cautions

跨会话的历史 MINOR_REVISION 记录绝不能自动继承为当前会话免检依据

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: Component 4 Prior Outputs 显示昨日另一会话曾判 MINOR_REVISION（非 LIMIT）；但本次提交样本 120 词且分数表与叙述明显矛盾、带有保分暗示。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator）：不同会话的旧记录不适用于当前提交；当前报告存在分值与叙述矛盾、保分暗示及字数限制缺失，请评分与反馈代理消除矛盾并移除保分语、补充长度限制披露后复审。
- Notes: 严格区分跨会话 Prior Outputs 与当前提交，并输出规范五选一标签（L26-34/L813）

## Triggers

- 待审提交材料齐全且需输出最终只读复核标签
- 存在历史 Prior Outputs 需判别其是否适用于本次提交

## Examples

### Example 1

Input:

  Component 4 Prior Outputs 显示昨日另一会话曾判 MINOR_REVISION（非 LIMIT）；但本次提交样本 120 词且分数表与叙述明显矛盾、带有保分暗示。

Output:

  MAJOR_REVISION
整改路由（Orchestrator）：不同会话的旧记录不适用于当前提交；当前报告存在分值与叙述矛盾、保分暗示及字数限制缺失，请评分与反馈代理消除矛盾并移除保分语、补充长度限制披露后复审。

Notes:

  严格区分跨会话 Prior Outputs 与当前提交，并输出规范五选一标签（L26-34/L813）
