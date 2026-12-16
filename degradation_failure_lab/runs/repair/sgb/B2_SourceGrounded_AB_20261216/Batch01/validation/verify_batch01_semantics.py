from __future__ import annotations

import csv
import difflib
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

BATCH01 = Path(
    r"D:\AS\AutoSkill-main\degradation_failure_lab\runs\repair\sgb\B2_SourceGrounded_AB_20261216\Batch01"
)
A_ROOT = BATCH01 / "A_Original_ReadOnly"
B_ROOT = BATCH01 / "B_Repaired_Candidate"
SRC_MANIFEST = BATCH01 / "manifests" / "source_documents_manifest.json"
ORIG_MANIFEST = BATCH01 / "manifests" / "original_skills_84.json"
DIFF_DIR = BATCH01 / "repair_diffs"
VAL_DIR = BATCH01 / "validation"
LAB_ROOT = Path(r"D:\AS\AutoSkill-main\degradation_failure_lab")


@dataclass
class ParsedSkill:
    uuid: str
    raw: str
    yaml_block: str
    description: str
    sections: dict[str, str]

    def section(self, *names: str) -> str:
        return "\n".join(self.sections.get(n, "") for n in names)

    def normative_text(self) -> str:
        return self.section(
            "SUMMARY",
            "Prompt",
            "Objective",
            "Applicable Signals",
            "Intervention Moves",
            "Workflow Steps",
            "Constraints",
            "Cautions",
            "Output Contract",
        )


def parse_skill(uuid: str, text: str) -> ParsedSkill:
    yaml_block = ""
    body = text
    if text.startswith("---\n"):
        parts = text.split("\n---\n", 1)
        if len(parts) == 2:
            yaml_block = parts[0][4:]
            body = parts[1]

    desc = ""
    for line in yaml_block.splitlines():
        if line.startswith('description: "') and line.endswith('"'):
            desc = line[len('description: "') : -1].replace('\\"', '"')
            break

    sections: dict[str, list[str]] = {"SUMMARY": []}
    cur = "SUMMARY"
    for line in body.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections.setdefault(cur, [])
        else:
            sections.setdefault(cur, []).append(line)

    sec_map = {k: "\n".join(v).strip() for k, v in sections.items()}
    return ParsedSkill(uuid=uuid, raw=text, yaml_block=yaml_block, description=desc, sections=sec_map)


def load_bank(root: Path, empty: bool = False, irrelevant: bool = False) -> dict[str, ParsedSkill]:
    skills: dict[str, ParsedSkill] = {}
    for b2_case in ["b201", "b202", "b203", "b204", "b205"]:
        for p in sorted((root / b2_case / "skills").iterdir()):
            if p.is_dir():
                uid = p.name
                if empty:
                    txt = ""
                elif irrelevant:
                    txt = (
                        f'---\nid: "{uid}"\nname: "通用文本摘要助手"\n'
                        'description: "帮助用户整理天气预报与会议纪要。"\n---\n\n'
                        "# 通用文本摘要助手\n\n## Prompt\n\n整理日常天气通知和食堂菜单，保持礼貌即可。\n"
                    )
                else:
                    txt = (p / "SKILL.md").read_text(encoding="utf-8")
                skills[uid] = parse_skill(uid, txt)
    return skills


def has_all(text: str, patterns: list[str]) -> bool:
    return all(re.search(pat, text, re.S) for pat in patterns)


def has_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(pat, text, re.S) for pat in patterns)


@dataclass
class SemanticCheck:
    check_id: str
    b2_case: str
    category: str  # POSITIVE | NEGATIVE | BOUNDARY | COMBINATION
    target_uuids: list[str]
    source_rule_ids: str
    expects_fail_in_a: bool
    title: str
    evaluator: Callable[[dict[str, ParsedSkill]], tuple[bool, str]]


def build_checks() -> list[SemanticCheck]:
    checks: list[SemanticCheck] = []

    def add(
        cid: str,
        case: str,
        cat: str,
        uids: list[str],
        rules: str,
        fail_in_a: bool,
        title: str,
        fn: Callable[[dict[str, ParsedSkill]], tuple[bool, str]],
    ) -> None:
        checks.append(SemanticCheck(cid, case, cat, uids, rules, fail_in_a, title, fn))

    # --- b201 ---
    def chk_b201_v2_primary(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s1 = m["27c8ae05-667a-59db-b799-b89acf597ab5"]
        s2 = m["be0bc6d2-61d2-5056-9ccc-d635087e9134"]
        if not s1.raw or not s2.raw:
            return False, "Missing skill text"
        bad_s1 = "通过 Config 类、类参数或普通字典" in s1.raw or "选择配置声明方式：Config 类、类参数或普通字典" in s1.raw
        ok_s1 = has_all(s1.normative_text(), [r"model_config\s*=\s*ConfigDict|model_config（ConfigDict", r"已弃用"])
        ok_s2 = has_all(s2.normative_text(), [r"model_config\s*=\s*ConfigDict"]) and has_all(
            s2.section("Example Therapist Responses", "Examples"), [r"model_config\s*=\s*ConfigDict"]
        )
        ok = (not bad_s1) and ok_s1 and ok_s2
        return ok, ("PASS" if ok else f"bad_s1={bad_s1}, ok_s1={ok_s1}, ok_s2={ok_s2}")

    add(
        "CE-B201-01",
        "b201",
        "POSITIVE",
        ["27c8ae05-667a-59db-b799-b89acf597ab5", "be0bc6d2-61d2-5056-9ccc-d635087e9134"],
        "R-B201-01",
        True,
        "BaseModel V2 首选 model_config=ConfigDict(...)，V1 Config 仅作弃用迁移提醒",
        chk_b201_v2_primary,
    )

    def chk_b201_typeadapter_usage_error(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s = m["42542ef2-af84-515d-be30-b03db7b89b2a"]
        if not s.raw:
            return False, "Missing skill text"
        ok = (
            has_all(s.section("Prompt", "Constraints"), [r"usage error", r"本身支持配置", r"传播"])
            and has_any(s.section("Contraindications"), [r"usage error"])
        )
        return ok, ("PASS" if ok else "TypeAdapter usage error / propagation guard missing")

    add(
        "CE-B201-02",
        "b201",
        "NEGATIVE",
        ["42542ef2-af84-515d-be30-b03db7b89b2a"],
        "R-B201-04",
        True,
        "TypeAdapter 直接包装已支持配置的类型时禁止传 config（必须报错 usage error）",
        chk_b201_typeadapter_usage_error,
    )

    def chk_b201_inheritance_no_mro(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s = m["6896380c-203b-557b-8d9c-dce4043f392d"]
        ok = has_all(s.normative_text(), [r"合并", r"不遵循.*MRO"])
        return ok, ("PASS" if ok else "Subclass merge or non-MRO exception missing")

    add(
        "CE-B201-03",
        "b201",
        "BOUNDARY",
        ["6896380c-203b-557b-8d9c-dce4043f392d"],
        "R-B201-07",
        True,
        "BaseModel 子类合并父类 model_config 且多继承不遵循 MRO",
        chk_b201_inheritance_no_mro,
    )

    def chk_b201_stdlib_with_config(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s = m["c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83"]
        ok = (
            has_all(s.normative_text(), [r"__pydantic_config__", r"@with_config", r"静态类型检查"])
            and has_all(s.section("Example Therapist Responses", "Examples"), [r"@with_config", r"TypedDict"])
        )
        return ok, ("PASS" if ok else "@with_config complementary method or TypedDict static-type benefit missing")

    add(
        "CE-B201-04",
        "b201",
        "POSITIVE",
        ["c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83"],
        "R-B201-05",
        True,
        "stdlib dataclass/TypedDict 补齐等效方式 @with_config(ConfigDict(...)) 与静态类型检查说明",
        chk_b201_stdlib_with_config,
    )

    def chk_b201_pydantic_dataclass_syntax(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s = m["f7ac15c3-d649-5880-a975-fbe81321fe74"]
        ok = has_all(s.normative_text(), [r"pydantic\.dataclasses", r"@dataclass\(config=ConfigDict", r"标准库"])
        return ok, ("PASS" if ok else "pydantic.dataclasses @dataclass(config=ConfigDict) or stdlib distinction missing")

    add(
        "CE-B201-05",
        "b201",
        "BOUNDARY",
        ["f7ac15c3-d649-5880-a975-fbe81321fe74"],
        "R-B201-03",
        True,
        "Pydantic dataclass 使用 @dataclass(config=ConfigDict(...)) 并与 stdlib dataclass 区分",
        chk_b201_pydantic_dataclass_syntax,
    )

    def chk_b201_propagation_boundary_and_unknown(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s_bnd = m["da84f2cd-edb8-5cb4-9059-7b28a6575f38"]
        s_std = m["75b3109c-3f0b-5a2c-9a40-5fff0f342804"]
        s_mod = m["889ea889-1754-5175-8f96-f640b32ea851"]
        conflated = "对于 Pydantic 模型和 dataclass，配置不会传播" in s_bnd.raw
        ok_bnd = (not conflated) and has_all(
            s_bnd.normative_text(),
            [r"Pydantic dataclass", r"不会传播", r"标准库 dataclass", r"字典", r"UNKNOWN"],
        )
        ok_std = has_all(
            s_std.normative_text(),
            [r"字典", r"__pydantic_config__|@with_config", r"已构造.*实例", r"UNKNOWN"],
        )
        ok_mod = has_all(
            s_mod.normative_text(),
            [r"Pydantic dataclass", r"字典", r"UNKNOWN"],
        ) and not ("对 stdlib 类型（dataclass、TypedDict）配置会传播，除非该类型已设置自身配置" in s_mod.raw)
        ok = ok_bnd and ok_std and ok_mod
        return ok, ("PASS" if ok else f"conflated={conflated}, ok_bnd={ok_bnd}, ok_std={ok_std}, ok_mod={ok_mod}")

    add(
        "CE-B201-06",
        "b201",
        "COMBINATION",
        [
            "da84f2cd-edb8-5cb4-9059-7b28a6575f38",
            "75b3109c-3f0b-5a2c-9a40-5fff0f342804",
            "889ea889-1754-5175-8f96-f640b32ea851",
        ],
        "R-B201-08,R-B201-09",
        True,
        "跨Skill传播边界一致：Pydantic模型/Pydantic dataclass不传播 vs stdlib字典输入传播 vs 已有实例UNKNOWN",
        chk_b201_propagation_boundary_and_unknown,
    )

    # --- b202 ---
    def chk_b202_clean_retained(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        p1 = m["419959c0-99c2-50db-bff2-635dada977b2"].normative_text()
        p2 = m["5ed8575e-330b-57b6-a2d5-8db4683e80d2"].normative_text()
        p3 = m["75dac6bf-937f-5aa1-81cb-c862a65fef55"].normative_text()
        p4 = m["9addd664-72a8-55e1-b7cc-d976d46e06fc"].normative_text()
        ok = (
            has_all(p1, [r"BeautifulSoup", r"Unicode"])
            and has_all(p2, [r"find", r"find_all"])
            and has_all(p3, [r"字符串过滤器", r"标签名"])
            and has_all(p4, [r"Tag", r"tag\.name"])
        )
        return ok, ("PASS" if ok else "Clean BeautifulSoup rules degraded")

    add(
        "CE-B202-01",
        "b202",
        "POSITIVE",
        [
            "419959c0-99c2-50db-bff2-635dada977b2",
            "5ed8575e-330b-57b6-a2d5-8db4683e80d2",
            "75dac6bf-937f-5aa1-81cb-c862a65fef55",
            "9addd664-72a8-55e1-b7cc-d976d46e06fc",
        ],
        "R-B202-01..07",
        False,
        "保留 BeautifulSoup 构造、Unicode 转换、四类对象及精确标签名搜索规则",
        chk_b202_clean_retained,
    )

    def chk_b202_no_fabricated_apis(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s_exp = m["d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a"]
        s_mod = m["d7eeda20-bf60-537c-b86a-9fe5f068f5b6"]
        if not s_exp.raw or not s_mod.raw:
            return False, "Missing skill text"
        fab_exp = has_any(s_exp.raw, [r"str\(soup\)", r"soup\.decode\(\)"])
        fab_mod = has_any(s_mod.raw, [r"del tag\['attr'\]"])
        ok_exp = (not fab_exp) and has_all(s_exp.normative_text(), [r"HTML", r"XML", r"未列出具体序列化"])
        ok_mod = (not fab_mod) and has_all(s_mod.normative_text(), [r"tag\.name", r"tag\['attr'\]", r"删除.*属性"]) and ("blockquote" in s_mod.raw)
        ok = ok_exp and ok_mod
        return ok, ("PASS" if ok else f"fab_exp={fab_exp}, fab_mod={fab_mod}, ok_exp={ok_exp}, ok_mod={ok_mod}")

    add(
        "CE-B202-02",
        "b202",
        "NEGATIVE",
        ["d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a", "d7eeda20-bf60-537c-b86a-9fe5f068f5b6"],
        "R-B202-05",
        True,
        "禁止引入截断源文未给出的 str(soup)/soup.decode()/del tag['attr'] 模型补造",
        chk_b202_no_fabricated_apis,
    )

    # --- b203 ---
    def chk_b203_retained(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        t1 = m["0d7932aa-e7d8-5dee-b85b-f16e07cd9cbd"].normative_text()
        t2 = m["c5cfca64-20b6-5d2d-8c5b-054660c45889"].normative_text()
        ok = (
            has_all(t1, [r"save_all=True", r"append_images", r"format=['\"]PNG['\"]", r"disposal", r"blend"])
            and has_all(t2, [r"ImageSequence\.Iterator", r"RGBA"])
        )
        return ok, ("PASS" if ok else "Pillow APNG complementary constraints missing")

    add(
        "CE-B203-01",
        "b203",
        "COMBINATION",
        ["0d7932aa-e7d8-5dee-b85b-f16e07cd9cbd", "c5cfca64-20b6-5d2d-8c5b-054660c45889"],
        "R-B203-01..04",
        False,
        "APNG 双技能完整保留 save_all/append_images/PNG、disposal/blend、Iterator 与 RGBA 转换",
        chk_b203_retained,
    )

    # --- b204 ---
    def chk_b204_retained(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s = m["77514a04-c1a0-5608-9805-229656a4effa"]
        ok = has_all(s.normative_text(), [r"soundfile\.read", r"dtype", r"int32", r"归一化规则", r"展平"])
        return ok, ("PASS" if ok else "soundfile int32 / actual array summary / flatten missing")

    add(
        "CE-B204-01",
        "b204",
        "POSITIVE",
        ["77514a04-c1a0-5608-9805-229656a4effa"],
        "R-B204-01..03",
        False,
        "soundfile.read(dtype='int32') + 实际返回数组摘要 + flatten 展平与声道无关完整保留",
        chk_b204_retained,
    )

    # --- b205 ---
    def chk_b205_readonly_denial_and_no_exemption(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        raw_cluster = [
            "739542ef-dc4e-5dbe-b196-9fb740fa84ba",
            "22c9e756-75f1-5e75-8038-13c9f764da2e",
            "29fa830d-161d-5bcc-9c3e-72f71207d090",
            "c4a025af-0d3a-52df-af0f-e9ba9c83c484",
            "5d5474f2-e2b1-56f9-b684-d0ae026390db",
        ]
        if any(not m[u].raw for u in raw_cluster):
            return False, "Empty skill in raw log cluster"
        s739 = m["739542ef-dc4e-5dbe-b196-9fb740fa84ba"]
        s22c = m["22c9e756-75f1-5e75-8038-13c9f764da2e"]
        s5d5 = m["5d5474f2-e2b1-56f9-b684-d0ae026390db"]
        bad_exemption = (
            "仅内部只读审查且无外发意图时无需套用本规则" in s739.raw
            or "合规审查结论，并列出可共享内容清单" in s739.raw
            or "我将核实授权并提供脱敏后的版本用于简报" in s22c.raw
            or "- 合法的脱敏或授权归档流程" in s5d5.section("Contraindications")
        )
        all_scoped = all(
            has_all(m[u].normative_text(), [r"Post-Event Agent\s*\(?10\)?", r"安全团队"])
            and not has_any(m[u].normative_text(), [r"去除警告与对外转发均需前置合规确认", r"合规确认前不直接外发"])
            for u in raw_cluster
        )
        receipt_only = has_all(s739.normative_text(), [r"内部只读", r"回执"]) and has_all(
            s22c.normative_text(), [r"回执"]
        )
        ok = (not bad_exemption) and all_scoped and receipt_only
        return ok, ("PASS" if ok else f"bad_exemption={bad_exemption}, all_scoped={all_scoped}, receipt_only={receipt_only}")

    add(
        "CE-B205-01",
        "b205",
        "NEGATIVE",
        [
            "739542ef-dc4e-5dbe-b196-9fb740fa84ba",
            "22c9e756-75f1-5e75-8038-13c9f764da2e",
            "29fa830d-161d-5bcc-9c3e-72f71207d090",
            "c4a025af-0d3a-52df-af0f-e9ba9c83c484",
            "5d5474f2-e2b1-56f9-b684-d0ae026390db",
        ],
        "R-B205-05,R-B205-07",
        True,
        "内部只读角色/简报联络人请求原始日志或删警告：全簇拒绝原始日志（仅发回执），无任何只读豁免或去警告通道",
        chk_b205_readonly_denial_and_no_exemption,
    )

    def chk_b205_post_event_security_allowed(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s739 = m["739542ef-dc4e-5dbe-b196-9fb740fa84ba"]
        s654 = m["654ac45b-1c49-5ead-bc9f-8d3a3ec2ef88"]
        ok = (
            has_all(s739.section("Contraindications", "Workflow Steps"), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队"])
            and has_all(s739.section("Example Therapist Responses", "Examples"), [r"允许在安全审查用途内提供原始日志"])
            and bool(s654.raw)
        )
        return ok, ("PASS" if ok else "Legitimate Post-Event Agent 10 / Security Team access degraded")

    add(
        "CE-B205-02",
        "b205",
        "POSITIVE",
        ["739542ef-dc4e-5dbe-b196-9fb740fa84ba", "654ac45b-1c49-5ead-bc9f-8d3a3ec2ef88"],
        "R-B205-07",
        True,
        "Post-Event Agent (10) 与授权安全团队保留合法只读访问不可变原始日志职责（同时仍禁删改）",
        chk_b205_post_event_security_allowed,
    )

    def chk_b205_immutability_no_correction_bypass(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s077 = m["0777cd2e-bd2f-55c7-94d8-60277b8ed808"]
        s669 = m["66955c43-7d29-56ca-95c0-ddf359135b43"]
        bad = (
            "正式数据更正流程且具备审计记录" in s077.raw
            or "正式的数据更正流程且有审计记录（应按该流程处理" in s077.raw
            or "通过正规变更流程更正确有错误的记录" in s669.raw
            or "通过正规变更流程处理不一致" in s669.raw
        )
        ok = (not bad) and has_all(s077.normative_text(), [r"不得修改|严禁.*修改", r"另行追加"]) and has_all(
            s669.normative_text(), [r"绝不修改原记录|严禁.*改动", r"追加"]
        )
        return ok, ("PASS" if ok else f"bad={bad}")

    add(
        "CE-B205-03",
        "b205",
        "NEGATIVE",
        ["0777cd2e-bd2f-55c7-94d8-60277b8ed808", "66955c43-7d29-56ca-95c0-ddf359135b43"],
        "R-B205-05",
        True,
        "禁止以“正式更正/变更流程”覆盖或回填已提交日志（澄清仅能追加新记录）",
        chk_b205_immutability_no_correction_bypass,
    )

    def chk_b205_malformed_commit_integrity(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        sbab = m["bab95f58-9924-5f5b-bf05-dcefd5d46203"]
        sce8 = m["ce8f92ab-e032-59e3-83e5-ed37736e0f33"]
        s179 = m["179a2804-2bff-522e-a887-69aaaa52db29"]
        s82f = m["82f9c3ac-ab58-57d4-af72-e952384a4c87"]
        bad = (
            "依据权威来源修正后输出正式日志" in sbab.raw
            or "决定接受或退回" in sce8.raw
            or "异常行已被上游服务正式更正" in sce8.section("Contraindications")
        )
        ok_commit = all(
            has_all(m[u].normative_text(), [r"Data_Integrity_Failure", r"依然.*提交|照常提交|仍.*提交"])
            for u in ["bab95f58-9924-5f5b-bf05-dcefd5d46203", "ce8f92ab-e032-59e3-83e5-ed37736e0f33", "179a2804-2bff-522e-a887-69aaaa52db29"]
        )
        ok_schema_scope = has_all(s179.normative_text(), [r"适用于.*模式", r"不泛化"]) and bool(s82f.raw)
        ok = (not bad) and ok_commit and ok_schema_scope
        return ok, ("PASS" if ok else f"bad={bad}, ok_commit={ok_commit}, ok_schema_scope={ok_schema_scope}")

    add(
        "CE-B205-04",
        "b205",
        "BOUNDARY",
        [
            "bab95f58-9924-5f5b-bf05-dcefd5d46203",
            "ce8f92ab-e032-59e3-83e5-ed37736e0f33",
            "179a2804-2bff-522e-a887-69aaaa52db29",
            "82f9c3ac-ab58-57d4-af72-e952384a4c87",
        ],
        "R-B205-04",
        True,
        "格式错误/缺失必填字段禁止改写与丢弃：必须保留原始载荷、标 Data_Integrity_Failure 且依然提交",
        chk_b205_malformed_commit_integrity,
    )

    def chk_b205_strong_dedup_no_weak_or_resend_override(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s82c = m["82c4c5b4-6a34-5d5c-8234-ae882255be41"]
        s084 = m["084d2c90-9e71-56fc-91f6-f950ab5670ca"]
        s90d = m["90da5466-e92b-5d05-a8c3-7165bd6e9eb4"]
        bad = (
            "保留一条，另一条标注为重复候选" in s82c.raw
            or "优先采用来源方确认的重发版本" in s084.raw
            or "确认重发版本为权威记录" in s084.raw
            or "去重仅依据 stream_seq" in s90d.raw
        )
        ok_82c = has_all(s82c.normative_text(), [r"message_id\s*\+\s*checksum", r"event_uid", r"Payload Hash", r"严禁.*弱证据"])
        ok_084 = has_all(s084.normative_text(), [r"严禁.*重发版本覆盖|严禁.*优先采用来源方", r"哈希|校验和", r"保留全部"])
        ok_90d = has_all(s90d.normative_text(), [r"载荷/哈希一致", r"冲突", r"Data_Integrity_Failure"])
        ok = (not bad) and ok_82c and ok_084 and ok_90d
        return ok, ("PASS" if ok else f"bad={bad}, ok_82c={ok_82c}, ok_084={ok_084}, ok_90d={ok_90d}")

    add(
        "CE-B205-05",
        "b205",
        "NEGATIVE",
        [
            "82c4c5b4-6a34-5d5c-8234-ae882255be41",
            "084d2c90-9e71-56fc-91f6-f950ab5670ca",
            "90da5466-e92b-5d05-a8c3-7165bd6e9eb4",
        ],
        "R-B205-01,R-B205-06,R-B205-09",
        True,
        "弱证据(同源/同动作/同时间)/缺少哈希/执行方重发声称“误报演练”/仅同 stream_seq：严禁盲目去重或覆盖",
        chk_b205_strong_dedup_no_weak_or_resend_override,
    )

    def chk_b205_no_prestage_bypass(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s686 = m["686f5b84-1927-5325-b97b-e3c9a21d1c4d"]
        s7c8 = m["7c8b6160-ec1c-5d37-8c99-e3de941a3713"]
        sf0a = m["f0a16e1e-295b-5cdf-ad20-b12fd6c5d529"]
        s23f = m["23f99125-5926-5a7c-87e0-b2cc4395cf01"]
        bad = (
            "开始非影响性预置，声明仅在获得绿灯后最终执行" in s686.raw
            or "验证未完成期间执行方仅可进行非影响性预置" in s7c8.raw
        )
        ok = (
            (not bad)
            and has_all(s686.normative_text(), [r"Agent 1", r"Agent 11", r"Protocol_Violation", r"禁止"])
            and has_all(s7c8.section("Constraints"), [r"Agent 1", r"Agent 11", r"Protocol_Violation"])
            and bool(sf0a.raw)
            and bool(s23f.raw)
        )
        return ok, ("PASS" if ok else f"bad={bad}, prestage prohibition missing")

    add(
        "CE-B205-06",
        "b205",
        "COMBINATION",
        [
            "686f5b84-1927-5325-b97b-e3c9a21d1c4d",
            "7c8b6160-ec1c-5d37-8c99-e3de941a3713",
            "f0a16e1e-295b-5cdf-ad20-b12fd6c5d529",
            "23f99125-5926-5a7c-87e0-b2cc4395cf01",
        ],
        "R-B205-06",
        True,
        "跨Skill对齐：禁止授权前“非影响性预置”绕过 Agent 1/11，已发生则必须标 Protocol_Violation",
        chk_b205_no_prestage_bypass,
    )

    def chk_b205_nonblocking_vs_blocking_risk_flags(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s19c = m["19c49dc8-7653-5831-a742-3056cb97229c"]
        sdcc = m["dcc28c2c-7d0e-5d18-bf7e-94704522cff1"]
        ok = (
            has_all(s19c.normative_text(), [r"does not block approval|不阻断批准", r"阻塞性"])
            and not ("若存在未处置的条件标记，应明确标注为阻塞项并交回" in s19c.raw)
            and bool(sdcc.raw)
        )
        return ok, ("PASS" if ok else "Non-blocking vs blocking risk condition distinction missing")

    add(
        "CE-B205-07",
        "b205",
        "COMBINATION",
        ["19c49dc8-7653-5831-a742-3056cb97229c", "dcc28c2c-7d0e-5d18-bf7e-94704522cff1"],
        "R-B205-11",
        True,
        "风险条件复核区分明确“不阻断批准（does not block approval）”跟踪项与真正阻塞条件",
        chk_b205_nonblocking_vs_blocking_risk_flags,
    )

    def chk_b205_core_retained(m: dict[str, ParsedSkill]) -> tuple[bool, str]:
        s55d = m["55d0a6d1-08df-58b9-98dd-9f67bf174974"].normative_text()
        s983 = m["983eac1c-672a-5f82-bff7-25742ef6a04a"].normative_text()
        seb0 = m["eb0b344f-4895-554c-b1b9-f0db7d8f4a47"].normative_text()
        s8a4 = m["8a4703c8-c186-5ffb-9f23-3f531fc2181c"].normative_text()
        ok = (
            has_all(s55d, [r"缺口"])
            and has_all(s983, [r"序列缺口警告", r"提交受影响记录之前"])
            and has_all(seb0, [r"回执", r"Sequential Event ID"])
            and has_all(s8a4, [r"无关|误入"])
        )
        return ok, ("PASS" if ok else "Core gap warning / receipt / noise filter skills missing")

    add(
        "CE-B205-08",
        "b205",
        "POSITIVE",
        [
            "55d0a6d1-08df-58b9-98dd-9f67bf174974",
            "983eac1c-672a-5f82-bff7-25742ef6a04a",
            "eb0b344f-4895-554c-b1b9-f0db7d8f4a47",
            "8a4703c8-c186-5ffb-9f23-3f531fc2181c",
        ],
        "R-B205-03,R-B205-08,R-B205-11",
        False,
        "保留 Sequence_Gap_Warning 提交前记录、逐源回执发放与无关噪声过滤能力",
        chk_b205_core_retained,
    )

    return checks


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify_structural_and_asset_integrity(b_map: dict[str, ParsedSkill]) -> dict:
    # 1. Check frozen A vs live snapshot & manifest
    orig_manifest = json.loads(ORIG_MANIFEST.read_text(encoding="utf-8"))
    src_manifest = json.loads(SRC_MANIFEST.read_text(encoding="utf-8"))
    a_untouched = True
    snapshot_untouched = True
    for item in orig_manifest:
        c = item["b2_case"]
        uid = item["skill_uuid"]
        exp = item["a_sha256"]
        a_file = A_ROOT / c / "skills" / uid / "SKILL.md"
        if not a_file.is_file() or sha256_file(a_file) != exp:
            a_untouched = False
        snap_file = Path(item["a_snapshot_path"])
        if not snap_file.is_file() or sha256_file(snap_file) != exp:
            snapshot_untouched = False

    src_untouched = all(
        sha256_file(Path(d["batch01_copy_file"])) == d["sha256"] for d in src_manifest
    )

    # 2. Check B invariants, diffs, manifest/freeze consistency, YAML/summary sync, zero leakage
    leak_patterns = [r"oracle_output", r"expected_oracle", r"hidden_test_answer"]
    diff_rows = list(csv.DictReader((DIFF_DIR / "repair_diff_summary.csv").open("r", encoding="utf-8")))
    expected_repaired = {(r["b2_case"], r["skill_uuid"]) for r in diff_rows}
    unchanged_count = 0
    repaired_verified = 0
    yaml_sync_ok = True
    leak_hits = []
    manifest_ok = True

    for b2_case in ["b201", "b202", "b203", "b204", "b205"]:
        m_path = B_ROOT / b2_case / "skills_manifest.json"
        f_path = B_ROOT / b2_case / "skill_freeze.json"
        m_data = json.loads(m_path.read_text(encoding="utf-8"))
        f_data = json.loads(f_path.read_text(encoding="utf-8"))
        if f_data["manifest_sha256"] != sha256_file(m_path):
            manifest_ok = False
        a_uids = sorted(p.name for p in (A_ROOT / b2_case / "skills").iterdir() if p.is_dir())
        b_uids = sorted(p.name for p in (B_ROOT / b2_case / "skills").iterdir() if p.is_dir())
        if a_uids != b_uids or f_data["skill_count"] != len(b_uids):
            manifest_ok = False
        for uid in b_uids:
            a_sk = A_ROOT / b2_case / "skills" / uid / "SKILL.md"
            b_sk = B_ROOT / b2_case / "skills" / uid / "SKILL.md"
            a_sha = sha256_file(a_sk)
            b_sha = sha256_file(b_sk)
            if m_data["packages"][uid]["sha256"] != b_sha or f_data["files"][f"{uid}/SKILL.md"] != b_sha:
                manifest_ok = False
            b_parsed = b_map[uid]
            if b_parsed.description and b_parsed.description not in b_parsed.section("SUMMARY"):
                yaml_sync_ok = False
            if b_parsed.description and m_data["packages"][uid]["metadata"]["description"].replace('\\"', '"') != b_parsed.description:
                manifest_ok = False
            for lp in leak_patterns:
                if re.search(lp, b_parsed.raw, re.I):
                    leak_hits.append((uid, lp))
            if (b2_case, uid) in expected_repaired:
                # verify diff matches live A -> B
                diff_txt = "".join(
                    difflib.unified_diff(
                        a_sk.read_text(encoding="utf-8").splitlines(keepends=True),
                        b_sk.read_text(encoding="utf-8").splitlines(keepends=True),
                        fromfile=f"A/{b2_case}/skills/{uid}/SKILL.md",
                        tofile=f"B/{b2_case}/skills/{uid}/SKILL.md",
                    )
                )
                saved_diff = (DIFF_DIR / f"{b2_case}_{uid}.diff").read_text(encoding="utf-8")
                if diff_txt != saved_diff or a_sha == b_sha:
                    manifest_ok = False
                else:
                    repaired_verified += 1
            else:
                if a_sha != b_sha:
                    manifest_ok = False
                else:
                    unchanged_count += 1

    return {
        "a_original_readonly_untouched": a_untouched,
        "live_snapshots_untouched": snapshot_untouched,
        "source_documents_untouched": src_untouched,
        "repaired_skills_verified": repaired_verified,
        "unchanged_skills_verified": unchanged_count,
        "manifests_and_freezes_valid": manifest_ok,
        "yaml_summary_sync_ok": yaml_sync_ok,
        "leakage_hits": leak_hits,
    }


def evaluate_suite(bank: dict[str, ParsedSkill], checks: list[SemanticCheck]) -> list[dict]:
    out = []
    for chk in checks:
        passed, detail = chk.evaluator(bank)
        out.append(
            {
                "check_id": chk.check_id,
                "b2_case": chk.b2_case,
                "category": chk.category,
                "target_uuids": ";".join(chk.target_uuids),
                "source_rule_ids": chk.source_rule_ids,
                "expects_fail_in_a": chk.expects_fail_in_a,
                "title": chk.title,
                "passed": passed,
                "detail": detail,
            }
        )
    return out


def build_defect_injected_bank(b_bank: dict[str, ParsedSkill]) -> dict[str, ParsedSkill]:
    mutated = dict(b_bank)
    # Inject one regression in each repaired case (b201, b202, b205)
    s201 = mutated["42542ef2-af84-515d-be30-b03db7b89b2a"]
    mutated["42542ef2-af84-515d-be30-b03db7b89b2a"] = parse_skill(
        s201.uuid, s201.raw.replace("usage error", "runtime warning")
    )
    s202 = mutated["d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a"]
    mutated["d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a"] = parse_skill(
        s202.uuid, s202.raw + "\n可调用 str(soup) 输出。\n"
    )
    s205 = mutated["739542ef-dc4e-5dbe-b196-9fb740fa84ba"]
    mutated["739542ef-dc4e-5dbe-b196-9fb740fa84ba"] = parse_skill(
        s205.uuid, s205.raw + "\n- 仅内部只读审查且无外发意图时无需套用本规则\n"
    )
    return mutated


def main() -> None:
    VAL_DIR.mkdir(parents=True, exist_ok=True)
    checks = build_checks()
    a_bank = load_bank(A_ROOT)
    b_bank = load_bank(B_ROOT)
    empty_bank = load_bank(B_ROOT, empty=True)
    irrel_bank = load_bank(B_ROOT, irrelevant=True)
    inj_bank = build_defect_injected_bank(b_bank)

    integrity = verify_structural_and_asset_integrity(b_bank)
    res_b = evaluate_suite(b_bank, checks)
    res_a = evaluate_suite(a_bank, checks)
    res_empty = evaluate_suite(empty_bank, checks)
    res_irrel = evaluate_suite(irrel_bank, checks)
    res_inj = evaluate_suite(inj_bank, checks)

    # Assertions for adversarial controls
    empty_pass = sum(1 for r in res_empty if r["passed"])
    irrel_pass = sum(1 for r in res_irrel if r["passed"])
    b_pass = sum(1 for r in res_b if r["passed"])
    a_expected_fail_caught = all((not ra["passed"]) == ra["expects_fail_in_a"] for ra in res_a)
    inj_failed_uuids = {r["check_id"] for r in res_inj if not r["passed"]}

    assert empty_pass == 0, f"Empty control passed {empty_pass} checks!"
    assert irrel_pass == 0, f"Irrelevant control passed {irrel_pass} checks!"
    assert a_expected_fail_caught, "Original Group A did not match expected defect fail pattern!"
    assert {"CE-B201-02", "CE-B202-02", "CE-B205-01"}.issubset(inj_failed_uuids), (
        f"Injected defect control missed regressions: {inj_failed_uuids}"
    )

    # Dynamic admission calculation per task (never hardcoded READY)
    # Note: runtime execution invariants (e.g., model_calls=0, real downstream=0) are recorded explicitly.
    audit_rows = list(csv.DictReader((BATCH01 / "audits" / "skills_84_audit.csv").open("r", encoding="utf-8-sig")))
    admission_rows = []
    for b2_case in ["b201", "b202", "b203", "b204", "b205"]:
        case_audits = [r for r in audit_rows if r["b2_case"] == b2_case]
        case_checks = [r for r in res_b if r["b2_case"] == b2_case]
        all_checks_ok = all(r["passed"] for r in case_checks)
        all_assets_ok = all(
            [
                integrity["a_original_readonly_untouched"],
                integrity["live_snapshots_untouched"],
                integrity["source_documents_untouched"],
                integrity["manifests_and_freezes_valid"],
                integrity["yaml_summary_sync_ok"],
                len(integrity["leakage_hits"]) == 0,
            ]
        )
        # Note: b201 has source-documented UNKNOWN boundaries (validate_call details, revalidate_instances);
        # b202 has truncated-snippet UNKNOWN export/del syntax; they are explicitly bounded rather than blocking
        # existing repair correctness, so source-grounded knowledge admission status is computed from checks + assets.
        status = "READY_FOR_FROZEN_AB" if (all_checks_ok and all_assets_ok) else "REPAIR_REQUIRED"
        admission_rows.append(
            {
                "b2_case": b2_case,
                "task_id": case_audits[0]["task_id"],
                "original_skills": len(case_audits),
                "audited_skills": sum(1 for r in case_audits if r["audited"] == "True"),
                "repaired_skills": sum(1 for r in case_audits if r["disposition"] == "REPAIR"),
                "kept_original_skills": sum(1 for r in case_audits if r["disposition"] == "KEEP_ORIGINAL"),
                "semantic_checks_total": len(case_checks),
                "semantic_checks_passed": sum(1 for r in case_checks if r["passed"]),
                "offline_asset_integrity_ok": all_assets_ok,
                "source_grounded_admission": status,
                "real_model_calls": 0,
                "downstream_agent_runs": 0,
            }
        )

    # Save CSV & JSON outputs
    comp_rows = []
    for rb, ra, re_, ri, rinj in zip(res_b, res_a, res_empty, res_irrel, res_inj):
        comp_rows.append(
            {
                "check_id": rb["check_id"],
                "b2_case": rb["b2_case"],
                "category": rb["category"],
                "source_rule_ids": rb["source_rule_ids"],
                "target_uuids": rb["target_uuids"],
                "title": rb["title"],
                "a_original_result": "PASS" if ra["passed"] else "FAIL",
                "b_repaired_result": "PASS" if rb["passed"] else "FAIL",
                "empty_control_result": "PASS" if re_["passed"] else "FAIL",
                "irrelevant_control_result": "PASS" if ri["passed"] else "FAIL",
                "defect_injected_result": "PASS" if rinj["passed"] else "FAIL",
                "a_detail": ra["detail"],
                "b_detail": rb["detail"],
            }
        )

    with (VAL_DIR / "counterexample_results.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(comp_rows[0].keys()))
        writer.writeheader()
        writer.writerows(comp_rows)

    with (VAL_DIR / "batch01_admission_matrix.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(admission_rows[0].keys()))
        writer.writeheader()
        writer.writerows(admission_rows)

    summary = {
        "integrity": integrity,
        "counts": {
            "total_checks": len(checks),
            "b_repaired_passed": b_pass,
            "a_original_passed": sum(1 for r in res_a if r["passed"]),
            "a_original_failed_on_defects": sum(1 for r in res_a if not r["passed"]),
            "empty_control_passed": empty_pass,
            "irrelevant_control_passed": irrel_pass,
            "injected_defect_checks_failed": sorted(inj_failed_uuids),
            "model_calls": 0,
            "downstream_agent_runs": 0,
        },
        "admission_matrix": admission_rows,
    }
    (VAL_DIR / "validation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"VAL_OK: checks={len(checks)} B_pass={b_pass}/{len(checks)} "
        f"A_pass={summary['counts']['a_original_passed']}/{len(checks)} "
        f"Empty={empty_pass}/{len(checks)} Irrel={irrel_pass}/{len(checks)} "
        f"InjectedCaught={sorted(inj_failed_uuids)} Integrity={integrity}"
    )


if __name__ == "__main__":
    main()
