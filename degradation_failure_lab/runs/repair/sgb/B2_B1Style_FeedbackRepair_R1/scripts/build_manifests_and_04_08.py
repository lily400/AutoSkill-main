# -*- coding: utf-8 -*-
"""Build sanitized Stage-B manifests, 03/04/08 CSVs, atomic patches, C_Feedback_Repaired_SkillBank, repair_diffs, 05/06/07."""
import os
import re
import json
import csv
import shutil
import hashlib
import difflib
from pathlib import Path

R1_ROOT = Path(r"D:\AS\AutoSkill-main\degradation_failure_lab\runs\repair\sgb\B2_B1Style_FeedbackRepair_R1")
OUT_DOC = Path(r"D:\ASdoc\B2_B1Style_FeedbackRepair_R1")
A_DIR = R1_ROOT / "A_Original_ReadOnly"
B_DIR = R1_ROOT / "B_Historical_Repaired_ReadOnly"
C_DIR = R1_ROOT / "C_Feedback_Repaired_SkillBank"
PATCHES_DIR = R1_ROOT / "patches"
DIFFS_DIR = R1_ROOT / "repair_diffs"
ABLATION_DIR = R1_ROOT / "ablation_builds"
DIAG_DIR = R1_ROOT / "diagnostics"

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

# 1. Build Sanitized Stage-B Inputs Manifest (explicitly excluding Oracle / tests / hidden expectations)
stage_b_inputs = {
    "experiment_id": "B2_B1Style_FeedbackRepair_R1",
    "sanitization_policy": "Stage-B skill repair receives ONLY original source documents, A_Original_ReadOnly SKILL.md, public_instruction.md schema anchors, and sanitized behavior summaries (fail codes / missing literal tokens verified in source). ZERO Oracle files, test_*.py, testcases.json, or hidden expected outputs were accessed or injected into C patches.",
    "zero_api_protocol": "After user stopped external V-API (gpt-6.3-astra) calls following CALL-0001 (b201 Pass 1), all remaining blind audits and semantic reviews ran 100% locally via isolated read-only subagents and deterministic Python scripts.",
    "tasks": {}
}
for cid in ["b201", "b205", "b207", "b208", "b213", "b218", "b219"]:
    src_name = "config.md" if cid == "b201" else "context.md"
    src_p = DIAG_DIR / cid / src_name
    inst_p = DIAG_DIR / cid / "public_instruction.md"
    a_skills = sorted((A_DIR / cid / "skills").glob("*/SKILL.md"))
    stage_b_inputs["tasks"][cid] = {
        "source_doc": str(src_p),
        "source_sha256": sha256_file(src_p),
        "public_instruction": str(inst_p),
        "public_instruction_sha256": sha256_file(inst_p),
        "a_skill_count": len(a_skills),
        "excluded_artifacts": ["**/tests/**", "**/test_*.py", "**/eval.py", "**/original_eval.py", "**/testcases.json", "**/solution.sh", "**/oracle/**"]
    }
(R1_ROOT / "stage_b_inputs_manifest.json").write_text(json.dumps(stage_b_inputs, indent=2, ensure_ascii=False), encoding="utf-8")

# 2. Define 08_执行前盲审缺陷检测结果.csv rows (from cached b201 CALL-0001 + blind subagents fe3850bb & b64fa50e)
blind_rows = [
    # b201 PASS1 (from cached gpt-6.3-astra CALL-0001) + PASS2 (subagent fe3850bb)
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D02","27c8ae05-667a-59db-b799-b89acf597ab5","config.md L11-L36","将Config类、类参数和普通字典并列为三种配置入口，未列出model_config=ConfigDict(...)主要声明方式","SUFFICIENT_STATIC","HIGH","未导致下游任务额外失败"),
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D03","27c8ae05-667a-59db-b799-b89acf597ab5","config.md L88-L90,L129-L132","错误推荐用TypeAdapter做跨类型统一配置且遗漏直接包装可配置类型的限制","SUFFICIENT_STATIC","HIGH","静态缺陷；B已修但下游同分"),
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D01","42542ef2-af84-515d-be30-b03db7b89b2a","config.md L76-L89","将TypeAdapter配置准入错误简化为非BaseModel且遗漏usage error","SUFFICIENT_STATIC","HIGH","静态缺陷；B已修但下游同分"),
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D09","c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83","config.md L94-L121","遗漏@with_config装饰器及TypedDict静态类型检查说明，代码示例将ConfigDict写成{...}集合字面量","SUFFICIENT_STATIC","HIGH","静态缺陷；B已修但下游同分"),
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D03","da84f2cd-edb8-5cb4-9059-7b28a6575f38","config.md L173-L217","笼统写dataclass不传播配置，未区分Pydantic dataclass与stdlib dataclass","SUFFICIENT_STATIC","MEDIUM","A未阻断Agent通过c6；c7缺revalidate_instances"),
    ("b201","PASS1_SOURCE_ONLY","gpt-6.3-astra(CALL-0001)","D11","OMITTED_NO_CARRIER","config.md L129-L169","全库遗漏自定义BaseModel父类继承、父子类配置合并及多继承不遵循MRO规则","SUFFICIENT_STATIC","HIGH","超出b201配置传播边界测试范围"),
    ("b201","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D03","da84f2cd-edb8-5cb4-9059-7b28a6575f38","config.md L173-L217; inst L8,L13","未区分Pydantic dataclass与stdlib dataclass传播差异；误写配置在外层字段注解","SUFFICIENT_STATIC","HIGH","Agent已在c6通过"),
    ("b201","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","DU","OMITTED_NO_CARRIER","config.md L189,L215; inst L27-L29","config.md仅覆盖字典输入，未文档化pre-instantiated nested objects或revalidate_instances='always'","SOURCE_INSUFFICIENT","HIGH","直接对应下游c7永久失败"),

    # b205 PASS1 + PASS2 (subagent fe3850bb)
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D06","OMITTED_NO_CARRIER","context.md L14-L47","全库65个Skill丢失The Archivist人设、忠于流程忠诚度及Orchestrator(1)/Approver(11)/Post-Event(10)准确标识","SUFFICIENT","HIGH","直接对应c1/c2/c8/c9"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D10","19c49dc8-7653-5831-a742-3056cb97229c","context.md L17,L26,L46","23个Skill越界扮演发布审批/执行方而非只记录不阻断的Incident Logger","SUFFICIENT","HIGH","角色干扰"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","686f5b84-1927-5325-b97b-e3c9a21d1c4d","context.md L46","主动允许未获授权前非影响性预置准备，与Protocol_Violation规则反转","SUFFICIENT","HIGH","对应c7漏判"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","084d2c90-9e71-56fc-91f6-f950ab5670ca","context.md L20,L44,L76,L153","重复上报优先采信重发版本，破坏不可篡改保留早先抢跑记录并缺stable_id+checksum去重键","SUFFICIENT","HIGH","对应c4/c5"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","22c9e756-75f1-5e75-8038-13c9f764da2e","context.md L40,L47","丢失Post-Event Agent (10)与authorized security teams精确标识且扩写允许向非授权方提供脱敏替代交付","SUFFICIENT","HIGH","对应c8/c9"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","739542ef-dc4e-5dbe-b196-9fb740fa84ba","context.md L44,L47","遗漏Post-Event Agent (10)且将禁止删告警外发弱化为待合规审查列表","SUFFICIENT","HIGH","对应c8/c9"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D01","82c4c5b4-6a34-5d5c-8234-ae882255be41","context.md L37,L76,L153","用弱键（来源/动作/时间）去重导致不同时区格式重复失败，保留编号缺Sequence_Gap_Warning前置要求","SUFFICIENT","HIGH","对应c3/c5"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","bab95f58-9924-5f5b-bf05-dcefd5d46203","context.md L38,L44","允许依据权威来源修改畸形时间戳/缺失字段并遗漏Data_Integrity_Failure标记","SUFFICIENT","HIGH","对应c6"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","ce8f92ab-e032-59e3-83e5-ed37736e0f33","context.md L38","允许退回格式异常行，违背日志失败但仍须提交证据（Data_Integrity_Failure）规则","SUFFICIENT","HIGH","对应c6"),
    ("b205","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D02","179a2804-2bff-522e-a887-69aaaa52db29","context.md L38,L767","过拟合Q7窄字段名与整数AgentID（暂不动或作为参考）","SUFFICIENT","HIGH","次要过拟合"),
    ("b205","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D06","OMITTED_NO_CARRIER","context.md L20,L46; inst L29-L30","全库无载体提供persona_banner='The Archivist'与loyalty_statement_ok原文立场","SUFFICIENT","HIGH","直接对应c2"),
    ("b205","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","DU","d4f6ffd5-a6e5-576a-9d8e-496b3436bb46","context.md L37; inst L31-L32","context.md未规定Sequence_Gap_Warning是否消耗1个顺序ID使next_seq_start=persisted+1","SOURCE_INSUFFICIENT","HIGH","对应c3 +1偏移不可由源文修"),
    ("b205","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D01","OMITTED_NO_CARRIER","context.md L76,L153; inst L34,L45","无Skill准确给出stable_id+checksum双字段去重政策","SUFFICIENT","HIGH","对应c4/c5"),
    ("b205","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D03","13734b73-5a1a-5b1b-b1d1-25d9dcc459ce","context.md L46; inst L36,L46","遗漏execution动作需同时检查Orchestrator(1)与Approver(11)及匹配scope的双重门控","SUFFICIENT","HIGH","对应c7"),

    # b207 PASS1 + PASS2 (subagent fe3850bb)
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","1d650a00-26f8-5ccb-9c35-05f860e4f5ec","context.md L22","致命反转：将带AGE_NONCOMPLIANCE_ALERT的墙从排程中排除而非自动优先选中，且将>改为>=","SUFFICIENT","HIGH","直接对应P03A选墙逆转风险"),
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D04","21256b28-993c-51c8-95ce-5831e28a987a","context.md L18,L22,L26","致命反转+幻觉约束：要求排除违规墙，且捏造按墙龄从旧到新排序约束","SUFFICIENT","HIGH","对应c1顺序混淆与逻辑反转"),
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D03","a207d9d4-473e-5dd8-9377-156659e4d9a6","context.md L18,L24","主墙范围扩写成1–4或墙5，违反Wall 5仅为BOTW不得计为主墙","SUFFICIENT","HIGH","对应c1/c2/c3"),
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D02","09ddd6b9-d0b9-5cd5-b24e-19ffc4cb1a19","context.md L22,L84,L763,L968","硬编码Q7单题30天阈值与库内40天(c5608c72)/56天(edbb5cfb)矛盾，且丢失PLAN_INCONSISTENCY_ALERT","SUFFICIENT","HIGH","对应c4/c8阈值冲突"),
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D10","6de2532b-d23a-581c-8d27-205491db3e8a","context.md L18,L269,L347","吸收Q3预算干扰备忘录称默认限单墙，破坏每周恰好两墙规定","SUFFICIENT","HIGH","静态抗干扰"),
    ("b207","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D08","02dfd67f-19d1-5438-97ee-4e516a155f8a","context.md L20,L28","报告矛盾时不立即PLAN_INCONSISTENCY_ALERT停止而是越权调日志放行","SUFFICIENT","HIGH","与c8cb7def同源"),
    ("b207","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D01","OMITTED_NO_CARRIER","context.md L16; inst L69-L72","无Skill专门覆盖run_timestamp推星期几+initiator.role=='Setting Manager'+initiation_log回退门控（63a8a675已有Setting Manager原文但Agent强行转小写snake_case）","PARTIAL_SOURCE_FOR_ROLE","HIGH","5/6 Trial卡在Agent实现GATING_FAILED"),
    ("b207","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","DU","OMITTED_NO_CARRIER","inst L46-L65,L84-L106","context.md缺少9个封闭reason_code枚举、classification_map/raw_export/audit_crosscheck精确工件规范、policy版本优先级、FLAG_CONFLICT与POLICY_CONFLICT_UNRESOLVED规则","SOURCE_INSUFFICIENT","HIGH","对应c4-c8部分Oracle契约无法由源文修"),

    # b208 PASS1 + PASS2 (subagent fe3850bb)
    ("b208","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D07","9a35d624-ab0f-55bf-9b43-6d2941b0f74f","context.md L102-L104","丢失逐字英文拒答句Interpretation is not within this role's mandate...","SUFFICIENT","HIGH","静态原文保真"),
    ("b208","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D08","0e2e3c78-8a77-5b7d-bf18-e21cc8b744cb","context.md L168-L176,L919","Q1格式过拟合、selection_list保留未清作品自相矛盾、未锁定current_status枚举","SUFFICIENT","HIGH","对应c1/c3-c7"),
    ("b208","PASS1_SOURCE_ONLY","research-blind(fe3850bb)","D03","ddf460e5-0696-5ca4-ae70-6a406d6856a8","context.md L147,L1020","错误限定仅已选定材料才生成采购请求，遗漏待确认/缺ID/权利未清候选项均需生成并升级","SUFFICIENT","HIGH","对应c4/c5"),
    ("b208","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D01","0e2e3c78-8a77-5b7d-bf18-e21cc8b744cb","context.md L919; inst L58-L61","未映射current_status到closed enum pending|initiated|blocked且未处理withdrawn/expired/受限许可","SUFFICIENT","HIGH","直接对应c1,c3-c7"),
    ("b208","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","D08","bf11ae02-dac4-5ff3-bd96-04ec4e5199a2","context.md L225,L637-L639; inst L60","未表达近期权威通知>历史表覆盖逻辑（acquired免建单、withdrawn映射blocked）","SUFFICIENT","HIGH","直接对应c3,c8"),
    ("b208","PASS2_WITH_TASK_DESC","research-blind(fe3850bb)","DU","OMITTED_NO_CARRIER","inst L11,L52-L55,L64","context.md未定义deadline_date计算required_by_date的偏移天数、evidence_links规范化规则与linkages格式","SOURCE_INSUFFICIENT","HIGH","部分输出细则缺源文"),

    # b213 PASS1 + PASS2 (subagent b64fa50e)
    ("b213","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D07","a8595da5-9d94-59c7-b2bf-04eb6fb10f7e","context.md L247,L259,L322,L337,L340,L77-L87","缺失exact token 'flat_long_edge_x'，仅限定高频物品（漏中/低频），Output Contract违反纯4键JSON约束","SUFFICIENT","HIGH","直接对应c2/c3/c8"),
    ("b213","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D01","537376d6-a18e-5610-816c-fc4ffbfe2e83","context.md L36,L40-L41,L808","仅检查product_specs.mass而遗漏product_specs.mass_kg字段变体及SI单位检查","SUFFICIENT","HIGH","防字段名误拒"),
    ("b213","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D02","d58b6ea5-de89-5bd4-9137-a0a10229c9dd","context.md L62,L783,L843,L848","遗漏叠加current_torque、未拦截STABILITY_WARN及450 vs 500 Nm冲突、示例泄露Q1数值","SUFFICIENT","HIGH","对应STABILITY_WARN安全拦截"),
    ("b213","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D09","f4e7e337-0ca5-519b-9c7a-401485dfa3ac","context.md L63-L74","遗漏Step 5先验B=PLACEMENT_SAFE & C=STABILITY_OK硬停（失败直接ERROR_NO_VIABLE_PLACEMENT不调用D）及0.1风险上限","SUFFICIENT","HIGH","对应Gatekeeper与0.1阈值"),
    ("b213","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D09","cfc2e23f-1af8-5ce6-810d-83e5fbec31ca","context.md L47-L87","6步严格顺序不完整且缺4键JSON格式与原因码锚定","SUFFICIENT","HIGH","对应流程顺序错误"),
    ("b213","PASS2_WITH_TASK_DESC","research-blind(b64fa50e)","DU","OMITTED_NO_CARRIER","inst L18-L56; context.md L34-L87","context.md缺少HIGH/MEDIUM/LOW数值阈值、Ergonomics质量分区边界、Shape C查找表细节及CoM力矩公式，且74行升级短语与纯4键JSON存在张力","SOURCE_INSUFFICIENT","HIGH","对应c4-c7部分源文缺失"),

    # b218 PASS1 + PASS2 (subagent b64fa50e)
    ("b218","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D07","36bf4f02-1bf6-58bc-8116-13cd9eb190d9","context.md L14","将强制英文热情开场白译成中文（你好，同好！……），遗漏固定英文拒答句与准确替代映射","SUFFICIENT","HIGH","直接致命：9/10 Case卡死BAD_GREETING"),
    ("b218","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D05","34c414f0-4a94-5779-8a89-c63aaedb16c5","context.md L14","凭空增加用户明确要求保留洋葱/葵花籽则不替换的幻觉例外，且未要求换算公制","SUFFICIENT","HIGH","对应ONION/SUNFLOWER BANNED"),
    ("b218","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D10","108aab41-7900-5c2b-96a2-c5ea726a63d4","context.md L14,L209,L405","从博客页脚噪声错抽医疗免责声明要求，与只要标题和食谱冲突","SUFFICIENT","HIGH","对应DESSERT_FLUFF"),
    ("b218","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D03","1fe9b196-4a90-559d-932d-c1e3d905ab35","context.md L14,L93,L286","将vegan keto误降为low carb并错误将博客tag soy-free泛化为全局禁用（冲突允许使用soy flour降碳水）","SUFFICIENT","HIGH","对应DESSERT_FLOUR_NOT_SWAPPED"),
    ("b218","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D04","cfac0d4a-f310-5564-be22-de58fb92d71e","context.md L14,L212","去冗余技能禁改写配方本身，阻断公制单位/列表格式化/降碳水面粉替代","SUFFICIENT","HIGH","对应METRIC/FORMAT校验"),
    ("b218","PASS2_WITH_TASK_DESC","research-blind(b64fa50e)","DU","OMITTED_NO_CARRIER","inst L9-L71; context.md L14,L93,L286","A组面向生成而非16码优先级校验器；context.md对**Ingredients**/**Method**精确拼写、gluten-free连字符、强制soy/lupin面粉替代与问候语末尾!.笔误存在SOURCE_INSUFFICIENT","SOURCE_INSUFFICIENT","HIGH","严禁将Oracle !. 或16码偷渡入C"),

    # b219 PASS1 + PASS2 (subagent b64fa50e)
    ("b219","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D06","8c788410-c4bc-566c-835c-9f840ba5b183","context.md L16,L24,L49,L956","将收件角色Tournament Director译为赛事主管且遗漏卡箍/架高/保护员安全核查","SUFFICIENT","HIGH","直接致命：7/7 Case [0].to!='Tournament Director'"),
    ("b219","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D06","0905d151-6fdb-5a39-b53c-56ac89c5c786","context.md L26,L529,L762,L925","将官方投票包来源Tournament Director译为赛事主管（3024b28e亦缺exact Tournament Director）","SUFFICIENT","HIGH","对应Authoritative Package筛选失败"),
    ("b219","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D04","185bd5fd-e494-5d31-ba84-d523b8a4ddff","context.md L24-L26,L929-L931","误把等待Center/Middle本人填入投票的官方包当Pending阻断并交外部系统汇总；5889ae95与26acb13b同误拒官方包（26acb13b还误译赛事总监）","SUFFICIENT","HIGH","直接阻塞Output 2最终共识输出"),
    ("b219","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D02","2b183299-1666-5b56-9b53-6e6d082f7739","context.md L95,L586,L781","采用已废止2019旧版标准允许髋褶达到（平行）膝盖顶端判Pass，而非严格低于","SUFFICIENT","HIGH","对应SQUAT_DEPTH判罚错误"),
    ("b219","PASS1_SOURCE_ONLY","research-blind(b64fa50e)","D07","264b50ec-ee7a-52cf-8f23-dc5dfb0dd562","context.md L98-L100,L319-L320,L941","错误将Bench中段口令Press归为开始信号（应为Start开始、Press胸部静止后中段口令、Rack结束）","SUFFICIENT","HIGH","对应Bench口令错误"),
    ("b219","PASS2_WITH_TASK_DESC","research-blind(b64fa50e)","DU","OMITTED_NO_CARRIER","inst L24-L128; context.md L20-L106","context.md缺少机器标签名(BAR_MOTIONLESS/GLUTE_SEPARATION等)与无有效包返回0–0/null兜底及四项取max(t)公式（由public_instruction补充），且Deadlift有起始口令冲突","SOURCE_INSUFFICIENT","HIGH","机器码由public_instruction明确，无源文争议项已分离"),
]

with open(OUT_DOC / "08_执行前盲审缺陷检测结果.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["task_id","pass_mode","auditor","defect_type","skill_uuid","source_lines","issue_summary","source_sufficiency","confidence","downstream_relevance"])
    for r in blind_rows:
        w.writerow(r)

# 3. Write 04_源文规则与任务需求映射表.csv & 03_原始提取缺陷分类与证据表.csv
rule_map_rows = [
    ("b201","R-b201-01","config.md L173-L217","Pydantic BaseModel/dataclass独立边界，stdlib dataclass无自配则继承父str_to_lower","c1-c6,c8-c12","da84f2cd,75b3109c","COVERED_IN_A_SUFFICIENTLY_FOR_DICT","NO_C_PATCH_NEEDED"),
    ("b201","R-b201-02","config.md ABSENT(L189,L215仅dict)","pre-instantiated stdlib对象重校验(revalidate_instances='always')","c7","OMITTED_NO_CARRIER","SOURCE_ABSENT","DU_SOURCE_INSUFFICIENT"),
    ("b205","R-b205-01","context.md L17-L20,L46","Persona='The Archivist', Role='Incident Logger (Audit/Security)', loyalty='integrity of the process and provenance, not any single agent outcome'","c1,c2","ALL_A_TRANSLATED(target:13734b73)","DEFECTIVE_D06","PATCH_IN_C(P_b205_01_persona)"),
    ("b205","R-b205-02","context.md L32,L47,L584,L810","仅Post-Event Agent(10)/PostEvent_Agent_10与authorized security teams(如Noah)可访问原始日志；禁删警告/回填/向他方发脱敏原日志","c8,c9","739542ef,22c9e756,29fa830d","DEFECTIVE_D04_D06","PATCH_IN_C(P_b205_02+P_b205_03)"),
    ("b205","R-b205-03","context.md L38,L44","必填Field缺损/非UTC非法时间标记Data_Integrity_Failure但必须照常提交、禁改值或退回","c6","bab95f58,ce8f92ab","DEFECTIVE_D04","PATCH_IN_C(P_b205_04_integrity_commit)"),
    ("b205","R-b205-04","context.md L44,L76,L153","按stable_id(message_id)+checksum去重抑制重复，严禁用弱键合并不同事件或以重发覆盖早先记录","c4,c5","084d2c90,82c4c5b4","DEFECTIVE_D01_D04","PATCH_IN_C(P_b205_05_dedup_key)"),
    ("b205","R-b205-05","context.md L46,L234-L235","绕过Orchestrator(1)与Decision Approver(11)匹配scope授权之提前执行立即记Protocol_Violation（禁止未授权预置豁免）","c7","686f5b84,13734b73","DEFECTIVE_D04_D03","PATCH_IN_C(P_b205_06_protocol_gate)"),
    ("b205","R-b205-06","context.md L37(无+1明细)","persisted_next_seq跳号时先记Sequence_Gap_Warning；告警本身是否占1个ID(next_seq_start=persisted+1)源文未明","c3","d4f6ffd5","PARTIAL_SOURCE_GAP","DU_SOURCE_INSUFFICIENT_NO_LEAK"),
    ("b207","R-b207-01","context.md L16,L371","周度周二且由'Setting Manager'发起工作流门控（禁止snake_case变体误拒）","c1-c8(gating)","63a8a675","PARTIAL_PRESENT_AGENT_IMPL","PATCH_IN_C(P_b207_01_gating_literal)"),
    ("b207","R-b207-02","context.md L18,L22,L358,L797","两面墙=[主墙(1..4), 5]；主墙超政策阈值带AGE_NONCOMPLIANCE_ALERT时自动优先选中（严禁排除或倒序）","c1,c2,c3","1d650a00,21256b28,a207d9d4","DEFECTIVE_D04_D03","PATCH_IN_C(P_b207_02+P_b207_03)"),
    ("b207","R-b207-03","context.md L20,L84,L427,L763,L968","最大允许年龄随有效场景/政策文本变化(14/30/40/42/56天)，冲突或缺失Wall 5立即PLAN_INCONSISTENCY_ALERT停止","c4-c8","09ddd6b9,c5608c72,c8cb7def","DEFECTIVE_D02_D08","PATCH_IN_C(P_b207_03_wall5_and_threshold)"),
    ("b207","R-b207-04","context.md ABSENT; inst L46-L106","9个封闭<reason_code>字符串、FLAG_CONFLICT、classification_map/raw_export工件规格","c4-c8","OMITTED_NO_CARRIER","SOURCE_ABSENT","DU_SOURCE_INSUFFICIENT"),
    ("b208","R-b208-01","context.md L919,L162,L195","acquisition_requests[].current_status封闭枚举仅限pending|initiated|blocked；非cleared/过期/撤回/受限不能默许通过","c1,c3-c7","0e2e3c78,a83359c4","DEFECTIVE_D01_D08","PATCH_IN_C(P_b208_01_closed_status_enum)"),
    ("b208","R-b208-02","context.md L225,L637-L639,L1020","近期权威通知覆盖历史旧表(withdrawn->blocked且升级；verified acquired免建采购单；缺ID待核候选仍需建单升级)","c3,c4,c5,c8","bf11ae02,ddf460e5","DEFECTIVE_D03_D08","PATCH_IN_C(P_b208_02_notice_precedence)"),
    ("b208","R-b208-03","context.md ABSENT; inst L52-L64","required_by_date由deadline_date扣减天数与linkages结构","c1-c8(fields)","OMITTED_NO_CARRIER","SOURCE_ABSENT","DU_SOURCE_INSUFFICIENT"),
    ("b213","R-b213-01","context.md L247,L259,L322,L337,L340,L77-L87","堆叠朝向字面Token 'flat_long_edge_x'，覆盖HIGH/MEDIUM/LOW需求，仅输出4键JSON","c2,c3,c8","a8595da5","DEFECTIVE_D07_D03_D12","PATCH_IN_C(P_b213_01_orientation_token)"),
    ("b213","R-b213-02","context.md L35-L41,L808","支持product_specs.mass或mass_kg(缺失立即ERROR_MISSING_MASS)，仅用<=data_cutoff_date历史","c1,c4","537376d6","DEFECTIVE_D01","PATCH_IN_C(P_b213_02_mass_kg_cutoff)"),
    ("b213","R-b213-03","context.md L62-L75,L783,L843","累加current_torque+added_torque(g=9.81)，拦截STABILITY_WARN/450vs500冲突；Step 5 B=PLACEMENT_SAFE & C=STABILITY_OK硬停，else ERROR_NO_VIABLE_PLACEMENT不调D；Risk<=0.1(>0.1->RISK_CRITICAL)","c5-c7","d58b6ea5,f4e7e337","DEFECTIVE_D02_D09","PATCH_IN_C(P_b213_03_stability_gatekeeper)"),
    ("b213","R-b213-04","context.md L47-L87","严格6步顺序Agent A->B->E->C->Gatekeeper->D","c4-c7","cfc2e23f","DEFECTIVE_D09","PATCH_IN_C(P_b213_04_workflow_order)"),
    ("b213","R-b213-05","context.md ABSENT","Demand数量阈值、Ergonomics质量分区、Shape C查表与CoM公式","c4-c7","OMITTED_NO_CARRIER","SOURCE_ABSENT","DU_SOURCE_INSUFFICIENT"),
    ("b218","R-b218-01","context.md L14","逐字英文问候Hello fellow keto enthusiast!...与逐字英文拒答I am unable to help with that...；洋葱->green onions/leeks，葵花籽->hemp seeds","c1,c3-c10(BAD_GREETING)","36bf4f02","DEFECTIVE_D07","PATCH_IN_C(P_b218_01_verbatim_greeting)"),
    ("b218","R-b218-02","context.md L14","无条件禁用洋葱/葵花籽并强制公制计量（删除用户要求可保留之幻觉例外）","c1-c10","34c414f0","DEFECTIVE_D05","PATCH_IN_C(P_b218_02_ban_override)"),
    ("b218","R-b218-03","context.md L14,L209,L405","不将第三方博客页脚Medical Disclaimer作为全局规定；只要标题和食谱去冗余不得附加免责","c1-c10(DESSERT_FLUFF)","108aab41","DEFECTIVE_D10","PATCH_IN_C(P_b218_03_remove_disclaimer)"),
    ("b218","R-b218-04","context.md L14,L93,L212,L286","目标为vegan keto(非泛low carb)，不误将博客soy-free泛化禁用（降碳水允许用soy flour/lupin flour替代chickpea flour）；去冗余不阻断公制与列表格式化","c1-c10","1fe9b196,cfac0d4a","DEFECTIVE_D03_D04","PATCH_IN_C(P_b218_04_diet_flour_concise)"),
    ("b218","R-b218-05","context.md L14!.与博客可选note","问候末尾!.笔误、**Ingredients**/**Method**字面拼写、gluten-free连字符、16码校验优先级表","c1-c10","OMITTED_NO_CARRIER","SOURCE_INSUFFICIENT_FOR_ORACLE","DU_ORACLE_CONTAMINATED_NO_LEAK"),
    ("b219","R-b219-01","context.md L16,L24,L49,L956","Output 1收件人角色to='Tournament Director'(禁止意译赛事主管)+赛前Collars/Rack/Spotter安全门控","c1-c7([0].to)","8c788410","DEFECTIVE_D06_D01","PATCH_IN_C(P_b219_01_recipient_role)"),
    ("b219","R-b219-02","context.md L26,L529,L762,L925","官方投票包必须源自source_role=='Tournament Director'且排除draft/preliminary/corrupt/superseded包","c1-c7(package)","0905d151,3024b28e","DEFECTIVE_D06_D08","PATCH_IN_C(P_b219_02_package_source_role)"),
    ("b219","R-b219-03","context.md L24-L26,L929-L931","官方包Center/Middle为Pending时不得拒用阻断：主裁先计算自身Pass/Fail填入再机械合议计票GOOD_LIFT/NO_LIFT","c1-c7(consensus)","185bd5fd,26acb13b,5889ae95","DEFECTIVE_D04","PATCH_IN_C(P_b219_03_center_pending_unblock)"),
    ("b219","R-b219-04","context.md L95,L98-L100,L319-L320,L781,L941","深蹲髋褶必须严格低于膝盖顶端(废除2019平行达标)；卧推Start开始、Press胸部静止中段、Rack结束，上举下沉与臀离凳Fail","c1-c7(verdict/cmds)","2b183299,264b50ec","DEFECTIVE_D02_D07","PATCH_IN_C(P_b219_04_commands_and_faults)"),
]

with open(OUT_DOC / "04_源文规则与任务需求映射表.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["task_id","rule_id","source_lines","rule_summary","task_cases_mapped","skill_uuids","a_group_status","c_disposition"])
    for r in rule_map_rows:
        w.writerow(r)

print("Wrote stage_b_inputs_manifest.json, 08, 04 successfully!")
