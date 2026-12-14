"""Report original formal A/B scores, pair changes, and auxiliary measurements."""
from collections import Counter
import csv
from pathlib import Path
import subprocess
import sys
from xml.etree import ElementTree

from joint_batch import checked, digest, read, release_contract, require, terminal, write

CHANGES = {(False,True):"FAIL_TO_PASS",(True,False):"PASS_TO_FAIL",
           (False,False):"STILL_FAIL",(True,True):"STILL_PASS"}


def cells(path):
    nodes=list(ElementTree.parse(path).iter("testcase"))
    require(nodes and all(x.find("skipped") is None and x.find("error") is None for x in nodes),
            "Original scorer result is unscorable")
    results={}
    for i,x in enumerate(nodes,1):
        key=x.attrib.get("classname","")+":"+x.attrib["name"]
        require(key not in results,"Duplicate official testcase")
        failure=x.find("failure")
        results[key]={"index":i,"name":x.attrib["name"],"pass":failure is None,
                      "assertion":((failure.get("message") or "").splitlines() or [""])[0] if failure is not None else ""}
    return results


def history(row):
    records={}
    for label,trial in row["trials"].items():
        raw=checked(trial["junit"])
        details=cells(raw)
        require(len(details)==trial["total"] and sum(v["pass"] for v in details.values())==trial["passed"],
                "Archived score differs from native JUnit")
        records[label]={"status":"SCORED","cells":details,"junit":str(raw),
                         "candidate":str(checked(trial["candidate"])),"skill_delivery":trial["skill_files"],
                         "trace":trial["trajectory"],"wire":trial["requests"]}
    return records


def latest(row):
    out, contract=release_contract(row)
    try:
        complete=terminal(out,contract)
    except (ValueError,OSError):
        complete=False
    batch=out/"batch_results.json"
    if not batch.is_file():
        return {},complete,None,{},out
    data=read(batch)
    records={}
    for item in data["results"]:
        label=item["label"]
        oracle=item.get("oracle") or {}
        p=out/"outcomes"/label
        result_path=p/"result.json"
        trial=out/"trials"/contract["trials"][label]["trial_id"]
        candidate=trial/"submission-export/agent_output.py"
        links={"candidate":str(candidate) if candidate.is_file() else None,
               "trace":str(trial/"p1-observer/p1-tool-actions.jsonl"),
               "wire":str(out/"wire"/trial.name),"skill_delivery":str(p/"skill_use_v1.json")}
        if oracle.get("status")=="SCORED" and item["infra_ok"] and oracle["candidate_binding_verified"] is True:
            raw,=list((p/"oracle").rglob("junit.xml"))
            assertions=cells(raw)
            require(candidate.is_file() and digest(candidate)==oracle["candidate_sha256"] and
                    len(assertions)==row["formal_count"] and
                    sum(c["pass"] for c in assertions.values())==oracle["task_result"]["passed"] and
                    oracle["oracle_sha256"]==row["oracle"]["sha256"] and result_path.is_file(),
                    "Batch scoring or candidate provenance drift")
            records[label]={"status":"SCORED","cells":assertions,"junit":str(raw),**links}
        else:
            records[label]={"status":"UNSCORABLE","cause":item.get("failure_category"),**links}
    attempts=[row for row in data["ledger"]["attempts"] if row["state"]!="CARRIED_NOT_SENT"]
    return records,complete,len(attempts),{
        k:sum(a.get(k) or 0 for a in attempts) if not any(a.get(k) is None for a in attempts) else None
        for k in ("input_tokens","cached_tokens","output_tokens")},out


def write_csv(path, headers, rows):
    with path.open("x",encoding="utf-8-sig",newline="") as stream:
        writer=csv.writer(stream)
        writer.writerow(headers)
        writer.writerows(rows)


def fractions(trials):
    case_n=sum(len(t["cells"]) for t in trials)
    hits=[sum(c["pass"] for c in t["cells"].values()) for t in trials]
    return [sum(hits),case_n,sum(x==len(t["cells"]) for x,t in zip(hits,trials)),len(trials)]


def pct(value, total):
    return value/total if total else None


def report(plan, output, run_states=None):
    output.mkdir(parents=True,exist_ok=False)
    warnings=[]
    run_states=run_states or {}
    prior=read(checked(plan["historical_joint_scores"]))["tasks"]
    old=read(checked(plan["historical_attribution"]))["matrix"]
    known={}
    for r in old:
        for cell in r["formal_failure_cells"]:
            known.setdefault((r["task"],cell["trial"],cell["case"]),[]).append(r)
    score_rows=[]
    case_rows=[]
    cause_rows=[]
    capacity=[]
    affected=set(read(checked(plan["capacity_measurement"]))["observability"]["candidate_delta_directly_touched_cases"])
    annotations=[]
    metrics={}
    timeline={}
    for name,row in plan["tasks"].items():
        stage=row["status"]
        exp=row.get("experiment_id")
        path=None
        if name in prior:
            mode="HISTORICAL_JOINT_LIVE"
            prev=prior[name]
            records=history(prev)
            done,requests,tokens,order=True,prev["real_gateway_http200"],prev["tokens"],prev["trial_order"]
        elif "release" in row:
            mode="THIS_BATCH_JOINT_LIVE"
            isolated=(run_states.get(name) or {}).get("status")
            if isolated in ("TASK_FILE_MISSING","TASK_CONFIG_INVALID"):
                records,done,requests,tokens,path={},False,None,{},None
                stage=isolated
            else:
                records,done,requests,tokens,path=latest(row)
            order=row["order"]
        else:
            mode="JOINT_CANDIDATE"
            records,done,requests,tokens,order={},False,None,{},row.get("order",[])
        audited={k:v for k,v in records.items() if v["status"]=="SCORED"}
        if path is not None and not records:
            stage="PARTIAL_OR_UNCERTAIN" if (path/"batch.started").exists() else "WAITING_HUMAN_AUTHORIZATION"
        elif path is not None:
            stage="COMPLETED" if done else "STOPPED_OR_PARTIAL"
        timeline[name]={"status":stage,"treatment_label":row.get("treatment_label"),
                        "trials":[{"label":k,"status":records.get(k,{}).get("status","NOT_RUN")} for k in order]}
        by={a:fractions([audited[k] for k in order if k[-1]==a and k in audited]) for a in "AB"}
        fa,fb=by["A"],by["B"]
        ma,mb=pct(*fa[:2]),pct(*fb[:2])
        ta,tb=pct(*fa[2:]),pct(*fb[2:])
        if records:
            score_rows.append([name,exp,mode,stage or "COMPLETED",*fa,*fb,
                               (mb-ma)*100 if done else None,(tb-ta)*100 if done else None,requests,
                               tokens.get("input_tokens"),tokens.get("cached_tokens"),tokens.get("output_tokens"),
                               None,None])
        if done:
            metrics[name]={"A":fa,"B":fb,"case_change_pp":(mb-ma)*100,"completion_change_pp":(tb-ta)*100,"pairs":{}}
        for pair in ("P01","P02","P03"):
            a,b=(audited.get(pair+z) for z in "AB")
            if not a or not b:
                continue
            require(set(a["cells"])==set(b["cells"]), "Paired formal test list differs")
            pairs_delta=[]
            for key,c1 in a["cells"].items():
                c2=b["cells"][key]
                pairs_delta.append(int(c2["pass"])-int(c1["pass"]))
                case_rows.append([name,exp,mode,pair,c1["index"],c1["name"],c1["pass"],c2["pass"],
                                  CHANGES[c1["pass"],c2["pass"]],a["junit"],b["junit"]])
                if name=="Capacity":
                    require(c1["name"]==f"test_cl_case[{c1['index']}-case{c1['index']-1}]", "Unexpected Capacity index")
                    capacity.append([name,pair,c1["index"],"geometry_touched" if c1["index"] in affected else "common_E9",
                                     c1["pass"],c2["pass"]])
            if done:
                metrics[name]["pairs"][pair]={"case_change_pp":sum(pairs_delta)*100/len(pairs_delta),
                                              "task_complete_change":int(all(c["pass"] for c in b["cells"].values()))-
                                                                     int(all(c["pass"] for c in a["cells"].values()))}
        for label,t in records.items():
            if t["status"]!="SCORED":
                cause_rows.append([name,exp,label,None,"UNSCORABLE",t.get("cause"),
                                   "RUN_OR_EVALUATION_STOP","UNKNOWN","","","",t.get("candidate"),t.get("trace")])
                continue
            delivery=Path(t["skill_delivery"]) if isinstance(t["skill_delivery"],str) else None
            if delivery and delivery.is_file():
                usage=read(delivery)
                annotations.extend(v["status"] for v in usage["application_annotations"]
                                   if v.get("code_sha256")==usage["code_sha256"])
            for c in t["cells"].values():
                if c["pass"]:
                    continue
                match=known.get((name,label,c["index"]),[])
                if match and mode=="HISTORICAL_JOINT_LIVE":
                    causes=" | ".join(x["id"] for x in match)
                    why=" | ".join(x["failure_symptom"] for x in match)
                else:
                    causes,why="UNKNOWN","Needs a code/output trace bound to this case"
                cause_rows.append([name,exp,label,c["index"],"SCORED_FAILURE",c["assertion"],causes,why,
                                   t["junit"],str(t["skill_delivery"]),str(t["wire"]),t["candidate"],str(t["trace"])])
        if name=="Monitoring" and done and path is not None:
            try:
                subprocess.run([sys.executable,"-B",str(checked(plan["monitoring_collector"])),
                                str(checked(plan["monitoring_measurement"])),str(path),str(output/"monitoring_auxiliary"),
                                "--kind","joint_live_read_only"],check=True)
            except (OSError,ValueError,subprocess.SubprocessError) as error:
                warnings.append({"task":name,"diagnostic":"monitoring_auxiliary","error":type(error).__name__})

    write_csv(output/"08_全部任务真实实验结果汇总.csv",
              ["task","experiment_id","evidence_kind","status","A_pass","A_cases","A_complete","A_scored_trials",
               "B_pass","B_cases","B_complete","B_scored_trials","case_delta_pp","completion_delta_pp","real_requests",
               "input_tokens","cache_tokens","output_tokens","billed_amount","billed_currency"],score_rows)
    write_csv(output/"09_全部测试用例配对变化明细.csv",
              ["task","experiment_id","evidence_kind","pair","case_index","case_name","A","B","transition","A_junit","B_junit"],case_rows)
    write_csv(output/"10_跨任务失败归因矩阵.csv",
              ["task","experiment_id","trial","case_index","status","formal_assertion","cause_code","evidence_summary",
               "junit","skill_delivery","raw_wire","candidate","execution_trace"],cause_rows)
    if capacity:
        write_csv(output/"capacity_auxiliary.csv",["task","pair","index","scope","A","B"],capacity)
    observed=Counter(v[8] for v in case_rows)
    scope=list(metrics)
    fact={}
    if scope:
        a_pass=sum(metrics[n]["A"][0] for n in scope)
        b_pass=sum(metrics[n]["B"][0] for n in scope)
        trials=sum(metrics[n]["A"][3] for n in scope)
        ac=sum(metrics[n]["A"][2] for n in scope)
        bc=sum(metrics[n]["B"][2] for n in scope)
        obs=sum(metrics[n]["A"][1] for n in scope)
        eligible_pairs=Counter(v[8] for v in case_rows if v[0] in scope)
        fact={"tasks":scope,"macro_case_gain_pp":sum(x["case_change_pp"] for x in metrics.values())/len(scope),
              "micro_case_gain_pp":(b_pass-a_pass)*100/obs,"A_case":[a_pass,obs],"B_case":[b_pass,obs],
              "A_task_completion":[ac,trials],"B_task_completion":[bc,trials],
              "recovery_rate":pct(eligible_pairs["FAIL_TO_PASS"],eligible_pairs["FAIL_TO_PASS"]+eligible_pairs["STILL_FAIL"]),
              "regression_rate":pct(eligible_pairs["PASS_TO_FAIL"],eligible_pairs["PASS_TO_FAIL"]+eligible_pairs["STILL_PASS"])}
    application=Counter(annotations)
    app_cases=sum(n for label,n in application.items() if label!="UNKNOWN")
    app_hits=application["APPLIED"]
    overview={"completed_cohort":fact,"completed_tasks":metrics,"trial_status":timeline,
              "observed_matched_case_transitions":dict(observed),"bound_code_application_annotations":dict(application),
              "complete_application_rate_among_annotated":pct(app_hits,app_cases),
              "scoring_unit":"testcases within Trials, paired within tasks",
              "carried_requests":plan["limits"].get("carried_requests",0),"auxiliary_warnings":warnings}
    write(output/"score_summary.json",overview)
    table=["# 联合修复跨任务正式结果","", "| 任务 | A 用例 | B 用例 | A 完整任务 | B 完整任务 | 用例变化 |",
           "| --- | --- | --- | --- | --- | --- |"]
    for name,value in metrics.items():
        a,b=value["A"],value["B"]
        table.append(f"| {name} | {a[0]}/{a[1]} | {b[0]}/{b[1]} | {a[2]}/{a[3]} | {b[2]}/{b[3]} | {value['case_change_pp']:+.2f} 个百分点 |")
    if fact:
        table.extend(["",f"已完成的 {len(scope)} 项任务宏平均 {fact['macro_case_gain_pp']:+.2f} 个百分点，"
                         f"用例微平均 {fact['micro_case_gain_pp']:+.2f} 个百分点。"])
    table.extend(["","逐任务配对、统计分母和未完成状态见 score_summary.json。异质任务、重复 Trial 与同 Trial 内部用例有分层依赖。",
                  "正式评分快照须结合对应生成代码和执行观测解释。未核实的规则实现或分支应用保持 UNKNOWN。",""])
    with (output/"11_联合修复跨任务综合研究报告.md").open("x",encoding="utf-8",newline="\n") as file:
        file.write("\n".join(table))
    write(output/"12_research_checkpoint.json",{"status":"FORMAL_RESULT_SNAPSHOT","historical_and_current_outcomes":timeline,
        "summary":{"path":str(output/"score_summary.json"),"sha256":digest(output/"score_summary.json")},
        "authorized_phase_required":True})

