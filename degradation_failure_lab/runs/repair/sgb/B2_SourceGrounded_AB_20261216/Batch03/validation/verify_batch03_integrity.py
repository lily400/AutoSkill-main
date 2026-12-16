from pathlib import Path
import json,hashlib,re,sys
import yaml
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'A_Original_ReadOnly'; B=ROOT/'B_Repaired_Candidate'
errors=[]; counts={}
for case in range(211,216):
    b=f'b{case}'; a=A/b; bc=B/b
    seal=json.loads((a/'original_seal.json').read_text(encoding='utf-8'))
    for rel,expected in seal['files'].items():
        p=a/rel
        if not p.exists(): errors.append(f'{b}: A missing {rel}'); continue
        if hashlib.sha256(p.read_bytes()).hexdigest()!=expected: errors.append(f'{b}: A hash mismatch {rel}')
    af={p.parent.name:p for p in (a/'skills').glob('*/SKILL.md')}
    bf={p.parent.name:p for p in (bc/'skills').glob('*/SKILL.md')}
    if set(af)!=set(bf): errors.append(f'{b}: UUID set mismatch')
    modified=unchanged=0
    for uid,ap in af.items():
        bp=bf.get(uid)
        if bp is None: continue
        txt=bp.read_text(encoding='utf-8')
        try:
            fm=txt.split('---',2)[1]
            meta=yaml.safe_load(fm)
            if meta.get('id')!=uid: errors.append(f'{b}/{uid}: id mismatch')
            if not meta.get('name') or not meta.get('description'): errors.append(f'{b}/{uid}: missing name/description')
        except Exception as e: errors.append(f'{b}/{uid}: YAML {e}')
        if ap.read_bytes()==bp.read_bytes(): unchanged+=1
        else: modified+=1
    m=json.loads((bc/'skills_manifest.json').read_text(encoding='utf-8'))
    fr=json.loads((bc/'skill_freeze.json').read_text(encoding='utf-8'))
    cf=json.loads((bc/'canonical_files.json').read_text(encoding='utf-8'))
    if fr.get('skill_count')!=len(bf): errors.append(f'{b}: freeze count mismatch')
    if fr.get('manifest_sha256')!=hashlib.sha256((bc/'skills_manifest.json').read_bytes()).hexdigest(): errors.append(f'{b}: manifest hash mismatch')
    expected_files={f'{uid}/SKILL.md':hashlib.sha256(p.read_bytes()).hexdigest() for uid,p in bf.items()}
    if fr.get('files')!=expected_files: errors.append(f'{b}: freeze files mismatch')
    expected_can=sorted([f'skills/{uid}/SKILL.md' for uid in bf])
    if cf.get('canonical_program_skills')!=expected_can or cf.get('unique_program_skill_count')!=len(bf): errors.append(f'{b}: canonical files mismatch')
    for uid,p in bf.items():
        pkg=m.get('packages',{}).get(uid)
        if not pkg or pkg.get('files',{}).get('SKILL.md')!=hashlib.sha256(p.read_bytes()).hexdigest(): errors.append(f'{b}/{uid}: manifest skill hash mismatch')
    counts[b]={'original':len(af),'modified':modified,'unchanged':unchanged}
summary={'counts':counts,'total_skills':sum(x['original'] for x in counts.values()),'modified':sum(x['modified'] for x in counts.values()),'unchanged':sum(x['unchanged'] for x in counts.values()),'errors':errors,'pass':not errors}
(ROOT/'validation'/'asset_integrity_verification.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
if errors: sys.exit(1)
