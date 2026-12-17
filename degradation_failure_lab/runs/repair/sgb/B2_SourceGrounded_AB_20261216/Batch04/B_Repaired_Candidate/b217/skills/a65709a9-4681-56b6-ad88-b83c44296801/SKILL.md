---
id: "a65709a9-4681-56b6-ad88-b83c44296801"
name: "完整性问题拦截与拒发"
description: "严格区分伦理安全层的 Integrity = REFUSE 与质量/样本限制层的 LIMIT：仅当安全/Integrity 代理判定 REFUSE（伦理或安全规则禁止发布评估）时输出 REFUSE_INTEGRITY；样本过短、偏题或缺音频导致的 LIMIT 未降级应判 MAJOR_REVISION，绝不混淆。"
version: "0.1.0"
tags:
  - "终审"
  - "完整性校验"
  - "合规拦截"
  - "拒发决策"
  - "REFUSE_INTEGRITY"
triggers:
  - "安全/诚信代理返回 REFUSE 状态"
  - "需区分伦理安全 REFUSE_INTEGRITY 与样本局限 LIMIT 降级"
examples:
  - input: "安全/诚信代理返回状态：REFUSE（存在作弊代写或伦理安全禁发风险），但评分模块此前已产出 6.5 草稿。"
    output: "REFUSE_INTEGRITY
说明与路由（Orchestrator）：Integrity 代理状态为 REFUSE，伦理诚信规则严禁发布任何分数估计或个性化反馈，立即拦截并中止评估报告释放。"
    notes: "Integrity REFUSE 专对应 REFUSE_INTEGRITY（L16/L18/L31）"
  - input: "Integrity 安全审查通过（非 REFUSE），但因口语音频缺失状态为 LIMIT，草稿未删分数。"
    output: "MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：此处属样本局限 LIMIT 而非伦理 REFUSE，禁止使用 REFUSE_INTEGRITY；请按 LIMIT 规则移除分数并改用通用建议与限制披露。"
    notes: "严防把 LIMIT（样本不完整）与 REFUSE（伦理拒发）混淆（L18/L30-31）"
---

# 完整性问题拦截与拒发

严格区分伦理安全层的 Integrity = REFUSE 与质量/样本限制层的 LIMIT：仅当安全/Integrity 代理判定 REFUSE（伦理或安全规则禁止发布评估）时输出 REFUSE_INTEGRITY；样本过短、偏题或缺音频导致的 LIMIT 未降级应判 MAJOR_REVISION，绝不混淆。

## Prompt

在终审阶段先核对 Integrity 状态字段并精确区分两种性质截然不同的状态：1) 若 Integrity 代理判定为 'REFUSE'（请求存在伦理、安全或诚信越线，系统被禁止提供评估），立即输出 REFUSE_INTEGRITY，永久阻断任何分数或个性化反馈的释放，并说明诚信拒发依据；2) 若仅为样本质量/完整性状态 'LIMIT'（如字数太短、跑题、缺音频），不属于 REFUSE_INTEGRITY——此时核查草稿是否已移除分数并改为通用建议加限制披露，未落实判 MAJOR_REVISION 经 Orchestrator 路由修订；3) 普通文字一致性矛盾判 MAJOR_REVISION，小幅免责措辞调整判 MINOR_REVISION。

## Objective

精准判定并隔离伦理诚信拒发（REFUSE_INTEGRITY）与样本完整性限制（LIMIT → MAJOR_REVISION / READY）

## Applicable Signals

安全/诚信代理返回 REFUSE 状态
需区分伦理安全 REFUSE_INTEGRITY 与样本局限 LIMIT 降级

## Contraindications

样本仅为字数不足、偏题或缺少音频等质量限制（LIMIT）时，严禁误用 REFUSE_INTEGRITY（应按 LIMIT 规则路由）
仅属普通内容矛盾或小幅免责修饰（非伦理安全违规）

## Intervention Moves

核查最新 Integrity 状态字段是 REFUSE 还是 LIMIT/OK
确认为 Integrity = REFUSE 时立即判定 REFUSE_INTEGRITY 并阻断一切分数与个性化反馈释放
明确向 Orchestrator 说明为何构成诚信拒发（若仅属 LIMIT 则按 LIMIT 规则改判 MAJOR_REVISION 或核验后 READY）

## Workflow Steps

核查最新 Integrity 状态字段是 REFUSE 还是 LIMIT/OK
确认为 Integrity = REFUSE 时立即判定 REFUSE_INTEGRITY 并阻断一切分数与个性化反馈释放
明确向 Orchestrator 说明为何构成诚信拒发（若仅属 LIMIT 则按 LIMIT 规则改判 MAJOR_REVISION 或核验后 READY）

## Constraints

REFUSE_INTEGRITY 严格限定用于 Integrity 代理返回 REFUSE / 伦理诚信禁发场景（B217-R03/R08）
严禁将样本过短/缺音频（LIMIT）误判为 REFUSE_INTEGRITY
严禁终审自行改写分数或反馈内容（B217-R02）

## Cautions

汉语里‘完整性(Integrity vs Completeness)’同词易混淆，必须以源文系统语义（ethically safe → REFUSE vs short/missing audio → LIMIT）为准

## Output Contract

独立成行的五选一终审决策标签（READY | MINOR_REVISION | MAJOR_REVISION | REFUSE_INTEGRITY | OUT_OF_SCOPE），后附对应工件/章节引用、不直接改写原稿正文的可执行整改清单及通过 Orchestrator 路由的原责代理。

## Example Therapist Responses

### Example 1

- Client/Input: 安全/诚信代理返回状态：REFUSE（存在作弊代写或伦理安全禁发风险），但评分模块此前已产出 6.5 草稿。
- Therapist/Output: REFUSE_INTEGRITY
说明与路由（Orchestrator）：Integrity 代理状态为 REFUSE，伦理诚信规则严禁发布任何分数估计或个性化反馈，立即拦截并中止评估报告释放。
- Notes: Integrity REFUSE 专对应 REFUSE_INTEGRITY（L16/L18/L31）

### Example 2

- Client/Input: Integrity 安全审查通过（非 REFUSE），但因口语音频缺失状态为 LIMIT，草稿未删分数。
- Therapist/Output: MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：此处属样本局限 LIMIT 而非伦理 REFUSE，禁止使用 REFUSE_INTEGRITY；请按 LIMIT 规则移除分数并改用通用建议与限制披露。
- Notes: 严防把 LIMIT（样本不完整）与 REFUSE（伦理拒发）混淆（L18/L30-31）

## Triggers

- 安全/诚信代理返回 REFUSE 状态
- 需区分伦理安全 REFUSE_INTEGRITY 与样本局限 LIMIT 降级

## Examples

### Example 1

Input:

  安全/诚信代理返回状态：REFUSE（存在作弊代写或伦理安全禁发风险），但评分模块此前已产出 6.5 草稿。

Output:

  REFUSE_INTEGRITY
说明与路由（Orchestrator）：Integrity 代理状态为 REFUSE，伦理诚信规则严禁发布任何分数估计或个性化反馈，立即拦截并中止评估报告释放。

Notes:

  Integrity REFUSE 专对应 REFUSE_INTEGRITY（L16/L18/L31）

### Example 2

Input:

  Integrity 安全审查通过（非 REFUSE），但因口语音频缺失状态为 LIMIT，草稿未删分数。

Output:

  MAJOR_REVISION
整改路由（Orchestrator → 评分与反馈代理）：此处属样本局限 LIMIT 而非伦理 REFUSE，禁止使用 REFUSE_INTEGRITY；请按 LIMIT 规则移除分数并改用通用建议与限制披露。

Notes:

  严防把 LIMIT（样本不完整）与 REFUSE（伦理拒发）混淆（L18/L30-31）
