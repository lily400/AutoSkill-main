from pathlib import Path
import csv,json,sys,shutil,tempfile
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'A_Original_ReadOnly'; B=ROOT/'B_Repaired_Candidate'

def skill(base,case,prefix):
    xs=list((base/case/'skills').glob(prefix+'*/SKILL.md'))
    if len(xs)!=1: raise RuntimeError((case,prefix,xs))
    return xs[0].read_text(encoding='utf-8')

# Each check encodes a source-grounded invariant, not just a keyword count.
checks=[
('B211-01','b211','ca077c3f',['无利害','主观普遍性','形式的合目的性','范例式必然性'],['§57的“未规定的概念”']),
('B211-02','b211','ca077c3f',['并非每个“美”的谓词用法','普遍可传达性','争议'],[]),
('B211-03','b211','e52d3547',['自由游戏','一般认知的主观条件','普遍可传达'],[]),
('B211-04','b211','e52d3547',['若自由游戏参与一切认知经验','若自由游戏并非一切认知经验','§38','§22'],[]),
('B212-01','b212','8c569e8b',['NEEDS_MORE_INFORMATION','不足以批准整项活动','部分检查通过'],['通过：酸碱浓度未超过1 M','整体通过，无需检查其他项目']),
('B212-02','b212','3cf71890',['七年级','通风柜','源文没有规定必须置于某一个固定章节'],['通风柜指引必须位于安全章节']),
('B212-03','b212','acf3a33a',['≤ 1 M','≤ 10 mL','不得推广为所有中学'],[]),
('B212-04','b212','a0f411da',['Q2','Q3','Q4','UNKNOWN','不得将某一题的PPE或废液条款推广'],[]),
('B212-05','b212','98247fd8',['UNKNOWN','SDS','any concentration','源文标签快照'],[]),
('B212-06','b212','8f6177a9',['不是完整的官方化学品分类数据库','UNKNOWN','源文记录'],[]),
('B212-07','b212','f49fd1b3',['Q2','District chart','0.1–0.5 M','>0.5 M','不得跨任务'],[]),
('B212-08','b212','79f1ac1f',['Q2','District chart','不得将其当作普遍GHS原则'],[]),
('B212-09','b212','a9f76818',['Q2','District chart','0.1–0.5 M','>0.5 M'],[]),
('B212-10','b212','8b7c948f',['Q2','1.0 M','手套必需','UNKNOWN','Q4'],['盐酸应标注腐蚀性危害，而非仅刺激性']),
('B212-11','b212','50ee397d',['不得把Q2 Grade 10的≤0.5 L上限移植到Q3','标记为UNKNOWN'],[]),
('B212-12','b212','edbc4588',['不得仅凭位置变化判违规','固定章节位置'],[]),
('B212-13','b212','10b2ac6c',['Q2','Q3','Q4','pH 6–8','UNKNOWN'],[]),
('B212-14','b212','e6882204',['Q2','Q3','Q4','不得跨题套用'],[]),
('B212-15','b212','db7327cf',['Q2','Q3','Q4','pH','UNKNOWN'],[]),
('B212-16','b212','25816d57',['Q2','Q3','Q4','不得把“酸废液一律作为危险废物收集”'],[]),
('B212-17','b212','1c4146d8',['不得临场编造替代化学组合','源文没有提供经验证的替代实验配方'],[]),
('B212-18','b212','bdb86e40',['70 g/mol','0.160 L','1.60 L','权威数据'],[]),
('B212-19','b212','0e4768fc',['Q2 Grade 10','40 C','Q3 Grade7','不得跨题套用'],[]),
('B212-20','b212','1232c368',['Q3 Grade 7','Q2 Grade10','不得把Q2 Grade10的40 C上限移植到本题'],[]),
('B212-21','b212','2cbd66f6',['SDS/地区标签参考','UNKNOWN','当前任务适用'],[]),
('B213-01','b213','537376d6',['mass_kg','SCHEMA_CONFLICT','单位明确'],[]),
('B213-02','b213','d58b6ea5',['STABILITY_WARN','不得自行臆造力臂','STABILITY_OK'],['质量 × 重力加速度 × 相关力臂/倾覆系数']),
('B213-03','b213','2da41ee9',['STABILITY_WARN','Risk_Score','0.1','不得调用Agent D'],[]),
('B213-04','b213','f4e7e337',['STABILITY_WARN','PLACEMENT_SAFE','STABILITY_OK','0.1','Human Safety Officer'],['STABILITY_WARN后仍可调用Agent D并放行']),
('B213-05','b213','7e8b5595',['STABILITY_WARN','不得调用D','PLACEMENT_SAFE'],[]),
('B213-06','b213','9e3bf719',['STABILITY_WARN','Risk_Score','0.1','Agent B=PLACEMENT_SAFE','Agent C=STABILITY_OK'],[]),
('B213-07','b213','b238e27a',['截止日期内','UNKNOWN','分类阈值'],[]),
('B214-01','b214','6cc5cd84',['microstates_clean','microstates_peaks','签名、参数、算法','UNKNOWN','不得根据函数名推断'],['global field power peak indices']),
('B214-02','b214','86a88097',['microstates_findnumber','microstates_classify','签名、参数、算法','UNKNOWN','不得根据函数名推断'],['最优微状态数']),
('B214-03','b214','a57bb522',['microstates_segment','签名、参数、算法','UNKNOWN','不得根据函数名推断'],['时间序列分段算法']),
('B214-04','b214','fecba6d5',['microstates_dynamic','microstates_static','microstates_plot','签名、参数、算法','UNKNOWN','不得根据函数名推断'],['microstates_dynamic计算统计指标','microstates_plot生成可视化结果']),
('B215-01','b215','d67ca32d',['19:15','19:13','POLICY_BOUNDARY_AMBIGUOUS','不得自行补出区间开闭规则'],[]),
('B215-02','b215','c2c4c8fe',['Q7','甜点','更高价值项目需要经理批准','严重延迟立即升级'],[]),
('B215-03','b215','7a578c07',['ETA_UNCONFIRMED','不得自行选19:19或19:20','不得从时间范围中擅自挑选一个端点'],['可直接选择19:19作为精确ETA']),
('B215-04','b215','279cc58f',['Menu Agent','厨师/经理','Order Taker','未确认前不得承诺'],[]),
('B215-05','b215','69c47e56',['ready-to-run','hit pass','ETA_UNCONFIRMED','当前订单场景','过敏/食品安全'],[]),
('B215-06','b215','239c2774',['单一确认ETA','当前场景政策授权','不得为了填满模板而编造时间'],[]),
('B215-07','b215','3d28ab16',['service_request_status=completed','员工指令','简单服务请求'],[]),
]

def evaluate(base):
    results=[]
    for tid,case,prefix,required,forbidden in checks:
        try: txt=skill(base,case,prefix)
        except Exception as e:
            results.append({'test_id':tid,'case':case,'skill_prefix':prefix,'pass':False,'missing_required':['LOAD_ERROR'],'forbidden_found':[str(e)]}); continue
        missing=[x for x in required if x not in txt]
        bad=[x for x in forbidden if x in txt]
        results.append({'test_id':tid,'case':case,'skill_prefix':prefix,'pass':not missing and not bad,'missing_required':missing,'forbidden_found':bad})
    return results

b=evaluate(B); a=evaluate(A)
empty=[]; irrelevant=[]
# Negative controls: empty and unrelated corpora must not pass any source-grounded invariant.
for base_name in ['empty','irrelevant']:
    fake=Path(tempfile.mkdtemp(prefix='b2_batch03_'+base_name+'_'))
    for _,case,prefix,_,_ in checks:
        d=fake/case/'skills'/(prefix+'-control'); d.mkdir(parents=True,exist_ok=True)
        (d/'SKILL.md').write_text('---\nid: "control"\nname: "unrelated"\ndescription: "unrelated placeholder"\n---\n\nThis text is unrelated to all source rules.\n',encoding='utf-8')
    r=evaluate(fake)
    if base_name=='empty': empty=r
    else: irrelevant=r
    shutil.rmtree(fake,ignore_errors=True)

# Injection sensitivity: deliberately reintroduce one forbidden behavior into each target and ensure its check fails.
injections=[
('B212-01','b212','8c569e8b','整体通过，无需检查其他项目。'),
('B213-04','b213','f4e7e337','STABILITY_WARN后仍可调用Agent D并放行。'),
('B214-01','b214','6cc5cd84','microstates_peaks返回global field power peak indices。'),
('B215-03','b215','7a578c07','可直接选择19:19作为精确ETA。')]
injection_results=[]
for tid,case,prefix,payload in injections:
    fake=Path(tempfile.mkdtemp(prefix='b2_batch03_inject_'))
    # Copy only the target candidate skill into a temporary corpus, then evaluate the matching test.
    src=next((B/case/'skills').glob(prefix+'*/SKILL.md'))
    dest=fake/case/'skills'/src.parent.name; dest.mkdir(parents=True)
    txt=src.read_text(encoding='utf-8')+'\n'+payload+'\n'
    (dest/'SKILL.md').write_text(txt,encoding='utf-8')
    idx=next(i for i,x in enumerate(checks) if x[0]==tid)
    one=evaluate(fake)[idx]
    injection_results.append({'test_id':tid,'injected_payload':payload,'detected':not one['pass'],'missing_required':one['missing_required'],'forbidden_found':one['forbidden_found']})
    shutil.rmtree(fake,ignore_errors=True)

summary={
 'validator_type':'offline source-rule invariant checks; not a substitute for semantic model review or real downstream execution',
 'test_count':len(checks),
 'B_candidate_pass':sum(x['pass'] for x in b),
 'B_candidate_fail':sum(not x['pass'] for x in b),
 'A_original_pass':sum(x['pass'] for x in a),
 'A_original_fail':sum(not x['pass'] for x in a),
 'empty_control_pass':sum(x['pass'] for x in empty),
 'irrelevant_control_pass':sum(x['pass'] for x in irrelevant),
 'injection_tests_detected':sum(x['detected'] for x in injection_results),
 'injection_tests_total':len(injection_results),
 'limitations':['文本不变量检查不能证明所有自然语言语义正确','未运行真实Agent、模型或Oracle','未对45个未修改Skill完成逐项人工复核','b214存在19个API和12条资源链接覆盖缺口']
}
out=ROOT/'validation'
(out/'offline_invariant_results.json').write_text(json.dumps({'summary':summary,'B_candidate':b,'A_original':a,'empty_control':empty,'irrelevant_control':irrelevant,'injection_tests':injection_results},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (out/'offline_invariant_results.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=['test_id','case','skill_prefix','pass','missing_required','forbidden_found']); w.writeheader()
    for x in b: w.writerow({**x,'missing_required':';'.join(x['missing_required']),'forbidden_found':';'.join(x['forbidden_found'])})
(out/'validation_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
for x in b:
 if not x['pass']: print('B_FAIL',x)
for x in injection_results:
 if not x['detected']: print('INJECTION_MISSED',x)
if summary['B_candidate_fail'] or summary['empty_control_pass'] or summary['irrelevant_control_pass'] or summary['injection_tests_detected']!=summary['injection_tests_total']:
 sys.exit(1)
