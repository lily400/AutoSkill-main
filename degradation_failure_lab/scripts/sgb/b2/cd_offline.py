"""Run the compiled C/D configurations in native Harbor with zero-network MockTransport."""
import asyncio
import json
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch

import httpx
from harbor.models.agent.context import AgentContext
from harbor.trial.trial import Trial

from common import digest, read, require, within
import native_b2 as native
from cd_transport import guard_for_cd
from downstream_eval.integration import skill_use_agent
from downstream_eval.integration.network_isolation import verify_environment_network
from downstream_eval.integration.offline_http import BASE_URL
from downstream_eval.integration.skill_use import SELECT, normalize
from downstream_eval.integration.request_budget import Ledger
from downstream_eval.sgb import offline_validation as offline, pilot

PROVIDER = "OFFLINE_B2_CD_NATIVE"


def build(work, release, case):
    paid_path = within(work, release["path"])
    require(digest(paid_path) == release["sha256"], "C/D paid contract changed")
    plan = read(paid_path)
    inputs = {str(within(work,p)): h for p,h in plan["inputs"].items()}
    inputs[str(paid_path)] = release["sha256"]
    inputs[str(Path(__file__).resolve())] = digest(Path(__file__))
    require(all(digest(p)==h for p,h in inputs.items()), "C/D frozen offline source changed")
    out = work / "offline" / (case+"-"+sys.argv[4] if len(sys.argv)>4 else case)
    out.mkdir(parents=True, exist_ok=False)
    path = within(work, plan["task_path"])
    profile = read(paid_path.parent/"profile.json")
    labels = [label for label in plan["order"] if label.startswith("P01")]
    validation_id = "ov-cd-"+case
    model = dict(profile["model"],base_url=BASE_URL,api_key_environment_variable="SKILL_USE_OFFLINE_KEY")
    native.ordered(out/"profile.json",dict(profile,experiment_id=validation_id,model=model,
        run_kind=offline.KIND,cd_preflight=True))
    fixed = "configs/sgb/clean_pair_protocol.json"
    network = "downstream_eval/integration/network-none.yaml"
    for rel in (fixed, network):
        dest=out/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(work/rel,dest)
    offline_script = native.ordered(out/"fake_responses.json",{"purpose":"C/D full-bank native read and seeded wire check"})
    rows, origins, chosen = {}, {}, {}
    packages = {}
    for label in labels:
        row = plan["trials"][label]
        manifest = read(within(work,row["manifest_path"]))
        source = Path(manifest["staged_root"])
        stage = out/"staged"/label
        shutil.copytree(source, stage)
        require(native.inventory(stage)==manifest["files"], "C/D offline bytes differ")
        package = {sid:{"path":source/sid/"SKILL.md","metadata":values,
                        "files":{"SKILL.md":manifest["files"][sid+"/SKILL.md"]}}
                   for sid,values in manifest["metadata"].items()}
        packages[label] = package
        peer = next(k for k in labels if k != label)
        other = read(within(work,plan["trials"][peer]["manifest_path"]))
        sid = next(k for k in package if manifest["files"][k+"/SKILL.md"]!=other["files"][k+"/SKILL.md"])
        chosen[label] = (sid, normalize((stage/sid/"SKILL.md").read_text(encoding="utf-8")),
                         normalize((Path(other["staged_root"])/sid/"SKILL.md").read_text(encoding="utf-8")))
        origins[label] = {"binding_id":label, "contract_sha256":release["sha256"]}
        snap = offline.snapshot(label,manifest["files"],manifest["metadata"])
        tid = validation_id+"-"+label.lower()
        mf = f"manifests/{label}.json"; mount = f"mounts/{label}.json"; cf = f"configs/{label}.json"
        native.ordered(out/mf,dict(manifest,run_kind=offline.KIND,staged_root=str(stage),snapshot_id=snap))
        readonly = native.overlay(stage)
        readonly["services"]["main"]["pull_policy"]="never"
        native.ordered(out/mount,readonly)
        config = read(within(work,row["config_path"]))
        config.update(trial_name=tid,trials_dir=str(out/"trials"))
        agent = config["agent"]
        agent["model_base_url"]=BASE_URL
        agent.pop("model_api_key_name",None)
        agent["kwargs"].update(p1_mode=offline.KIND,p1_profile=str(out/"profile.json"),p1_manifest=str(out/mf),
                               llm_kwargs={"api_key":offline.FAKE_KEY})
        config["environment"]["extra_docker_compose"]=[str(out/network),str(out/mount)]
        native.ordered(out/cf,config)
        rows[label]=dict(trial_id=tid,condition=plan["conditions"][label],origin=origins[label],snapshot_id=snap,
                         manifest_path=mf,config_path=cf,readonly_overlay=mount,pair_seed=row["pair_seed"])
    inputs.update({str(out/p): h for p,h in native.inventory(out).items()})
    info = native.ordered(out/"offline_manifest.json",dict(schema=offline.SCHEMA,version=1,
        run_kind=offline.KIND,protocol_id=offline.PROTOCOL,validation_id=validation_id,
        task_id=plan["task_id"],task_path=str(path),output_root=str(out),network_mode="none",
        allow_real_model=False,allow_oracle=False,
        provider=dict(id=PROVIDER,base_url=BASE_URL,transport="httpx.MockTransport",
                      script_path=str(offline_script),script_sha256=digest(offline_script)),
        budget=plan["budget"],trials=rows,order=labels,inputs=inputs))
    proof = native.ordered(out/"offline_validation.proof.json",dict(schema="skill-use-offline-proof",
        version=1,run_kind=offline.KIND,manifest_sha256=digest(info)))
    Ledger.create(out/"fake_budget.sqlite3",dict(scope=f"{offline.KIND}/{plan['task_id']}/{validation_id}",
        run_kind=offline.KIND,order=labels,budget=plan["budget"],per_trial_limit=6,global_limit=12,
        trials={label:row["trial_id"] for label,row in rows.items()},
        files={**inputs,str(info):digest(info),str(proof):digest(proof)}))
    return out,path,plan,origins,chosen,packages,inputs


def execute(work, release, case):
    out,path,plan,origins,chosen,packages,inputs = build(work,release,case)
    def verify_origin(root, value, tid, public):
        require(root==work and tid==plan["task_id"] and public==path
                and value==origins.get(value["binding_id"])
                and all(digest(p)==h for p,h in inputs.items()), "offline C/D exact source binding")
        return inputs

    observed = {}
    def provider(admission):
        label = admission.label
        chosen_sid, own_body, peer_body = chosen[label]
        logs = observed.setdefault(label, [])
        seed = admission.row["pair_seed"]
        def fake(request):
            payload=json.loads(request.content)
            content = "\n".join(normalize(m["content"]) for m in payload["messages"] if m["role"] in ("user","tool"))
            assert payload["seed"] == seed
            n=len(logs)+1
            assert admission.ledger.snapshot()["counts"][label] == n
            if n==1:
                assert own_body not in content and peer_body not in content
                assert all(content.count(f"<skill_id>{sid}</skill_id>")==1 for sid in admission.manifest["metadata"])
                record=dict(trial_id=admission.trial,select={chosen_sid:"Offline changed-Skill read check"},skip_remaining=None)
                commands=[{"keystrokes":SELECT+json.dumps(record)+"\n","duration":0.2}]
            else:
                assert n in (2,3) and own_body in content and content.count("<skill-use-v1-observation ")==1
                commands=[{"keystrokes":"touch /workspace/.cd_offline_verified\n","duration":0.2}] if n==2 else []
            reply=dict(analysis="Offline validation",plan="Check selected bytes only",commands=commands,task_complete=n>=2)
            if n==1 and plan.get("selection_mode"):
                schema=payload["response_format"]["json_schema"]["schema"]
                assert schema["properties"]["skills"]["items"]["properties"]["skill_id"]["enum"] == sorted(admission.manifest["metadata"])
                reply={"skills":[{"skill_id":chosen_sid,"reason":"Offline changed-Skill read check"}],
                       "skip_remaining":None}
            logs.append({"request":n,"seed":seed,"wire_sha256":native.sha256(request.content).hexdigest()})
            return httpx.Response(200,json=dict(id=f"offline-{admission.trial}-{n}",object="chat.completion",
                created=0,model="gpt-5.4-mini-2026-03-17",
                choices=[dict(index=0,finish_reason="stop",message=dict(role="assistant",content=json.dumps(reply)))],
                usage=dict(prompt_tokens=100,completion_tokens=20,total_tokens=120)))
        return httpx.MockTransport(fake),PROVIDER

    run_data = {}
    async def trial_run(config):
        trial = await Trial.create(config)
        env = trial.agent_environment
        agent = trial.agent
        try:
            await env.start(force_build=False)
            cid=(await env._run_docker_compose_command(["ps","-q","main"])).stdout.strip()
            inspected=json.loads(subprocess.run(["docker","inspect",cid],capture_output=True,text=True,check=True).stdout)[0]
            mounts=[m for m in inspected["Mounts"] if m["Destination"]=="/harbor/skills"]
            assert len(mounts)==1 and mounts[0]["RW"] is False
            st=Path(agent._p1_manifest["staged_root"])
            assert mounts[0]["Source"].endswith(st.as_posix().split("/mnt/host/d/",1)[1])
            await verify_environment_network(env)
            await agent.setup(env)
            context = AgentContext()
            instruction=(path/"instruction.md").read_text(encoding="utf-8") + "\n\n" + (path/"runtime-note.md").read_text(encoding="utf-8")
            await asyncio.wait_for(agent.run(instruction,env,context),timeout=300)
            proof=await env.exec("test -f /workspace/.cd_offline_verified",timeout_sec=10)
            assert proof.return_code==0
            row=agent._skill_use.records[chosen[agent._skill_admission.label][0]]
            assert row["reading_status"]=="FULL_READ" and row["delivery_status"]=="FULL_DELIVERED"
            run_data[agent._skill_admission.label]={"readonly":True,"full_read":True,"full_delivered":True}
        finally:
            await env.stop(delete=True)
            trial._close_logger_handler()
        return trial,{"offline_only":True}

    class FrozenOfflineBank:
        def __init__(self, root):
            require(root == work, "offline C/D bank root")

        def packages(self, binding_id, *, task_key):
            require(task_key == plan["task_id"] and binding_id in packages, "offline C/D bank task binding")
            return packages[binding_id]

    seed = plan["trials"][next(iter(origins))]["pair_seed"]
    with patch.object(offline,"verify_origin",verify_origin), \
         patch.object(offline,"runtime_files",lambda *_: [Path(p) for p in inputs]), \
         patch.object(pilot,"load_binding",lambda *_:{"task_key":plan["task_id"]}), \
         patch("degradation_lab.skillbank.SkillBank",FrozenOfflineBank), \
         patch.object(skill_use_agent,"SkillUseGuard",guard_for_cd(seed,plan["budget"],plan["task_path"],work,
                                                                 selection_mode=plan.get("selection_mode"))), \
         patch.object(httpx.AsyncHTTPTransport,"handle_async_request",side_effect=AssertionError("REAL HTTP FORBIDDEN")), \
         patch.object(httpx.HTTPTransport,"handle_request",side_effect=AssertionError("REAL HTTP FORBIDDEN")):
        result = offline.execute(work,out,run_trial=trial_run,provider_factory=provider)
    stop=[{k:r.get(k) for k in ("label","status","error_type","reason")} for r in result]
    require(len(result)==2 and all(r["status"]=="PASS" for r in result),f"C/D offline native blocked: {stop}")
    require(len(run_data)==2 and all(len(v)==3 for v in observed.values()),"native observation evidence incomplete")
    receipt=native.ordered(out/"acceptance.json",dict(status="PASS",case=case,contract_sha256=release["sha256"],
        trials=run_data,wire=observed,real_model_requests=0,oracle_runs=0))
    print(case, "NATIVE ZERO-MODEL PASS",digest(receipt),flush=True)


if __name__=="__main__":
    root,case=Path(sys.argv[1]).resolve(),sys.argv[3]
    native.proof_check(root)
    index=read(root/"evidence/cd_releases.json")
    row=next(r for r in index["releases"] if Path(r["path"]).parent.name==case+"-cd")
    execute(root,row,case)

