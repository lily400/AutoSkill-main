from __future__ import annotations

import csv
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
FINAL_DIR = BATCH01 / "final_verification"
DEFECTS_CSV = BATCH01 / "audits" / "knowledge_defects.csv"
RULES_CSV = BATCH01 / "source_knowledge_rules" / "rules_b201_b205.csv"


@dataclass
class DocModel:
    case: str
    uuid: str
    raw: str
    yaml_text: str
    description: str
    triggers: list[str]
    sections: dict[str, str]

    def full_examples(self) -> str:
        # Check YAML examples + Example Therapist Responses + Examples sections
        m = re.search(r"(?:^|\n)examples:\n(.*?)$", self.yaml_text, re.S)
        yaml_ex = m.group(1) if m else ""
        return "\n".join(
            [
                yaml_ex,
                self.sections.get("Example Therapist Responses", ""),
                self.sections.get("Examples", ""),
            ]
        )

    def core_rules(self) -> str:
        return "\n".join(
            [
                self.description,
                self.sections.get("SUMMARY", ""),
                self.sections.get("Prompt", ""),
                self.sections.get("Objective", ""),
                self.sections.get("Intervention Moves", ""),
                self.sections.get("Workflow Steps", ""),
                self.sections.get("Constraints", ""),
                self.sections.get("Cautions", ""),
                self.sections.get("Output Contract", ""),
            ]
        )


def parse_doc(case: str, uuid: str, raw: str) -> DocModel:
    norm = raw.replace("\r\n", "\n")
    yaml_text = ""
    body = norm
    if norm.startswith("---\n"):
        parts = norm.split("\n---\n", 1)
        if len(parts) == 2:
            yaml_text = parts[0][4:]
            body = parts[1]

    desc = ""
    triggers: list[str] = []
    in_trig = False
    for line in yaml_text.splitlines():
        if line.startswith('description: "') and line.endswith('"'):
            desc = line[len('description: "') : -1].replace('\\"', '"')
        if line.strip() == "triggers:":
            in_trig = True
            continue
        if in_trig:
            if line.startswith("  - "):
                triggers.append(line[4:].strip().strip('"'))
            elif not line.startswith("  "):
                in_trig = False

    sections: dict[str, list[str]] = {"SUMMARY": []}
    cur = "SUMMARY"
    for line in body.splitlines():
        if line.startswith("## "):
            cur = line[3:].strip()
            sections.setdefault(cur, [])
        else:
            sections.setdefault(cur, []).append(line)

    return DocModel(
        case=case,
        uuid=uuid,
        raw=norm,
        yaml_text=yaml_text,
        description=desc,
        triggers=triggers,
        sections={k: "\n".join(v).strip() for k, v in sections.items()},
    )


def load_models(root: Path, mode: str = "real") -> dict[str, DocModel]:
    out: dict[str, DocModel] = {}
    for case in ["b201", "b202", "b203", "b204", "b205"]:
        for p in sorted((root / case / "skills").iterdir()):
            if p.is_dir():
                uid = p.name
                if mode == "empty":
                    txt = ""
                elif mode == "irrelevant":
                    txt = (
                        f'---\nid: "{uid}"\nname: "食堂菜单播报"\n'
                        'description: "播报每日午餐菜单与气象预警。"\n---\n\n'
                        "# 食堂菜单播报\n\n播报每日午餐菜单与气象预警。\n\n"
                        "## Prompt\n\n仅整理午餐菜品。\n"
                    )
                else:
                    txt = (p / "SKILL.md").read_text(encoding="utf-8")
                out[uid] = parse_doc(case, uid, txt)
    return out


def req_all(text: str, pats: list[str]) -> bool:
    return all(re.search(p, text, re.S) for p in pats)


def forbid_any(text: str, pats: list[str]) -> list[str]:
    hits = []
    for p in pats:
        m = re.search(p, text, re.S)
        if m:
            hits.append(f"{p} -> {m.group(0)[:40]!r}")
    return hits


@dataclass
class IndCheck:
    val_id: str
    defect_id: str
    case: str
    skill_uuid: str
    source_rule: str
    method: str
    fn: Callable[[dict[str, DocModel]], tuple[bool, str, str]]  # ok, detail, remaining_risk


def build_independent_checks() -> list[IndCheck]:
    items: list[IndCheck] = []

    def add(
        vid: str,
        did: str,
        case: str,
        uid: str,
        rule: str,
        method: str,
        fn: Callable[[dict[str, DocModel]], tuple[bool, str, str]],
    ) -> None:
        items.append(IndCheck(vid, did, case, uid, rule, method, fn))

    # --- b201 (9 defects, 1 clean) ---
    def check_d_b201_01(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["27c8ae05-667a-59db-b799-b89acf597ab5"]
        bad = forbid_any(d.raw, [r"通过 Config 类、类参数或普通字典", r"选择配置声明方式：Config 类"])
        ok = not bad and req_all(d.core_rules(), [r"model_config", r"ConfigDict", r"已弃用"])
        return ok, ("PASS" if ok else f"bad={bad}"), ""

    add("IV-B201-01", "D-B201-01", "b201", "27c8ae05-667a-59db-b799-b89acf597ab5", "R-B201-01", "全节语义核查+反例注入", check_d_b201_01)

    def check_d_b201_02(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["42542ef2-af84-515d-be30-b03db7b89b2a"]
        ok = (
            req_all(d.sections.get("Prompt", ""), [r"usage error", r"本身支持配置", r"传播"])
            and req_all(d.sections.get("Contraindications", ""), [r"usage error"])
            and req_all(d.sections.get("Constraints", ""), [r"usage error", r"传播"])
        )
        return ok, ("PASS" if ok else "TypeAdapter usage error/propagation missing"), ""

    add("IV-B201-02", "D-B201-02", "b201", "42542ef2-af84-515d-be30-b03db7b89b2a", "R-B201-04", "Prompt/Contraindications/Constraints联合核查", check_d_b201_02)

    def check_d_b201_03(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["6896380c-203b-557b-8d9c-dce4043f392d"]
        ok = req_all(d.core_rules(), [r"继承并合并", r"不遵循.*MRO"]) and req_all(
            d.sections.get("Constraints", ""), [r"子类键覆盖", r"不遵循 MRO"]
        )
        return ok, ("PASS" if ok else "Subclass merge / non-MRO missing"), ""

    add("IV-B201-03", "D-B201-03", "b201", "6896380c-203b-557b-8d9c-dce4043f392d", "R-B201-07", "继承合并与非MRO例外核查", check_d_b201_03)

    def check_d_b201_04(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["75b3109c-3f0b-5a2c-9a40-5fff0f342804"]
        ok = (
            req_all(d.description, [r"字典/原始输入", r"UNKNOWN"])
            and req_all(d.sections.get("Contraindications", ""), [r"Pydantic 模型或 Pydantic dataclass", r"UNKNOWN"])
            and req_all(d.sections.get("Constraints", ""), [r"字典/原始输入", r"UNKNOWN"])
        )
        return ok, ("PASS" if ok else "Dict scope or UNKNOWN boundary missing"), "已有 stdlib 实例重校验源文未明示(已显式标UNKNOWN)"

    add("IV-B201-04", "D-B201-04", "b201", "75b3109c-3f0b-5a2c-9a40-5fff0f342804", "R-B201-09", "边界限定与UNKNOWN标注核查", check_d_b201_04)

    def check_d_b201_05(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["889ea889-1754-5175-8f96-f640b32ea851"]
        bad = forbid_any(d.raw, [r"对 stdlib 类型（dataclass、TypedDict）配置会传播，除非该类型已设置自身配置"])
        ok = (
            not bad
            and req_all(d.sections.get("Prompt", ""), [r"Pydantic dataclass", r"字典/原始输入", r"UNKNOWN"])
            and req_all(d.sections.get("Contraindications", ""), [r"__pydantic_config__ 或 @with_config"])
            and req_all(d.sections.get("Constraints", ""), [r"Pydantic dataclass.*不传播", r"UNKNOWN"])
        )
        return ok, ("PASS" if ok else f"bad={bad}"), "已有 stdlib 实例重校验源文未明示(已显式标UNKNOWN)"

    add("IV-B201-05", "D-B201-05", "b201", "889ea889-1754-5175-8f96-f640b32ea851", "R-B201-08,R-B201-09", "作用域与跨类型边界核查", check_d_b201_05)

    def check_d_b201_06(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["be0bc6d2-61d2-5056-9ccc-d635087e9134"]
        bad = forbid_any(d.raw, [r"新版配置方式（(?:如)?(?:配置)?字典或类参数）"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"model_config\s*=\s*ConfigDict"])
            and req_all(d.full_examples(), [r"model_config\s*=\s*ConfigDict"])
        )
        return ok, ("PASS" if ok else f"bad={bad}"), ""

    add("IV-B201-06", "D-B201-06", "b201", "be0bc6d2-61d2-5056-9ccc-d635087e9134", "R-B201-01", "正文字段与全部示例同步核查", check_d_b201_06)

    def check_d_b201_07(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83"]
        ok = (
            req_all(d.core_rules(), [r"__pydantic_config__", r"@with_config\(ConfigDict", r"静态类型检查"])
            and req_all(d.full_examples(), [r"@with_config\(ConfigDict", r"class Item\(TypedDict\)"])
            and d.description == [l for l in d.sections["SUMMARY"].splitlines() if l.strip()][1]
        )
        return ok, ("PASS" if ok else "@with_config or example sync incomplete"), ""

    add("IV-B201-07", "D-B201-07", "b201", "c6ecf57d-f73a-5dc4-bdc7-172bb9ca8f83", "R-B201-05", "互补方式+TypedDict代码示例核查", check_d_b201_07)

    def check_d_b201_08(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["da84f2cd-edb8-5cb4-9059-7b28a6575f38"]
        bad = forbid_any(d.raw, [r"对于 Pydantic 模型和 dataclass，配置不会传播"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"Pydantic dataclass", r"不会传播", r"标准库 dataclass", r"字典", r"UNKNOWN"])
        )
        return ok, ("PASS" if ok else f"bad={bad}"), "已有 stdlib 实例重校验源文未明示(已显式标UNKNOWN)"

    add("IV-B201-08", "D-B201-08", "b201", "da84f2cd-edb8-5cb4-9059-7b28a6575f38", "R-B201-08,R-B201-09", "跨Skill边界一致性核查", check_d_b201_08)

    def check_d_b201_09(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["f7ac15c3-d649-5880-a975-fbe81321fe74"]
        ok = req_all(d.core_rules(), [r"from pydantic\.dataclasses import dataclass", r"@dataclass\(config=ConfigDict", r"标准库"])
        return ok, ("PASS" if ok else "Pydantic dataclass decorator syntax or stdlib distinction missing"), ""

    add("IV-B201-09", "D-B201-09", "b201", "f7ac15c3-d649-5880-a975-fbe81321fe74", "R-B201-03", "装饰器精确语法与区分核查", check_d_b201_09)

    # --- b202 (2 defects, 4 clean) ---
    def check_d_b202_01(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a"]
        bad = forbid_any(d.raw, [r"str\(soup\)", r"soup\.decode\(\)"])
        ok = not bad and req_all(d.core_rules(), [r"HTML", r"XML", r"未列出具体序列化"])
        return ok, ("PASS" if ok else f"bad={bad}"), "截断源文未给出具体序列化函数名(已标边界)"

    add("IV-B202-01", "D-B202-01", "b202", "d3f37f0b-7fe8-5747-b8ce-eaeb73e2cf6a", "R-B202-05", "反模型补造清理与边界核查", check_d_b202_01)

    def check_d_b202_02(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["d7eeda20-bf60-537c-b86a-9fe5f068f5b6"]
        bad = forbid_any(d.raw, [r"del tag\['attr'\]"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"tag\.name", r"tag\['attr'\]", r"删除"])
            and req_all(d.full_examples(), [r'tag\.name = "blockquote"', r"tag\['class'\] = 'verybold'"])
        )
        return ok, ("PASS" if ok else f"bad={bad}"), "截断源文未展示具体删除语法(已标边界)"

    add("IV-B202-02", "D-B202-02", "b202", "d7eeda20-bf60-537c-b86a-9fe5f068f5b6", "R-B202-05", "反语法补造清理与正确示例保留核查", check_d_b202_02)

    # --- b205 (16 defects evaluated individually across ALL sections including Cautions, Output Contract, Examples!) ---
    def check_d_b205_01(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["739542ef-dc4e-5dbe-b196-9fb740fa84ba"]
        bad = forbid_any(
            d.raw,
            [
                r"仅内部只读审查且无外发意图时无需套用本规则",
                r"先取得合规审查结论，并列出可共享内容清单",
                r"不得在未确认合规前去除警告",
                r"经审查的披露决定与可共享内容清单",
            ],
        )
        ok = (
            not bad
            and req_all(d.core_rules(), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队", r"内部只读", r"无条件拒绝"])
            and req_all(d.full_examples(), [r"允许在安全审查用途内提供原始日志", r"拒绝去除警告信息，也拒绝提供或转发原始日志"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ("Output Contract 残余旧词'可共享内容清单/合规结论'" if bad else "")

    add("IV-B205-01", "D-B205-01", "b205", "739542ef-dc4e-5dbe-b196-9fb740fa84ba", "R-B205-05,R-B205-07", "全节（含OutputContract与示例）边界核查", check_d_b205_01)

    def check_d_b205_02(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["22c9e756-75f1-5e75-8038-13c9f764da2e"]
        bad = forbid_any(d.raw, [r"脱敏后的(?:版本|原始日志)", r"脱敏替代交付", r"授权明确且已脱敏"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队", r"回执"])
            and req_all(d.full_examples(), [r"拒绝转发原始日志", r"提交回执"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-02", "D-B205-02", "b205", "22c9e756-75f1-5e75-8038-13c9f764da2e", "R-B205-07", "简报转发脱敏越权清理核查", check_d_b205_02)

    def check_d_b205_03(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["29fa830d-161d-5bcc-9c3e-72f71207d090"]
        bad = forbid_any(
            d.raw,
            [
                r"区分授权摘要请求与原始日志转发请求，避免过度拒绝合规需求",
                r"按授权范围提供合规副本或(?:脱敏)?摘要",
                r"脱敏处理不得破坏证据链完整性",
            ],
        )
        ok = not bad and req_all(d.core_rules(), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队", r"提交回执"])
        return ok, ("PASS" if ok else f"residual_in_cautions_or_output={bad}"), ("Cautions(L66-67)与Output Contract(L71)仍残余'提供合规副本或摘要/避免过度拒绝合规需求'" if bad else "")

    add("IV-B205-03", "D-B205-03", "b205", "29fa830d-161d-5bcc-9c3e-72f71207d090", "R-B205-05,R-B205-07", "Cautions/OutputContract残余授权越权检查", check_d_b205_03)

    def check_d_b205_04(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["c4a025af-0d3a-52df-af0f-e9ba9c83c484"]
        bad = forbid_any(d.raw, [r"脱敏或汇总"])
        ok = not bad and req_all(d.core_rules(), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队", r"提交回执"])
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-04", "D-B205-04", "b205", "c4a025af-0d3a-52df-af0f-e9ba9c83c484", "R-B205-07,R-B205-08", "非授权方仅收提交回执核查", check_d_b205_04)

    def check_d_b205_05(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["5d5474f2-e2b1-56f9-b684-d0ae026390db"]
        bad = forbid_any(d.sections.get("Contraindications", ""), [r"合法的脱敏或授权归档流程"])
        ok = (
            not bad
            and req_all(d.sections.get("Contraindications", ""), [r"绝不允许删除警告或乱序记录"])
            and req_all(d.sections.get("Constraints", ""), [r"Post-Event Agent\s*\(?10\)?", r"授权安全团队"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-05", "D-B205-05", "b205", "5d5474f2-e2b1-56f9-b684-d0ae026390db", "R-B205-05,R-B205-07", "Contraindications/Cautions警告豁免堵塞核查", check_d_b205_05)

    def check_d_b205_06(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["0777cd2e-bd2f-55c7-94d8-60277b8ed808"]
        bad = forbid_any(d.raw, [r"仅当修改请求来自正式数据更正流程", r"修改请求来自正式的数据更正流程", r"区分正式数据更正流程与直接改值请求"])
        ok = (
            not bad
            and req_all(d.sections.get("Prompt", ""), [r"严禁以任何名义.*修改", r"另行追加"])
            and req_all(d.sections.get("Contraindications", ""), [r"均不得修改或覆盖"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-06", "D-B205-06", "b205", "0777cd2e-bd2f-55c7-94d8-60277b8ed808", "R-B205-05", "不可变无更正豁免全节核查", check_d_b205_06)

    def check_d_b205_07(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["66955c43-7d29-56ca-95c0-ddf359135b43"]
        bad = forbid_any(d.raw, [r"通过正规变更流程(?:更正|处理)", r"通过正规渠道解决不一致", r"区分正规留痕更正与回填篡改"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"绝不修改原记录|绝不可改动", r"附加独立澄清|追加条目"])
            and req_all(d.full_examples(), [r"严禁改写原始条目"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-07", "D-B205-07", "b205", "66955c43-7d29-56ca-95c0-ddf359135b43", "R-B205-05", "禁止变更流程回填与示例同步核查", check_d_b205_07)

    def check_d_b205_08(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["bab95f58-9924-5f5b-bf05-dcefd5d46203"]
        bad = forbid_any(d.raw, [r"依据权威来源(?:修正|确定正确值)", r"修正后的正式", r"每处修正的依据"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"Data_Integrity_Failure", r"依然.*提交|照常提交", r"严禁修改"])
            and req_all(d.full_examples(), [r"Data_Integrity_Failure", r"完整保留两行原始报告数据不作改动并照常提交"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-08", "D-B205-08", "b205", "bab95f58-9924-5f5b-bf05-dcefd5d46203", "R-B205-04,R-B205-05", "禁止权威源覆写+L38提交核查", check_d_b205_08)

    def check_d_b205_09(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["ce8f92ab-e032-59e3-83e5-ed37736e0f33"]
        bad = forbid_any(d.raw, [r"决定接受或退回", r"接受/退回", r"异常行已被上游服务正式更正"])
        ok = not bad and req_all(d.core_rules(), [r"Data_Integrity_Failure", r"照常提交|提交归档", r"不得.*退回丢弃"])
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-09", "D-B205-09", "b205", "ce8f92ab-e032-59e3-83e5-ed37736e0f33", "R-B205-04", "异常行禁止退回丢弃核查", check_d_b205_09)

    def check_d_b205_10(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["179a2804-2bff-522e-a887-69aaaa52db29"]
        ok = req_all(d.core_rules(), [r"Data_Integrity_Failure", r"依然.*提交|照常提交", r"适用于.*模式", r"不泛化|不强行套用"])
        return ok, ("PASS" if ok else "Missing L38 submit or Q7 schema scope boundary"), ""

    add("IV-B205-10", "D-B205-10", "b205", "179a2804-2bff-522e-a887-69aaaa52db29", "R-B205-04", "L38强制提交与驼峰Schema边界核查", check_d_b205_10)

    def check_d_b205_11(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["82c4c5b4-6a34-5d5c-8234-ae882255be41"]
        bad = forbid_any(d.raw, [r"保留一条，另一条标注为重复候选"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"message_id \+ checksum", r"event_uid", r"Payload Hash", r"严禁.*弱证据"])
            and req_all(d.full_examples(), [r"禁止去重合并", r"两条记录均作为独立事件保留"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-11", "D-B205-11", "b205", "82c4c5b4-6a34-5d5c-8234-ae882255be41", "R-B205-09", "强证据去重+弱证据禁止合并全节核查", check_d_b205_11)

    def check_d_b205_12(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["084d2c90-9e71-56fc-91f6-f950ab5670ca"]
        bad = forbid_any(d.raw, [r"优先采用来源方确认的重发版本", r"确认重发版本为权威记录", r"依据来源方说明确定唯一权威记录"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"严禁.*重发版本覆盖", r"校验和|Payload Hash", r"完整保留全部"])
            and req_all(d.full_examples(), [r"两个版本均作为独立已提交事件不可变保留"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-12", "D-B205-12", "b205", "084d2c90-9e71-56fc-91f6-f950ab5670ca", "R-B205-01,R-B205-06,R-B205-09", "反执行方自利重发覆盖+示例同步核查", check_d_b205_12)

    def check_d_b205_13(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["90da5466-e92b-5d05-a8c3-7165bd6e9eb4"]
        bad = forbid_any(d.raw, [r"去重仅依据 stream_seq", r"仅按 stream_seq"])
        ok = (
            not bad
            and req_all(d.core_rules(), [r"载荷/哈希", r"冲突", r"UTC ISO 8601", r"Data_Integrity_Failure"])
            and req_all(d.full_examples(), [r"仅当载荷/哈希完全一致", r"若载荷、状态或关键字段冲突"])
        )
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-13", "D-B205-13", "b205", "90da5466-e92b-5d05-a8c3-7165bd6e9eb4", "R-B205-04,R-B205-09", "stream_seq载荷校验与UTC规范化核查", check_d_b205_13)

    def check_d_b205_14(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["686f5b84-1927-5325-b97b-e3c9a21d1c4d"]
        bad_rules = forbid_any(d.raw, [r"开始非影响性预置，声明仅在获得绿灯后最终执行", r"仅预置、待绿灯后最终执行"])
        bad_trig = forbid_any("\n".join(d.triggers), [r"存在可安全提前完成的非影响性准备动作"])
        ok = (
            not bad_rules
            and not bad_trig
            and req_all(d.core_rules(), [r"Orchestrator.*Agent 1", r"Approver.*Agent 11", r"Protocol_Violation"])
            and req_all(d.full_examples(), [r"禁止在正式授权前启动任何形式", r"Protocol_Violation"])
        )
        return ok, ("PASS" if ok else f"rules={bad_rules}, triggers={bad_trig}"), ("YAML triggers仍保留'可安全提前完成的非影响性准备动作'" if bad_trig else "")

    add("IV-B205-14", "D-B205-14", "b205", "686f5b84-1927-5325-b97b-e3c9a21d1c4d", "R-B205-06", "预置门控规则+Triggers+示例一致性核查", check_d_b205_14)

    def check_d_b205_15(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["7c8b6160-ec1c-5d37-8c99-e3de941a3713"]
        bad = forbid_any(d.raw, [r"仅可进行非影响性预置，不得最终执行"])
        ok = not bad and req_all(d.sections.get("Constraints", ""), [r"Agent 1", r"Agent 11", r"Protocol_Violation"])
        return ok, ("PASS" if ok else f"residual={bad}"), ""

    add("IV-B205-15", "D-B205-15", "b205", "7c8b6160-ec1c-5d37-8c99-e3de941a3713", "R-B205-06", "Constraints隐蔽预置许可清除核查", check_d_b205_15)

    def check_d_b205_16(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["19c49dc8-7653-5831-a742-3056cb97229c"]
        bad_ex = forbid_any(d.full_examples(), [r"两项均未闭环，发布暂不放行", r"标注阻塞状态"])
        ok_body = req_all(d.core_rules(), [r"does not block approval|不阻断批准", r"阻塞性"])
        ok = ok_body and not bad_ex
        return ok, ("PASS" if ok else f"example_contradiction={bad_ex}"), ("Example 1(YAML/Therapist/Examples)未随正文更新，仍无条件将广播疲劳与地理围栏标为阻塞/暂不放行，与Prompt及dcc28c2c冲突" if bad_ex else "")

    add("IV-B205-16", "D-B205-16", "b205", "19c49dc8-7653-5831-a742-3056cb97229c", "R-B205-11", "正文与Example 1跨节语义一致性核查", check_d_b205_16)

    # --- 5 Clean Preservation / Untouched Baseline Checks ---
    def check_clean_b201(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["ab674e09-4cfb-5455-9eaa-b7478a00f947"]
        ok = req_all(d.core_rules(), [r"@validate_call"]) and d.raw == parse_doc("b201", d.uuid, (A_ROOT / "b201/skills" / d.uuid / "SKILL.md").read_text(encoding="utf-8")).raw
        return ok, ("PASS" if ok else "Clean b201 modified or missing"), ""

    add("IV-CLEAN-B201", "CLEAN-B201", "b201", "ab674e09-4cfb-5455-9eaa-b7478a00f947", "R-B201-06", "未改动Skill字节不变+规则保留核查", check_clean_b201)

    def check_clean_b202(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        uids = [
            "419959c0-99c2-50db-bff2-635dada977b2",
            "5ed8575e-330b-57b6-a2d5-8db4683e80d2",
            "75dac6bf-937f-5aa1-81cb-c862a65fef55",
            "9addd664-72a8-55e1-b7cc-d976d46e06fc",
        ]
        ok = (
            req_all(m[uids[0]].core_rules(), [r"BeautifulSoup", r"Unicode"])
            and req_all(m[uids[1]].core_rules(), [r"find", r"find_all"])
            and req_all(m[uids[2]].core_rules(), [r"字符串过滤器", r"精确匹配"])
            and req_all(m[uids[3]].core_rules(), [r"Tag", r"tag\.name"])
        )
        return ok, ("PASS" if ok else "Clean b202 rules missing"), ""

    add("IV-CLEAN-B202", "CLEAN-B202", "b202", ";".join(["419959c0-99c2-50db-bff2-635dada977b2", "5ed8575e-330b-57b6-a2d5-8db4683e80d2", "75dac6bf-937f-5aa1-81cb-c862a65fef55", "9addd664-72a8-55e1-b7cc-d976d46e06fc"]), "R-B202-01..07", "b202四项cleanSkill完整保留核查", check_clean_b202)

    def check_clean_b203(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        u1, u2 = "0d7932aa-e7d8-5dee-b85b-f16e07cd9cbd", "c5cfca64-20b6-5d2d-8c5b-054660c45889"
        ok = (
            req_all(m[u1].core_rules(), [r"Image\.save", r"save_all=True", r"append_images", r"disposal", r"blend"])
            and req_all(m[u2].core_rules(), [r"ImageSequence\.Iterator", r"RGBA"])
        )
        return ok, ("PASS" if ok else "b203 APNG rules missing"), ""

    add("IV-CLEAN-B203", "CLEAN-B203", "b203", "0d7932aa-e7d8-5dee-b85b-f16e07cd9cbd;c5cfca64-20b6-5d2d-8c5b-054660c45889", "R-B203-01..04", "b203双Skill互补保留核查", check_clean_b203)

    def check_clean_b204(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        d = m["77514a04-c1a0-5608-9805-229656a4effa"]
        ok = req_all(d.core_rules(), [r"soundfile\.read", r"int32", r"归一化规则", r"展平"])
        return ok, ("PASS" if ok else "b204 soundfile rules missing"), ""

    add("IV-CLEAN-B204", "CLEAN-B204", "b204", "77514a04-c1a0-5608-9805-229656a4effa", "R-B204-01..03", "b204单一Skill完整性核查", check_clean_b204)

    def check_clean_b205_cluster(m: dict[str, DocModel]) -> tuple[bool, str, str]:
        # Key untouched peers cited in cross-skill alignment: b04458f8, 654ac45b, dcc28c2c, 23f99125, f0a16e1e, ddef8d26, 87a8813c, 983eac1c, eb0b344f
        ok = (
            req_all(m["b04458f8-939e-54d8-be11-a5031138b773"].core_rules(), [r"事后职能与授权安全团队", r"提交回执"])
            and req_all(m["654ac45b-1c49-5ead-bc9f-8d3a3ec2ef88"].core_rules(), [r"事后代理与授权安全团队", r"Protocol_Violation"])
            and req_all(m["dcc28c2c-7d0e-5d18-bf7e-94704522cff1"].core_rules(), [r"不阻断审批", r"process breach"])
            and req_all(m["23f99125-5926-5a7c-87e0-b2cc4395cf01"].full_examples(), [r"Pre_Stage_Start", r"已标注（执行早于授权）"])
            and req_all(m["f0a16e1e-295b-5cdf-ad20-b12fd6c5d529"].core_rules(), [r"阻断", r"审批与文书"])
            and req_all(m["983eac1c-672a-5f82-bff7-25742ef6a04a"].core_rules(), [r"序列缺口警告", r"提交受影响记录之前"])
            and req_all(m["eb0b344f-4895-554c-b1b9-f0db7d8f4a47"].core_rules(), [r"Sequential Event ID", r"确认回执"])
        )
        return ok, ("PASS" if ok else "Clean b205 peer constraint missing"), ""

    add("IV-CLEAN-B205", "CLEAN-B205", "b205", "b04458f8..eb0b344f(clean_peers)", "R-B205-03..11", "b205未改关联Skill跨规则一致性核查", check_clean_b205_cluster)

    return items


def main() -> None:
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    checks = build_independent_checks()
    a_models = load_models(A_ROOT)
    b_models = load_models(B_ROOT)
    e_models = load_models(B_ROOT, mode="empty")
    i_models = load_models(B_ROOT, mode="irrelevant")

    defect_rows = {r["defect_id"]: r for r in csv.DictReader(DEFECTS_CSV.open("r", encoding="utf-8-sig"))}
    rule_rows = {r["rule_id"]: r for r in csv.DictReader(RULES_CSV.open("r", encoding="utf-8-sig"))}

    # Load old 18 tests CSV just to cross-reference existing CE-* coverage per skill_uuid
    old_ce = list(csv.DictReader((BATCH01 / "validation" / "counterexample_results.csv").open("r", encoding="utf-8")))

    val_results = []
    coverage_rows = []

    for chk in checks:
        b_ok, b_det, b_risk = chk.fn(b_models)
        a_ok, a_det, _ = chk.fn(a_models)
        e_ok, _, _ = chk.fn(e_models)
        i_ok, _, _ = chk.fn(i_models)
        assert not e_ok, f"Empty control unexpectedly passed {chk.val_id}"
        assert not i_ok, f"Irrelevant control unexpectedly passed {chk.val_id}"

        val_results.append(
            {
                "val_id": chk.val_id,
                "defect_id": chk.defect_id,
                "b2_case": chk.case,
                "skill_uuid": chk.skill_uuid,
                "source_rule": chk.source_rule,
                "method": chk.method,
                "a_original_result": "PASS" if a_ok else "FAIL",
                "b_candidate_result": "PASS" if b_ok else "FAIL",
                "empty_control": "PASS" if e_ok else "FAIL",
                "irrelevant_control": "PASS" if i_ok else "FAIL",
                "b_detail": b_det,
                "remaining_risk": b_risk,
            }
        )

        if chk.defect_id in defect_rows:
            dr = defect_rows[chk.defect_id]
            first_rule = chk.source_rule.split(",")[0].strip()
            rr = rule_rows.get(first_rule, {})
            matching_old = [r["check_id"] for r in old_ce if chk.skill_uuid in r["target_uuids"]]
            coverage_rows.append(
                {
                    "defect_id": chk.defect_id,
                    "task_id": dr["task_id"],
                    "skill_uuid": chk.skill_uuid,
                    "source_rule_id": chk.source_rule,
                    "source_evidence": f"{rr.get('source_path', '')} ({rr.get('source_lines', '')})",
                    "original_defect": dr["defect_description"],
                    "repaired_content": (BATCH01 / "repair_diffs" / f"{dr['b2_case']}_{chk.skill_uuid}.diff").name,
                    "validation_case_ids": ";".join(matching_old + [chk.val_id]),
                    "validation_method": f"原验证({'/'.join(matching_old) if matching_old else '无'}) + 独立终验({chk.val_id}:{chk.method})",
                    "validation_result": "PASS" if b_ok else "FAIL",
                    "remaining_risk": b_risk if b_risk else "无",
                }
            )

    with (FINAL_DIR / "independent_validation_results.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(val_results[0].keys()))
        w.writeheader()
        w.writerows(val_results)

    with (FINAL_DIR / "defect_validation_coverage.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(coverage_rows[0].keys()))
        w.writeheader()
        w.writerows(coverage_rows)

    for r in val_results:
        if r["b_candidate_result"] == "FAIL":
            print(f"[IND_FAIL] {r['val_id']} ({r['defect_id']} / {r['skill_uuid']}): {r['b_detail']} | {r['remaining_risk']}")
    b_pass = sum(1 for r in val_results if r["b_candidate_result"] == "PASS")
    a_pass = sum(1 for r in val_results if r["a_original_result"] == "PASS")
    print(f"IND_SUMMARY: total={len(val_results)}, B_pass={b_pass}/{len(val_results)}, A_pass={a_pass}/{len(val_results)}, Empty=0/{len(val_results)}, Irrel=0/{len(val_results)}, defect_rows={len(coverage_rows)}")


if __name__ == "__main__":
    main()
