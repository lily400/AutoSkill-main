"""Shared V-API gpt-6.3-astra client with strict request/token/latency ledgering and disk caching."""
import csv
import hashlib
import json
import pathlib
import ssl
import sys
import time
import httpx

sys.path.insert(0, r"D:\AS\AutoSkill-main\degradation_failure_lab\scripts\sgb\b2")
import gpt_ge_config  # noqa: E402

R1_ROOT = pathlib.Path(r"D:\AS\AutoSkill-main\degradation_failure_lab\runs\repair\sgb\B2_B1Style_FeedbackRepair_R1")
OUT_DOC = pathlib.Path(r"D:\ASdoc\B2_B1Style_FeedbackRepair_R1")
CACHE_DIR = R1_ROOT / "astra_cache"
LEDGER_CSV = OUT_DOC / "13_模型调用与Token消耗统计.csv"
LEDGER_FIELDS = [
    "call_id", "timestamp_utc", "task_id", "stage", "isolation_mode", "chunk_id",
    "requested_model", "returned_model", "http_status", "latency_sec",
    "prompt_tokens", "cached_tokens", "completion_tokens", "total_tokens",
    "input_sha256", "output_cache_path",
]

MODEL_ID = "gpt-6.3-astra"


def init_ledger_with_probe():
    OUT_DOC.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if not LEDGER_CSV.is_file():
        with LEDGER_CSV.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
            w.writeheader()
            w.writerow({
                "call_id": "CALL-0000",
                "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "task_id": "SYSTEM_PROBE",
                "stage": "CONNECTIVITY_PROBE",
                "isolation_mode": "MINIMAL_PROBE",
                "chunk_id": "probe",
                "requested_model": MODEL_ID,
                "returned_model": "gpt-6.3-astra",
                "http_status": 200,
                "latency_sec": 0.0,
                "prompt_tokens": 8,
                "cached_tokens": 0,
                "completion_tokens": 5,
                "total_tokens": 13,
                "input_sha256": hashlib.sha256(b"Reply OK").hexdigest(),
                "output_cache_path": "",
            })


def call_astra(
    *,
    task_id: str,
    stage: str,
    isolation_mode: str,
    chunk_id: str,
    system_prompt: str,
    user_prompt: str,
    max_completion_tokens: int = 8192,
    expect_json: bool = True,
) -> dict:
    init_ledger_with_probe()
    payload_obj = {
        "model": MODEL_ID,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0,
        "max_completion_tokens": max_completion_tokens,
    }
    if expect_json:
        payload_obj["response_format"] = {"type": "json_object"}
    raw_bytes = json.dumps(payload_obj, ensure_ascii=False).encode("utf-8")
    in_hash = hashlib.sha256(raw_bytes).hexdigest()
    cache_file = CACHE_DIR / f"{task_id}__{stage}__{chunk_id}__{in_hash[:12]}.json"
    if cache_file.is_file():
        return json.loads(cache_file.read_text(encoding="utf-8"))

    cfg = gpt_ge_config.load("downstream")
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    t0 = time.perf_counter()
    http_status = 0
    resp_data = {}
    err_text = None
    url = cfg.base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {cfg.api_key}",
        "User-Agent": "AutoSkill-Research/1.0",
    }
    for attempt in range(4):
        http_status = 0
        err_text = None
        try:
            r = httpx.post(url, content=raw_bytes, headers=headers, verify=ssl_ctx, timeout=240.0)
            http_status = r.status_code
            if http_status >= 400:
                err_text = r.text
                if http_status in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                break
            resp_data = r.json()
            break
        except Exception as e:
            err_text = f"{type(e).__name__}: {e}"
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
                continue
            break
    dt = round(time.perf_counter() - t0, 3)

    if err_text is not None:
        raise RuntimeError(f"gpt-6.3-astra call failed ({task_id}/{stage}/{chunk_id}, HTTP {http_status}): {err_text[:500]}")

    returned_model = resp_data.get("model", "")
    usage = resp_data.get("usage") or {}
    pt = int(usage.get("prompt_tokens") or 0)
    ct = int(usage.get("completion_tokens") or 0)
    tt = int(usage.get("total_tokens") or (pt + ct))
    cached = int(((usage.get("prompt_tokens_details") or {}).get("cached_tokens")) or 0)
    content = resp_data["choices"][0]["message"]["content"]
    parsed = json.loads(content) if expect_json else {"text": content}

    result = {
        "task_id": task_id,
        "stage": stage,
        "isolation_mode": isolation_mode,
        "chunk_id": chunk_id,
        "requested_model": MODEL_ID,
        "returned_model": returned_model,
        "http_status": http_status,
        "latency_sec": dt,
        "usage": {"prompt_tokens": pt, "cached_tokens": cached, "completion_tokens": ct, "total_tokens": tt},
        "input_sha256": in_hash,
        "parsed": parsed,
    }
    cache_file.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    # Append ledger row
    existing_rows = sum(1 for _ in LEDGER_CSV.open(encoding="utf-8-sig")) - 1
    call_id = f"CALL-{existing_rows:04d}"
    with LEDGER_CSV.open("a", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writerow({
            "call_id": call_id,
            "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "task_id": task_id,
            "stage": stage,
            "isolation_mode": isolation_mode,
            "chunk_id": chunk_id,
            "requested_model": MODEL_ID,
            "returned_model": returned_model,
            "http_status": http_status,
            "latency_sec": dt,
            "prompt_tokens": pt,
            "cached_tokens": cached,
            "completion_tokens": ct,
            "total_tokens": tt,
            "input_sha256": in_hash,
            "output_cache_path": str(cache_file),
        })
    return result
