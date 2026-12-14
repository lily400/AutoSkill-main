"""Map a structured, registry-bounded selection to the existing read-only action."""
import json

from downstream_eval.integration.skill_use import SELECT, strict_json

SELECTION_MODE = "structured_uuid_v1"


def selection_format(skill_ids):
    fields = {"skills": {
        "type": "array",
        "items": {"type": "object", "additionalProperties": False,
                  "required": ["skill_id", "reason"],
                  "properties": {"skill_id": {"type": "string", "enum": sorted(skill_ids)},
                                 "reason": {"type": "string"}}},
    }, "skip_remaining": {"type": ["string", "null"]}}
    return {"type": "json_schema", "json_schema": {"name": "read_only_skill_selection",
            "strict": True, "schema": {"type": "object", "additionalProperties": False,
                                       "required": list(fields), "properties": fields}}}


def native_selection(response, skill_ids, trial_id):
    """Accept only a structured choice of registered IDs, never model-authored commands."""
    body = strict_json(response)
    if not isinstance(body, dict) or not isinstance(body.get("choices"), list) or len(body["choices"]) != 1:
        raise ValueError("Expected one response choice")
    choice = body["choices"][0]
    message = choice["message"]
    if (choice.get("finish_reason") != "stop" or message.get("role") != "assistant"
            or message.get("refusal") or message.get("tool_calls")):
        raise ValueError("Incomplete, refused or tool-producing selection")
    proposal = strict_json(message["content"])
    if not isinstance(proposal, dict) or set(proposal) != {"skills", "skip_remaining"} or not isinstance(proposal["skills"], list):
        raise ValueError("Invalid selection fields")
    choices = {}
    for row in proposal["skills"]:
        if not isinstance(row, dict) or set(row) != {"skill_id", "reason"}:
            raise ValueError("Invalid Skill choice fields")
        sid, reason = row["skill_id"], row["reason"]
        if not isinstance(sid, str) or sid not in skill_ids or sid in choices or not isinstance(reason, str) or not reason.strip():
            raise ValueError("Unknown, duplicate or unexplained Skill")
        choices[sid] = reason
    skip = proposal["skip_remaining"]
    if (skip is not None and (not isinstance(skip, str) or not skip.strip())) or (not choices and skip is None):
        raise ValueError("Empty selection requires an explicit reason")
    decision = {"trial_id": trial_id, "select": choices, "skip_remaining": skip}
    command = SELECT + json.dumps(decision, ensure_ascii=False, separators=(",", ":")) + "\n"
    message["content"] = json.dumps({"analysis": "Read the selected Skill references.",
        "plan": "Use the verified observation before implementation.",
        "commands": [{"keystrokes": command, "duration": 0.2}], "task_complete": False}, ensure_ascii=False)
    return json.dumps(body, ensure_ascii=False).encode("utf-8")
