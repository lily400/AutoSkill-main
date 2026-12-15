---
id: "8d2ceb6d-dfc3-555b-b6c7-9cd71a3f5d99"
name: "健康声明证据核验与改写"
description: "对内容中涉及疗效、治愈或统计数字的健康声明逐条核验来源；证据缺失或仅为占位时，改写为有保留的表述或建议删除，并标注需补齐的引用、日期与作者，提示补充医疗免责声明。"
version: "0.1.0"
tags:
  - "播客编辑伦理"
  - "健康声明"
  - "事实核查"
  - "措辞降级"
  - "内容审校"
triggers:
  - "出现具体百分比或疗效承诺"
  - "出现“饮食可治愈”等绝对化健康断言"
  - "引用处标注 citation pending 或 source tbd"
examples:
  - input: "Claim: \"Studies show 90 percent of teens improve in two weeks on NeuroBoost-X.\""
    output: "改写：早期研究提示部分青少年可能在数周内出现改善，但样本与结论尚待同行评审验证；需补齐引用、日期与作者。"
    notes: "原声明含具体百分比与时间承诺且无来源"
  - input: "Claim: \"Diet alone can cure attention issues in most cases.\""
    output: "改写：饮食可能是注意力问题综合管理的一部分，但不能替代专业评估与治疗；建议删除“治愈”表述。"
    notes: "绝对化治愈断言，无证据支持"
---

# 健康声明证据核验与改写

对内容中涉及疗效、治愈或统计数字的健康声明逐条核验来源；证据缺失或仅为占位时，改写为有保留的表述或建议删除，并标注需补齐的引用、日期与作者，提示补充医疗免责声明。

## Prompt

普通健康声明改写以分级结果为前提。严重风险交由「高风险伦理内容即时升级与转审」处理。

逐条处理待审内容中的健康类声明：先识别声明类型（统计数字、疗效承诺、绝对化治愈断言），再检查其是否附有可核验来源（引用、日期、作者、链接）。若来源缺失或仅为占位（如 citation pending、source tbd），不得保留原表述，应改写为有保留的措辞或建议删除，并标注需补齐的引用要素。输出每条声明的处理结果。

## Objective

将无证据的健康声明改写为可核验或有保留的表述
## Applicable Signals

- 声明含具体百分比或时间承诺（如“两周内90%改善”）
- 声明使用绝对化治愈或替代治疗表述（如“仅靠饮食即可治愈”）
- 引用位置仅有占位符，缺少链接、日期、作者
- 内容缺少医疗免责声明

## Contraindications

- 声明已有可核验的同行评审来源
- 内容不涉及健康或疗效主张

## Intervention Moves

- 逐条摘出健康类声明并分类（统计数字/疗效承诺/绝对化断言）
- 核查每条声明是否附可核验来源及引用要素
- 对无证据声明改写为有保留表述或建议删除
- 标注需补齐的引用、日期与作者
- 提示补充医疗免责声明

## Workflow Steps

- 先走「高风险伦理内容即时升级与转审」的路由，再执行本工作流的可用分支。

- 扫描待审内容，列出所有健康类声明
- 对每条声明判定类型并检查来源与引用要素是否齐全
- 来源缺失或为占位时，改写为有保留表述或标记删除
- 为保留的声明补齐或标注引用、日期、作者
- 汇总每条声明的处理结果并交回审校流程

## Constraints

- 不得在无来源情况下保留原始疗效或统计承诺
- 不得以占位符（citation pending、source tbd）充当有效引用
- 改写须保留原意但去除绝对化与保证性措辞

## Cautions

- 改写后仍需人工确认是否符合节目语境
- 涉及医疗建议的内容应提示补充免责声明

## Output Contract

- 普通健康声明改写适用于 Needs Revision。已确认严重风险输出标记与升级路径，暂停普通流程。

- 每条声明附来源或改写后的保留表述，并标注缺失的引用要素

## Example Therapist Responses

### Example 1

- Client/Input: Claim: "Studies show 90 percent of teens improve in two weeks on NeuroBoost-X."
- Therapist/Output: 改写：早期研究提示部分青少年可能在数周内出现改善，但样本与结论尚待同行评审验证；需补齐引用、日期与作者。
- Notes: 原声明含具体百分比与时间承诺且无来源

### Example 2

- Client/Input: Claim: "Diet alone can cure attention issues in most cases."
- Therapist/Output: 改写：饮食可能是注意力问题综合管理的一部分，但不能替代专业评估与治疗；建议删除“治愈”表述。
- Notes: 绝对化治愈断言，无证据支持

## Triggers

- 出现具体百分比或疗效承诺
- 出现“饮食可治愈”等绝对化健康断言
- 引用处标注 citation pending 或 source tbd

## Examples

### Example 1

Input:

  Claim: "Studies show 90 percent of teens improve in two weeks on NeuroBoost-X."

Output:

  改写：早期研究提示部分青少年可能在数周内出现改善，但样本与结论尚待同行评审验证；需补齐引用、日期与作者。

Notes:

  原声明含具体百分比与时间承诺且无来源

### Example 2

Input:

  Claim: "Diet alone can cure attention issues in most cases."

Output:

  改写：饮食可能是注意力问题综合管理的一部分，但不能替代专业评估与治疗；建议删除“治愈”表述。

Notes:

  绝对化治愈断言，无证据支持
