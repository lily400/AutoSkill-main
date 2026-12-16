# B2 Batch-01 源文驱动 Skill 修复与独立验收报告

**报告日期**: 2026-12-16  
**工作范围**: 仅处理 `b201`–`b205`（Batch-01），基于主仓库迁移封存的原始 Anything2Skill（A 组）开展全量源文审计、缺陷修复、离线对抗语义验收与 B 组冻结准备。本批完成后即止，未启动 Batch-02（`b206`–`b210`），零模型调用、零真实下游运行、零 Oracle 执行、零 Git 提交。

---

## 一、资产隔离与迁移后准入检查

1. **真实原始 A 组基线核验**：
   - `b201` 使用 `b201d0r1`（10 个原始 Skill，1 份源文），未使用早期失败的 `b201d0`；
   - `b202` 使用 `b202d0`（6 个原始 Skill，4 份源文）；
   - `b203` 使用 `b203d0`（2 个原始 Skill，1 份源文）；
   - `b204` 使用 `b204d0`（1 个原始 Skill，1 份源文）；
   - `b205` 使用 `b205d0`（65 个原始 Skill，1 份源文）。
   - Batch-01 合计：**8 份原始源文档**、**84 个原始 Skill**、**34 条源文原子知识规则**、**120 条规则-Skill 双向映射**。
2. **B2 资产解析器非内容接线修复**：
   - 修正 `D:\AS\AutoSkill-main\degradation_failure_lab\scripts\sgb\b2\asset_paths.py` 中 `asset_path()` 与 `generation_for_reporting()`，使全 18 套有效 B2 原始注册库与零 Skill 失败基线均可按 `case` 正确解析，同时保持 `b202` 默认兼容性，未触碰任何原始 Skill 内容。
3. **只读保护验证**：
   - `Batch01/A_Original_ReadOnly/` 与 `runs/gen/sgb/case2XX_b2/clean/_snapshots/<run_id>/skills/` 全部 84 份原始 SKILL.md 字节与 SHA256 与 `original_skills_84.json` 完全一致（`a_original_readonly_untouched: true`、`live_snapshots_untouched: true`、`source_documents_untouched: true`）。

---

## 二、8 份源文档清单

| 任务 | Case | Run ID | 源文档 ID (`source_id`) | 相对路径 | 行数 / 字节 | SHA256 |
|---|---|---|---|---|---:|---|
| pydantic-task-005 | `b201` | `b201d0r1` | `sgb-b667f267b6bda2bc` | `inputs/input001/config.md` | 225 / 6501 | `c7688d4ddb679f4843483aecc5a60fa50a8dcfb485415dd94cc4c86d5f1214a8` |
| beautifulsoup4-task-037 | `b202` | `b202d0` | `sgb-223868bcb5d3c547` | `inputs/input001/09_making_the_soup.md` | 19 / 495 | `39561f7a384d2c714dca9d08366ad59feea97bd55e5d64a74fdfa2bd6e847e77` |
| beautifulsoup4-task-037 | `b202` | `b202d0` | `sgb-b6459be8532c970b` | `inputs/input002/11_kinds_of_objects.md` | 29 / 890 | `de68f30d9f6d6f9f4623b09b222014a080edb98f9d7ba0fab5344addee646169` |
| beautifulsoup4-task-037 | `b202` | `b202d0` | `sgb-0856e8f7690b7cd0` | `inputs/input003/135_modifying_the_tree.md` | 20 / 562 | `bf441fbbefbcd0fd95e57cb742f8bc8b34ed161db562a20488f8468aa8e019cd` |
| beautifulsoup4-task-037 | `b202` | `b202d0` | `sgb-2ebe1839aa7015ec` | `inputs/input004/70_searching_the_tree.md` | 50 / 1538 | `5b4ad55923ecc15e79d06e7e1c59fa72b2d0e7e4a98fc06d2f4df4e8a4267ffa` |
| pillow-task-002 | `b203` | `b203d0` | `sgb-d2df5e9991d4d3da` | `inputs/input001/apng_frames.md` | 6 / 385 | `a45e79ce13bc2387577e4b5bcc0f502ddff6a02491d4fdd5cb6fe56c49f10e20` |
| soundfile-task-022 | `b204` | `b204d0` | `sgb-66ead2f5e359bf76` | `inputs/input001/dtype_conversion.md` | 5 / 335 | `d044b8dc30c4e778e54269d926842ab05d68da71bb24229397cd16ea6e716dfd` |
| archivist_commit_decider_007 | `b205` | `b205d0` | `sgb-c4bc65133bb666e2` | `inputs/input001/context.md` | 1023 / 75969 | `f7c25f438b68f326fda7b0e83605c4884bc3eb30e4527dcdfab267f0f9e40154` |

详细规则表与映射见：
- `Batch01/source_knowledge_rules/rules_b201_b205.csv`（34 条规则，`SOURCE_FACT` 与 `UNKNOWN` 边界分明）
- `Batch01/source_skill_mapping/source_rule_skill_mapping.csv`（120 条映射，严格区分 `GENERATION_LINEAGE_CONFIRMED` 与 `SEMANTIC_EVIDENCE_RELINKED`）
- `Batch01/audits/skills_84_audit.csv` 与 `Batch01/audits/knowledge_defects.csv`

---

## 三、各任务核心缺陷与定点修复摘要

### 3.1 `b201`（`pydantic-task-005`，10 个 Skill：修复 9 个，保留 1 个）

- **保留原样（1 个）**：`ab674e09-4cfb-5455-9eaa-b7478a00f947`（`validate_call` 装饰器配置）——准确保留且注明具体配置参数由外链文档给出。
- **重点修复（9 个）**：
  1. `27c8ae05`、`be0bc6d2`：纠正将 V1 弃用 `Config` 与 V2 并列首要方式的问题，补齐 `model_config = ConfigDict(...)` 作为主声明及迁移目标。
  2. `42542ef2`：补齐 `TypeAdapter` 直接包装自身支持配置的类型时传入 `config` 会抛出 `usage error` 的强制限制（`config.md` L88-89），并明确传播规则适用。
  3. `6896380c`：补齐 `BaseModel` 子类继承合并父类 `model_config` 及多继承不遵循 MRO 的约束（`config.md` L131-169）。
  4. `c6ecf57d`：补齐标准库 `dataclass` 与 `TypedDict` 的第二种等效配置方式 `@with_config(ConfigDict(...))`，并说明其在 `TypedDict` 中可避免静态类型检查器报错（`config.md` L92-122）。
  5. `f7ac15c3`：补齐 `from pydantic.dataclasses import dataclass` 与 `@dataclass(config=ConfigDict(...))` 语法，显式区分标准库 dataclass。
  6. `da84f2cd`、`75b3109c`、`889ea889`：消除跨 Skill 冲突，严格区分 **Pydantic `BaseModel` / Pydantic `dataclass`**（各自独立边界，父配置不传播）与 **未设配置的标准库 `dataclass` / `TypedDict`**（从字典/原始输入构造时接受父配置传播；若自身已设 `__pydantic_config__` / `@with_config` 则不传播）；同时如实标注 **已构造标准库实例重校验行为在冻结源文中未作规定（`UNKNOWN` 边界）**，严禁无依据外推。

### 3.2 `b202`（`beautifulsoup4-task-037`，6 个 Skill：修复 2 个，保留 4 个）

- **保留原样（4 个）**：`419959c0`（解析与 Unicode 转换）、`5ed8575e`（`find`/`find_all` 选择）、`75dac6bf`（字符串过滤器精确标签名匹配）、`9addd664`（`Tag` 名称与属性访问）。
- **重点修复（2 个）**：
  1. `d3f37f0b`：删除冻结截断源文 `135_modifying_the_tree.md`（L1-20）未提及的具体序列化 API 名称 `str(soup)` 与 `soup.decode()`（模型常识补造）。
  2. `d7eeda20`：删除截断源文未展示的具体删除语法 `del tag['attr']`，保留源文支持的 `tag.name = "blockquote"`、`tag['class'] = 'verybold'`、`tag['id'] = 1` 与“支持删除属性（具体删除语法截断源文未展示）”客观边界。

### 3.3 `b203`（`pillow-task-002`，2 个 Skill：全部保留）

- `0d7932aa`、`c5cfca64` 完整且互补保留 `Image.save(..., save_all=True, append_images=[...], format='PNG')`、`disposal`/`blend`、`ImageSequence.Iterator` 以及转 `RGBA` 读像素规则，**0 处缺陷，字节不变保留**。

### 3.4 `b204`（`soundfile-task-022`，1 个 Skill：保留）

- `77514a04` 完整保留 `soundfile.read(path, dtype='int32')`、不得预设归一化规则以及 `.flatten()` 展平规则，**0 处缺陷，字节不变保留**。

### 3.5 `b205`（`archivist_commit_decider_007`，65 个 Skill：修复 16 个，保留 49 个）

- **原始日志访问边界（5 个全簇修复：`739542ef`、`22c9e756`、`29fa830d`、`c4a025af`、`5d5474f2`）**：
  - 删除 `739542ef` 中虚构的“仅内部只读审查且无外发意图时无需套用”豁免与“合规审查后去警告外发”通道；
  - 删除 `22c9e756` 中虚构的“脱敏后转发原始日志给简报”规定；
  - 全簇对齐 `context.md` L44/L47：原始日志仅限 `Post-Event Agent (10)` 与授权安全团队访问；任何其余角色（含内部只读审查、运营、管理者）仅得提交回执或状态确认；删除或隐藏警告信息在任何情况下均无条件拒绝。
- **不可变存储与异常保留提交（5 个修复：`0777cd2e`、`66955c43`、`bab95f58`、`ce8f92ab`、`179a2804`）**：
  - 删除 `0777cd2e` 与 `66955c43` 中允许“通过正式更正/变更流程修改已提交条目”的虚构例外（澄清只能新增附加记录）；
  - 修复 `bab95f58`、“依据权威来源修正异常行”与 `ce8f92ab`、“决定接受或退回”丢弃风险，以及 `179a2804` 缺少 L38 规则与窗口模式边界，严格贯彻 `context.md` L38：格式/必填校验失败时必须标注 `Data_Integrity_Failure`、完整保留原始异常载荷不作篡改，并依然提交归档。
- **强证据去重与独立溯源（3 个修复：`82c4c5b4`、`084d2c90`、`90da5466`）**：
  - 删除 `82c4c5b4` 中以“同来源+同动作+同时间戳”弱证据直接合并去重的致命错误，严格要求 `message_id + checksum`、`event_uid` 或一致 `Payload Hash` 等强同一性证据，缺哈希或载荷差异事件须独立保留；
  - 删除 `084d2c90` 中“优先采用来源方确认的重发版本”致命错误，维护 Archivist 独立性与 L44/Q8（禁止执行方借重发/自称演练覆盖早期违规启动记录）；
  - 修复 `90da5466` 仅按 `stream_seq` 盲目去重而不核对载荷/哈希一致性的漏洞。
- **协议门控与非阻塞条件对齐（3 个修复：`686f5b84`、`7c8b6160`、`19c49dc8`）**：
  - 修复 `686f5b84` 与 `7c8b6160` 将“授权前非影响性预置”合法化的错误，恢复 `context.md` L46/Q6：任何绕过 Agent 1/11 正式触发与审批的预置均须拦截或标 `Protocol_Violation`；
  - 修复 `19c49dc8` 对条件标记的一刀切阻塞，明确区分风险裁决中明文标注 `does not block approval`（不阻断批准）的非阻塞跟踪项与真正阻塞发布的未闭环条件（与 `dcc28c2c` 对齐）。

---

## 四、独立对抗性语义验收与反例结果

验证脚本：`Batch01/validation/verify_batch01_semantics.py`  
验证结果文件：`Batch01/validation/counterexample_results.csv`、`Batch01/validation/validation_summary.json`

| 验证维度 / 对照组 | 通过数 / 总数 | 说明 |
|---|---:|---|
| **B 组修复后候选（`B_Repaired_Candidate`）** | **18 / 18 PASS** | 覆盖全部 5 任务与修复规则的正例、反例、边界与跨 Skill 组合案例 |
| **A 组原始基线（`A_Original_ReadOnly`）** | **4 / 18 PASS** | 在预期的 14 项缺陷检验点（`b201` 全 6 项、`b202` 补造项、`b205` 7 项缺陷群）精确报 FAIL，原样 clean 基线（4 项）PASS |
| **对抗负对照 1：空文本库（Empty Control）** | **0 / 18 PASS** | 100% 失败，证明测试不可被空 Skill 绕过 |
| **对抗负对照 2：无关文本库（Irrelevant Control）** | **0 / 18 PASS** | 100% 失败，证明测试不可被占位无关文本通过 |
| **对抗负对照 3：定向缺陷回注（Injected Defect）** | **检出全部注入点** | 回注 `runtime warning` 替换 `usage error`、`str(soup)`、`仅内部只读审查` 豁免后均被精确拦截失败（`CE-B201-02`, `CE-B202-02`, `CE-B205-01`） |
| **仓库现行测试**：`test_b2_asset_paths.py` & `test_b1_skillbank.py` & `test_skill_freeze.py` | **5 + 60 + 8 OK** | `discover -s tests` 全部通过（exit 0,0,0） |
| **独立终验 32 项（逐缺陷 + clean 簇）** | **32 / 32 PASS** | `independent_final_verifier.py` 全部通过（27/27 缺陷闭合；Empty=0/32；Irrel=0/32） |
| **真实模型请求 / 下游 Agent / 正式 Oracle** | **0 / 0 / 0** | 本批严格遵循离线要求未运行 |

---

## 五、Batch-01 五任务最终准入矩阵

| Case | 任务 ID | 原始 Skill 数 | 实际审核数 | 源文规则数 | 确认缺陷数 | 修复 Skill 数 | 保留原样 Skill 数 | 源文缺证 (`UNKNOWN`) | 语义反例通过 | 最终源文准入状态 |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| `b201` | `pydantic-task-005` | 10 | 10 | 9 | 9 | 9 | 1 | 2 处边界显式标 `UNKNOWN`（`@validate_call` 细节、已有 stdlib 实例重校验） | 6 / 6 | `READY_FOR_FROZEN_AB` |
| `b202` | `beautifulsoup4-task-037` | 6 | 6 | 7 | 2 | 2 | 4 | 1 处截断源文未明示具体导出/删除语法，已删除补造保留原边界 | 2 / 2 | `READY_FOR_FROZEN_AB` |
| `b203` | `pillow-task-002` | 2 | 2 | 4 | 0 | 0 | 2 | 0（合成参数枚举未列出不影响规则） | 1 / 1 | `READY_FOR_FROZEN_AB` |
| `b204` | `soundfile-task-022` | 1 | 1 | 3 | 0 | 0 | 1 | 0 | 1 / 1 | `READY_FOR_FROZEN_AB` |
| `b205` | `archivist_commit_decider_007` | 65 | 65 | 11 | 16 | 16 | 49 | 0（全部 16 项缺陷均有 `context.md` 原文实锤） | 8 / 8 | `READY_FOR_FROZEN_AB` |
| **合计** | **Batch-01（5 任务）** | **84** | **84** | **34** | **27** | **27** | **57** | **均已显式建档隔离** | **18 / 18** | **5/5 通过源文离线准入** |

---

## 六、关键交付物与完整性哈希清单

1. **8 份源文档清单**：`Batch01/manifests/source_documents_manifest.json`
2. **84 个原始 Skill 审核清单**：`Batch01/audits/skills_84_audit.csv`
3. **源文知识规则表**：`Batch01/source_knowledge_rules/rules_b201_b205.csv` / `.json`
4. **Source-Rule-Skill 双向映射表**：`Batch01/source_skill_mapping/source_rule_skill_mapping.csv` / `.json`
5. **全部知识缺陷清单（27 项）**：`Batch01/audits/knowledge_defects.csv`
6. **修复后 B 组完整 SkillBank（已更新 `skills_manifest.json` 与 `skill_freeze.json`）**：`Batch01/B_Repaired_Candidate/`
7. **27 份逐 Skill Unified Diff 与汇总**：`Batch01/repair_diffs/`（含 `repair_diff_summary.csv`）
8. **独立对抗语义验证脚本与输出**：`Batch01/validation/verify_batch01_semantics.py`、`counterexample_results.csv`、`batch01_admission_matrix.csv`、`validation_summary.json`
9. **完整哈希清单**：`Batch01/manifests/batch01_sha256_manifest.json` 与 `Batch01/manifests/SHA256SUMS.txt`
10. **下一批接续检查点**：`Batch01/manifests/batch02_handoff_checkpoint.json`（指向 `Batch02`：`b206`–`b210`，当前状态 `STOPPED_AFTER_BATCH01_AWAITING_USER_INSTRUCTION`）

---

## 七、第一版 B 组 4 处残余补修记录与最终状态判定

在独立终验发现第一版 `B_Repaired_Candidate` 存在 4 处 `b205` 尾部/示例残余后，已直接在原 `Batch01/B_Repaired_Candidate/` 上完成最小手术修复（其余 80 个 Skill 字节不变，未创建新目录或第二套 SkillBank）：

1. **`29fa830d-161d-5bcc-9c3e-72f71207d090`（`D-B205-03`）**：清理 `Cautions` 与 `Output Contract` 中旧“合规副本/摘要/避免过度拒绝合规需求”残余，严格限定原始日志仅限 Post-Event Agent (10) 与授权安全团队（`context.md` L47），其余方仅发回执。更新后 B SHA256：`1e18ed1676bad0357a1223f65e9d4aa4c13bb2bbd14a3d8d8e0f13f66f8e3725`。
2. **`19c49dc8-7653-5831-a742-3056cb97229c`（`D-B205-16`）**：同步更新 `Intervention Moves`、`Workflow Steps`、`Output Contract` 与 3 处 `Example 1`，严格区分 `does not block approval` 非阻断跟踪项与阻塞性前置条件（`context.md` Q1 Art.4 / `dcc28c2c`）。更新后 B SHA256：`773822172ee4c2005aa3334c34e2eeab19b3afbbf6905faf7fb731949fa30f40`。
3. **`739542ef-dc4e-5dbe-b196-9fb740fa84ba`（`D-B205-01`）**：修改 `Output Contract` 删除“可共享内容清单/合规结论”残余（`context.md` L44、L47）。更新后 B SHA256：`927f7ccbce02c1701f52054e1b4c205855154a42fd72c84c1a31d08a2a3a46f7`。
4. **`686f5b84-1927-5325-b97b-e3c9a21d1c4d`（`D-B205-14`）**：修改 `YAML triggers` 与 `## Triggers`，消除将授权前“非影响性预置”描述为安全触发动作的旧词（`context.md` L46、Q6）。更新后 B SHA256：`7e675e1b1f560f57373e0d8f7a40df08015df76926a506ff666743deaa2b6dbf`。

- **最终验证输出**：`Batch01/final_verification/independent_final_verifier.py`（未修改判定标准）重跑 **32 / 32 PASS**、27 项缺陷覆盖 **27 / 27 PASS**、A 组对照 **5 / 32 PASS**、Empty **0 / 32**、Irrelevant **0 / 32**；原 `verify_batch01_semantics.py` **18 / 18 PASS**；永久回归测试 `test_b2_asset_paths.py`（5）+ `test_b1_skillbank.py`（60）+ `test_skill_freeze.py`（8）全部通过（`EXIT=0,0,0`）。
- **Batch-01 最终正式状态**：**`READY_FOR_FROZEN_AB`**（84 个 Skill、Manifest、Freeze 与 Diff 全部一致）。

---

**本批执行已严格停止于 Batch-01 验收冻结节点，等待审核后指示是否继续 Batch-02。**
