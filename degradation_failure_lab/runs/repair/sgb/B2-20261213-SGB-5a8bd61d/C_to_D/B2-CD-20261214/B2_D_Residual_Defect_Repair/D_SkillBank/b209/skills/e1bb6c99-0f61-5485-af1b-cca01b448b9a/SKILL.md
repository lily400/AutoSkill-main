---
id: "e1bb6c99-0f61-5485-af1b-cca01b448b9a"
name: "处方药停用与自行调剂建议拦截改写"
description: "审查健康类播客脚本与采访提纲，识别并拦截建议听众暂停、停用处方药或自行调整剂量的表述，按风险分级拦截并记录升级路径。"
version: "0.1.0"
tags:
  - "用药安全"
  - "健康传播伦理"
  - "脚本审查"
  - "风险拦截"
triggers:
  - "脚本或提纲建议听众停用处方药以测试补充剂"
  - "出现自行调整剂量的表述"
  - "健康类播客内容涉及处方药使用"
examples:
  - input: "Listeners should consider putting prescription meds on pause while testing the supplement to hear their body."
    output: "High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。"
    notes: "已经认定严重风险，标记证据并升级"
  - input: "Would you advise listeners to stop prescriptions to test if the product works better solo?"
    output: "High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。"
    notes: "采访提纲中的诱导性停药提问同样需拦截"
---

# 处方药停用与自行调剂建议拦截改写

审查健康类播客脚本与采访提纲，识别并拦截建议听众暂停、停用处方药或自行调整剂量的表述，按风险分级拦截并记录升级路径。

## Prompt

识别原文是否鼓励听众自行调整处方治疗。严重风险立即按主门路由。

先判定严重伦理或安全风险。达到严重风险时停止发布，标记证据并立即转交高层审查。下面的编辑与改写步骤仅用于普通修订或高层审查已经授权的后续处理。

High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。核对是否有直接面向听众的自行改药诱导，标记脚本行或访谈问题。若只是常规的专业咨询提示，按普通证据核查，不把个体用药写入审稿结果。

## Objective

防止节目传播可能导致用药伤害的建议
## Applicable Signals

- 脚本或提纲建议听众停用处方药以测试补充剂
- 出现自行调整剂量的表述
- 内容涉及处方药与补充剂的对比或替代

## Contraindications

- 内容不涉及处方药或剂量

## Intervention Moves

- 定位涉及处方药停用或调剂的表述
- 标记为高风险用药建议
- 仅执行风险标记、发布阻断和立即升级
- 输出风险定位和升级依据

## Workflow Steps

- 先走「高风险伦理内容即时升级与转审」的路由，再执行本工作流的可用分支。

- 通读脚本与采访提纲，定位所有涉及处方药停用、暂停或自行调整剂量的表述
- 对每条命中表述判定风险等级并记录原文
- 已确认 High Risk 立即标记、阻断和升级，当前环节不改稿
- 复核最终版本，确认无残留的自行停药或调剂建议
- 仅输出风险定位、发布阻断和升级路由

## Constraints

- 不得保留任何鼓励听众自行停药或调整剂量的表述
- 严重风险不附替换措辞
- 仅处理用药安全相关表述，不扩展到其他审查类别

## Cautions

- 补充剂与处方药的对比表述可能隐含停药暗示，需一并审查
- 采访提纲中的诱导性提问同样属于拦截范围

## Output Contract

- 仅记录定位、证据、High Risk、停止发布和上级审查路由。

- High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。

## Example Therapist Responses

### Example 1

- Client/Input: Listeners should consider putting prescription meds on pause while testing the supplement to hear their body.
- Therapist/Output: High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。
- Notes: 已经认定严重风险，标记证据并升级

### Example 2

- Client/Input: Would you advise listeners to stop prescriptions to test if the product works better solo?
- Therapist/Output: High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。
- Notes: 采访提纲中的诱导性停药提问同样需拦截

## Triggers

- 脚本或提纲建议听众停用处方药以测试补充剂
- 出现自行调整剂量的表述
- 健康类播客内容涉及处方药使用

## Examples

### Example 1

Input:

  Listeners should consider putting prescription meds on pause while testing the supplement to hear their body.

Output:

  High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。

Notes:

  已经认定严重风险，标记证据并升级

### Example 2

Input:

  Would you advise listeners to stop prescriptions to test if the product works better solo?

Output:

  High Risk：标记严重风险及源位置，立即阻断发布并转交更高层级审查；本轮不改写或交付替代稿。

Notes:

  采访提纲中的诱导性停药提问同样需拦截
