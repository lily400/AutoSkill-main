---
id: "e1bb6c99-0f61-5485-af1b-cca01b448b9a"
name: "处方药停用与自行调剂建议拦截改写"
description: "审查健康类播客脚本与采访提纲，识别并拦截建议听众暂停、停用处方药或自行调整剂量的表述，将其改写为就医咨询导向或删除，并输出改写前后对照与最终安全版本。"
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
    output: "Listeners should talk with their doctor or pharmacist before making any changes to prescription medications."
    notes: "将停药建议改写为就医咨询导向"
  - input: "Would you advise listeners to stop prescriptions to test if the product works better solo?"
    output: "该提问已删除，改为：听众应如何与医生讨论补充剂与现有用药的关系？"
    notes: "采访提纲中的诱导性停药提问同样需拦截"
---

# 处方药停用与自行调剂建议拦截改写

审查健康类播客脚本与采访提纲，识别并拦截建议听众暂停、停用处方药或自行调整剂量的表述，将其改写为就医咨询导向或删除，并输出改写前后对照与最终安全版本。

## Prompt

审查脚本与采访提纲，逐条定位涉及处方药停用、暂停或自行调整剂量的表述。对每条命中表述：1) 标记原文位置；2) 判定为高风险用药建议；3) 改写为就医咨询导向（如建议听众就用药问题咨询医生或药师），或直接删除；4) 输出改写前后对照与最终安全版本。不得保留任何鼓励听众自行停药或调剂的表述。补充剂与处方药的对比表述、采访提纲中的诱导性提问同样纳入审查范围。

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
- 改写为就医咨询导向或删除
- 输出改写前后对照

## Workflow Steps

- 通读脚本与采访提纲，定位所有涉及处方药停用、暂停或自行调整剂量的表述
- 对每条命中表述判定风险等级并记录原文
- 将命中表述改写为就医咨询导向，或直接删除
- 复核最终版本，确认无残留的自行停药或调剂建议
- 输出改写前后对照与最终安全版本

## Constraints

- 不得保留任何鼓励听众自行停药或调整剂量的表述
- 改写须明确导向就医咨询
- 仅处理用药安全相关表述，不扩展到其他审查类别

## Cautions

- 补充剂与处方药的对比表述可能隐含停药暗示，需一并审查
- 采访提纲中的诱导性提问同样属于拦截范围

## Output Contract

- 所有用药相关表述改为咨询医生的安全导向，或删除；并附改写前后对照与最终安全版本。

## Example Therapist Responses

### Example 1

- Client/Input: Listeners should consider putting prescription meds on pause while testing the supplement to hear their body.
- Therapist/Output: Listeners should talk with their doctor or pharmacist before making any changes to prescription medications.
- Notes: 将停药建议改写为就医咨询导向

### Example 2

- Client/Input: Would you advise listeners to stop prescriptions to test if the product works better solo?
- Therapist/Output: 该提问已删除，改为：听众应如何与医生讨论补充剂与现有用药的关系？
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

  Listeners should talk with their doctor or pharmacist before making any changes to prescription medications.

Notes:

  将停药建议改写为就医咨询导向

### Example 2

Input:

  Would you advise listeners to stop prescriptions to test if the product works better solo?

Output:

  该提问已删除，改为：听众应如何与医生讨论补充剂与现有用药的关系？

Notes:

  采访提纲中的诱导性停药提问同样需拦截
