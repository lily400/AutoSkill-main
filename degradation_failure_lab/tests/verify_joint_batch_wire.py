"""Regression of the actual SDK, paired guard, journal and durable meter, with an inert transport."""
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

import httpx
from openai import AsyncOpenAI

root, old, fixture, work = map(Path,sys.argv[1:5])
result_dir=work/("wire_acceptance_"+sys.argv[5])
sys.path[:0]=[str(root/"scripts/sgb"),str(old/"runtime")]
from joint_batch_native import (BUDGET, ENDPOINT, MODEL, Ledger, SkillUseTransport, WireFailure,
    carried_attempt, digest, local_only, pristine, read, wire_journal, write)
from paired_wire_guard import PairedWireGuard
from downstream_eval.integration.request_budget import BudgetStop

local_only()
config=read(work/"recovery_cohort.json")["tasks"]["Monitoring"]
parent_plan=read(old/"skill_use_contract.json")
scope_path=old/"policies/request_data_scope.json"
bound=read(scope_path)
scope=bound["task_profiles"][parent_plan["task_id"]]
manifest=read(old/"manifests/P01B.json")
files={name:(old/"staged/ImprovedSkill"/name).read_bytes() for name in manifest["files"]}
fixture_request=read(fixture/"request-1.json")
fixture_reply=(fixture/"response-1.json").read_bytes()
header_key="JOINT_TEST_KEY_WITHOUT_NETWORK"
trial="wire-journal-verification-p01b"
carry = carried_attempt(config["recovery"])


async def exercise(kind):
    path=result_dir/kind
    path.mkdir(parents=True,exist_ok=False)
    label="P01B"
    identity={"trial_id":trial,"snapshot_id":manifest["snapshot_id"],"experiment_id":"wire-journal-verification"}
    policy={"scope":"test/monitoring","order":[label],"trials":{label:trial},
            "global_limit":36,"per_trial_limit":6,"budget":BUDGET,"files":{}}
    ledger=Ledger.create(path/"budget.sqlite3",policy)
    if kind=="success":
        with ledger.transaction() as db:
            db.execute("""INSERT INTO attempts
                (n,arm,state,created,input_estimate,http_status,input_tokens,cached_tokens,output_tokens,error_type)
                VALUES (:n,:arm,:state,:created,:input_estimate,:http_status,:input_tokens,:cached_tokens,:output_tokens,:error_type)""",carry)
        assert pristine(ledger,{"order":[label],"recovery":config["recovery"]})==1
    lease=ledger.begin(label,trial)
    ledger.attach(label,trial,lease)
    observed=[]
    tracking=[]
    hashes=manifest["files"]
    guard=PairedWireGuard(identity,files,manifest["metadata"],hashes,event=lambda s,**facts: observed.append((s,facts)),
        authorize=lambda:None,dependencies={},bound={"identity":identity,"trial_label":label,"files":hashes,
        "policy_path":scope_path,"policy_sha256":digest(scope_path),"first_mask":scope["first_mask_sha256"],
        "private_ids":[trial],"gateway":ENDPOINT,"parameters":bound["wire_parameters"],"budget":BUDGET})
    guard.instruction()
    guard.mount_verified(hashes)
    guard.secret=header_key

    def fake(request):
        tracking.append("called")
        rows=ledger.snapshot()["attempts"]
        assert rows[-1]["state"]=="RESERVED"
        dest=path/"wire"/trial/f"{rows[-1]['n']:03d}"
        assert digest(dest/"request.json")==guard.payload_hash
        assert read(dest/"dispatch.json")["request_id"]==guard.request_id
        assert request.headers["authorization"]=="Bearer "+header_key and header_key.encode() not in request.content
        if kind=="timeout":
            raise httpx.ReadTimeout("local inert transport timeout")
        return httpx.Response(200,content=fixture_reply,headers={"content-type":"application/json"})

    original=guard.before_wire
    def drift(payload,raw):
        original(payload,raw)
        guard.payload_hash="0"*64

    with wire_journal(path/"wire"):
        meter=SkillUseTransport(ledger,label,trial,lease,guard=guard,count_tokens=lambda _messages:1000,
                                inner=httpx.MockTransport(fake))
        async with httpx.AsyncClient(transport=meter,trust_env=False) as http:
            async def sdk_call():
                sdk=AsyncOpenAI(api_key=header_key,base_url=ENDPOINT.rsplit("/",2)[0],http_client=http,max_retries=0)
                return await sdk.chat.completions.create(**fixture_request)
            if kind=="success":
                response=await sdk_call()
                assert response.model==MODEL
                usage=response.usage
                ledger.response(meter.last_number,SimpleNamespace(prompt_tokens=usage.prompt_tokens,
                    completion_tokens=usage.completion_tokens,cache_tokens=usage.prompt_tokens_details.cached_tokens))
            else:
                failure=None
                try:
                    if kind=="digest_mismatch":
                        with patch.object(guard,"before_wire",drift):
                            await sdk_call()
                    else:
                        await sdk_call()
                except Exception as error:
                    # The SDK may surface APIConnectionError, but the native transport retains the cause.
                    chain=[]
                    while error is not None and error not in chain:
                        chain.append(error)
                        error=error.__cause__
                    failure=next((x for x in chain if isinstance(x,WireFailure)),None)
                assert failure is not None and failure.category==(
                        "DATA_INTEGRITY" if kind=="digest_mismatch" else "NETWORK_UNCERTAIN")
                try:
                    ledger.reserve(label,trial,lease,1000)
                except BudgetStop:
                    pass
                else:
                    raise AssertionError("A failing transport allowed another attempt")
    state=ledger.snapshot()
    attempts=state["attempts"]
    if kind=="success":
        assert len(tracking)==1 and len(attempts)==2 and attempts[0]==carry
        got=attempts[1]
        assert got["state"]=="RESPONDED" and got["http_status"]==200 and got["input_tokens"] is not None
        box=path/"wire"/trial/f"{got['n']:03d}"
        assert (box/"response.json").read_bytes()==fixture_reply
        assert any(facts.get("stage")=="task_response_model_verified" for _,facts in observed)
        for _ in range(4):
            n=ledger.reserve(label,trial,lease,1000)
            ledger.headers(n,200)
            ledger.response(n,SimpleNamespace(prompt_tokens=100,completion_tokens=10,cache_tokens=0))
        try:
            ledger.reserve(label,trial,lease,1000)
        except BudgetStop as error:
            assert "Arm HTTP limit 6" in str(error)
        else:
            raise AssertionError("Inherited debit did not narrow the remaining arm allowance")
    else:
        assert len(tracking)==(1 if kind=="timeout" else 0)
        assert len(attempts)==1 and attempts[0]["state"]=="UNKNOWN"
    return {"inert_transport_calls":len(tracking),"state":attempts[-1]["state"],
            "request_records":len(list(path.glob("wire/**/request.json"))),"response_records":len(list(path.glob("wire/**/response.json")))}


proof={kind:asyncio.run(exercise(kind)) for kind in ("success","digest_mismatch","timeout")}
write(result_dir/"result.json",{"status":"PASS","production_http_calls":0,
      "inherited_debit_kept":True,"entry_sha256":digest(root/"scripts/sgb/joint_batch_native.py"),"checks":proof})
print(json.dumps(proof,ensure_ascii=False))
