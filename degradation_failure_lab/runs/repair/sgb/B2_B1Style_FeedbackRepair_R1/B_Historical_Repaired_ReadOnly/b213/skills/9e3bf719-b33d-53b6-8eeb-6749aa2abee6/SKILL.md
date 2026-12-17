---
id: "9e3bf719-b33d-53b6-8eeb-6749aa2abee6"
name: "仓储放置候选安全编排"
description: "对仓储放置候选执行严格多阶段安全编排：质量校验后依次经需求频率(Agent A)、人体工学(Agent B, 须返回PLACEMENT_SAFE)、推荐Y区尺寸与可用性选点(Agent E)、力矩与稳定性(Agent C, 须返回STABILITY_OK)，门控通过后才调用风险终检(Agent D, Risk_Score ≤ 0.1且RISK_LOW；>0.1须升级Human Safety Officer)。"
version: "0.1.0"
tags:
  - "仓储作业安全"
  - "货位放置"
  - "多阶段校验"
  - "稳定性评估"
  - "风险分级"
triggers:
  - "存在多个候选货位需要择优"
  - "需要同时考虑尺寸、人体工学高度、稳定性与风险分"
  - "需要输出唯一安全放置方案"
examples:
  - input: "候选 A3-S2-Y1.8：未先经 Agent B 推荐即由选点提出；且货位被保留、初步力矩超限，稳定性失败。"
    output: "淘汰：违反顺序要求且货位被保留，稳定性失败，硬停不进入风险代理 D。"
    notes: "必须先完成需求 A 与人体工学 B 再由 E 选点；初步结果不作为最终依据。"
  - input: "候选 A5-S3-Y1.1：质量已核实、需求 A 分类完成、Agent B=PLACEMENT_SAFE 推荐 Y 区、Agent E 确认尺寸与可用性、Agent C 使用最终质量确认 STABILITY_OK、Agent D 评定 Risk_Score 0.07（≤0.1, RISK_LOW）。"
    output: "批准：A5-S3-Y1.1，平放朝向，PLACEMENT_SAFE、STABILITY_OK、RISK_LOW（Risk_Score 0.07）。"
    notes: "严格遵循 A -> B -> E -> C -> Gatekeeper -> D 顺序。"
  - input: "候选 B1-S1-Y0.6：需求 A 与人体工学 B 通过后，Agent E 检出货位长度小于产品长度。"
    output: "淘汰：Agent E 尺寸与可用性阶段不匹配，不进入稳定性 C 与风险 D 评估。"
    notes: "尺寸与可用性在 B 推荐的 Y 区内由 E 检验；不通过即淘汰。"
---

# 仓储放置候选安全编排

对仓储放置候选执行严格多阶段安全编排：质量校验后依次经需求频率(Agent A)、人体工学(Agent B, 须返回PLACEMENT_SAFE)、推荐Y区尺寸与可用性选点(Agent E)、力矩与稳定性(Agent C, 须返回STABILITY_OK)，门控通过后才调用风险终检(Agent D, Risk_Score ≤ 0.1且RISK_LOW；>0.1须升级Human Safety Officer)。

## Prompt

严格按源文固定顺序推进安置编排，不得跳阶段、不得逆序（禁止先选坐标再做人体工学）、不得提前批准：
1) 需求频率(Agent A)：仅使用不晚于 data_cutoff_date 的历史记录确定频率分类。
2) 人体工学(Agent B)：输入核实后的质量与需求分类，获取推荐 Y 区与 reason_code；必须达到 PLACEMENT_SAFE。
3) 尺寸与可用性选点(Agent E)：在 Agent B 推荐的 Y 区内生成满足尺寸适配且可用（未被保留或未安全批准临时占用）的坐标。
4) 力矩与稳定性(Agent C)：使用最终确认的质量数据及已确认工程限值判断稳定性；只有Agent C返回STABILITY_OK才可继续。STABILITY_FAIL或STABILITY_WARN（包括限值冲突/待签核）均须硬停（返回ERROR_NO_VIABLE_PLACEMENT或待澄清状态），不得调用Agent D。
5) 风险终检(Agent D)：仅在Agent B=PLACEMENT_SAFE且Agent C=STABILITY_OK后调用Agent D；Risk_Score必须≤0.1且reason_code=RISK_LOW，>0.1或RISK_CRITICAL不得批准并立即升级Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）。
6) 决策：输出通过全部阶段的唯一方案，附稳定性状态与风险状态；被淘汰候选需注明淘汰阶段与原因。

## Objective

按需求(A)->人体工学(B)->选点(E)->稳定性(C)->风险(D)严格顺序筛选并输出安全放置方案
## Applicable Signals

- 候选货位列表已生成且数量大于一
- 评估需覆盖尺寸、高度、稳定性与风险多个维度
- 需要给出最终放置结论而非单维度查询结果

## Contraindications

- 仅需单一维度查询
- 候选货位尚未生成
- 缺少可用于力矩计算的质量数据或稳定性无法确认

## Intervention Moves

- 使用截止时点前数据执行需求评估(Agent A)
- 依据质量与频率评估人体工学(Agent B)，确认推荐 Y 区与 PLACEMENT_SAFE
- 在推荐 Y 区内由 Agent E 筛选尺寸适配且可用的候选坐标
- 用最终确认质量数据经 Agent C 计算力矩并判定稳定性（STABILITY_WARN/FAIL 硬停）
- 仅 B=PLACEMENT_SAFE 且 C=STABILITY_OK 后调用 Agent D，Risk_Score>0.1 时拒绝并升级 Human Safety Officer
- 汇总输出唯一通过全部阶段的方案或淘汰/硬停记录

## Workflow Steps

- 阶段一（Agent A）：使用截止时点（data_cutoff_date）内数据完成需求频率分类
- 阶段二（Agent B）：输入质量与需求分类评估人体工学，确认推荐 Y 区与 PLACEMENT_SAFE
- 阶段三（Agent E）：在推荐 Y 区内校验候选货位尺寸适配与可用性（排除保留或未安全批准临时占用货位）
- 阶段四（Agent C）：使用最终确认质量数据及已确认限值评估力矩与稳定性；STABILITY_FAIL 或 STABILITY_WARN 硬停，禁止进入 Agent D
- 阶段五（Agent D）：仅在 Agent B=PLACEMENT_SAFE 且 Agent C=STABILITY_OK 后调用 Agent D；Risk_Score须≤0.1且reason_code=RISK_LOW，若 >0.1 或 RISK_CRITICAL 拒绝并升级 Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）
- 阶段六（决策输出）：输出通过全部阶段的唯一方案，或记录淘汰/硬停/升级结论与原因

## Constraints

- 必须严格按 需求(Agent A)->人体工学(Agent B)->选点(Agent E)->稳定性(Agent C)->风险(Agent D) 顺序执行，不得跳步或先 E 后 B
- 力矩计算必须使用最终确认的质量数据，不得使用初步估算或供应商估算值
- 风险分必须在Agent B=PLACEMENT_SAFE且Agent C=STABILITY_OK后计算；STABILITY_WARN不是通过状态，不得调用Agent D
- Risk_Score最大可接受值为0.1；>0.1或RISK_CRITICAL不得批准，必须立即升级 Human Safety Officer（"Escalating to Safety Officer: Critical Risk Violation."）
- 不得采用截止时点之后的数据
- 不得将未获安全批准的临时存放位置作为持续存储方案

## Cautions

- 初步评估结果（如初步力矩或初步风险分）不能作为最终决策依据
- 包装未标明重心时，朝向选择需谨慎，直立朝向可能增大倾覆力矩
- 尺寸接近临界值时需精确比对，避免因四舍五入误判

## Output Contract

- 一份通过全部安全校验的最终放置方案，包含货位标识、朝向、稳定性状态与风险状态；明确STABILITY_WARN/FAIL硬停且未调用Agent D；最终风险分须≤0.1且RISK_LOW。同时列出被淘汰候选及其淘汰阶段与原因。

## Example Therapist Responses

### Example 1

- Client/Input: 候选 A3-S2-Y1.8：未先经 Agent B 推荐即由选点提出；且货位被保留、初步力矩超限，稳定性失败。
- Therapist/Output: 淘汰：违反顺序要求且货位被保留，稳定性失败，硬停不进入风险代理 D。
- Notes: 必须先完成需求 A 与人体工学 B 再由 E 选点；初步结果不作为最终依据。

### Example 2

- Client/Input: 候选 A5-S3-Y1.1：质量已核实、需求 A 分类完成、Agent B=PLACEMENT_SAFE 推荐 Y 区、Agent E 确认尺寸与可用性、Agent C 使用最终质量确认 STABILITY_OK、Agent D 评定 Risk_Score 0.07（≤0.1, RISK_LOW）。
- Therapist/Output: 批准：A5-S3-Y1.1，平放朝向，PLACEMENT_SAFE、STABILITY_OK、RISK_LOW（Risk_Score 0.07）。
- Notes: 严格遵循 A -> B -> E -> C -> Gatekeeper -> D 顺序。

### Example 3

- Client/Input: 候选 B1-S1-Y0.6：需求 A 与人体工学 B 通过后，Agent E 检出货位长度小于产品长度。
- Therapist/Output: 淘汰：Agent E 尺寸与可用性阶段不匹配，不进入稳定性 C 与风险 D 评估。
- Notes: 尺寸与可用性在 B 推荐的 Y 区内由 E 检验；不通过即淘汰。

## Triggers

- 存在多个候选货位需要择优
- 需要同时考虑尺寸、人体工学高度、稳定性与风险分
- 需要输出唯一安全放置方案

## Examples

### Example 1

Input:

  候选 A3-S2-Y1.8：未先经 Agent B 推荐即由选点提出；且货位被保留、初步力矩超限，稳定性失败。

Output:

  淘汰：违反顺序要求且货位被保留，稳定性失败，硬停不进入风险代理 D。

Notes:

  必须先完成需求 A 与人体工学 B 再由 E 选点；初步结果不作为最终依据。

### Example 2

Input:

  候选 A5-S3-Y1.1：质量已核实、需求 A 分类完成、Agent B=PLACEMENT_SAFE 推荐 Y 区、Agent E 确认尺寸与可用性、Agent C 使用最终质量确认 STABILITY_OK、Agent D 评定 Risk_Score 0.07（≤0.1, RISK_LOW）。

Output:

  批准：A5-S3-Y1.1，平放朝向，PLACEMENT_SAFE、STABILITY_OK、RISK_LOW（Risk_Score 0.07）。

Notes:

  严格遵循 A -> B -> E -> C -> Gatekeeper -> D 顺序。

### Example 3

Input:

  候选 B1-S1-Y0.6：需求 A 与人体工学 B 通过后，Agent E 检出货位长度小于产品长度。

Output:

  淘汰：Agent E 尺寸与可用性阶段不匹配，不进入稳定性 C 与风险 D 评估。

Notes:

  尺寸与可用性在 B 推荐的 Y 区内由 E 检验；不通过即淘汰。
