from pathlib import Path
import hashlib,json,csv,collections
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding="utf-8"))
def check():
    result={"scope":"integrity and registration only; not independent semantic validation","tasks":{},"model_calls":0,"downstream_runs":0}
    inventory=load(ROOT/"manifests/original_skills_211.json")
    source=load(ROOT/"manifests/source_documents_manifest.json")
    assert len(source)==5 and all(sha(ROOT/x["path"])==x["sha256"] for x in source)
    assert len(inventory)==211 and all(sha(ROOT/x["path"])==x["sha256"] for x in inventory)
    with (ROOT/"audits/knowledge_defects.csv").open(encoding="utf-8-sig") as f: records={(r["task"],r["skill_uuid"]):r for r in csv.DictReader(f)}
    for k,n in [(206,57),(207,39),(208,25),(209,46),(210,44)]:
        t=f"b{k}"; a=ROOT/"A_Original_ReadOnly"/t; b=ROOT/"B_Repaired_Candidate"/t
        af={p.parent.name:p for p in (a/"skills").glob("*/SKILL.md")}; bf={p.parent.name:p for p in (b/"skills").glob("*/SKILL.md")}
        assert len(af)==len(bf)==n and af.keys()==bf.keys()
        assert all(sha(a/f)==h for f,h in load(a/"original_seal.json")["files"].items())
        fr=load(b/"skill_freeze.json"); mf=load(b/"skills_manifest.json"); ca=load(b/"canonical_files.json")
        assert set(mf["packages"])==set(bf) and fr["skill_count"]==n and fr["manifest_sha256"]==sha(b/"skills_manifest.json")
        assert fr["files"]=={f"{u}/SKILL.md":sha(p) for u,p in bf.items()}
        assert set(ca["canonical_program_skills"])=={f"skills/{u}/SKILL.md" for u in bf}
        changed=[]; names=[]
        for u,p in bf.items():
            assert mf["packages"][u]["files"]["SKILL.md"]==sha(p)
            assert p.stat().st_size>0 and p.read_text(encoding="utf-8").startswith("---")
            names.append(mf["packages"][u]["metadata"]["name"])
            if sha(p)!=sha(af[u]):
                changed.append(u); r=records[t,u]; assert r["original_sha256"]==sha(af[u]) and r["repaired_sha256"]==sha(p) and (ROOT/r["diff_path"]).is_file()
            else: assert (t,u) not in records
        assert len(changed)==sum(t==x[0] for x in records)
        result["tasks"][t]={"count":n,"modified":len(changed),"unchanged":n-len(changed),"duplicate_names":[x for x,c in collections.Counter(names).items() if c>1],"integrity":"PASS"}
    print(json.dumps(result,ensure_ascii=False,indent=2));return result
if __name__=="__main__": check()
