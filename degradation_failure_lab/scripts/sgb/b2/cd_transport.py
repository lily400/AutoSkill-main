"""Bind B2 C/D outbound model parameters to the frozen pair and keep autonomous Skill-use-v1."""
import os

from downstream_eval.integration.skill_use import SkillUseGuard, digest, normalize, strict_json
from structured_selection import SELECTION_MODE, native_selection, selection_format


def guard_for_cd(seed, budget, task_path, work, *, selection_mode=None, expected_model=None):
    if selection_mode not in (None, SELECTION_MODE):
        raise ValueError("Unknown C/D selection mode")
    target_model = expected_model or "gpt-5.4-mini-2026-03-17"
    public = normalize((work / task_path / "instruction.md").read_text(encoding="utf-8")).strip()

    class CDGuard(SkillUseGuard):
        def instruction(self):
            if selection_mode is None or not self.metadata:
                return super().instruction()
            return self.context + (
                "\nFirst return the read-only structured Skill selection. Use exact Skill UUIDs from the index, "
                "give a relevance reason for each choice, and use skip_remaining for an explicit relevance decision "
                "about the remainder or null if undecided. Choose an empty list only with a skip reason. "
                "After the controller supplies the selected full bodies, use the normal native JSON response to solve the task."
            )

        def format_request(self, payload):
            if selection_mode and self.request_number == 0 and self.metadata:
                if "response_format" in payload:
                    self.stop("CD_COMPETING_SELECTION_FORMAT")
                return dict(payload, response_format=selection_format(self.metadata))
            return payload

        def adapt_response(self, status, raw):
            if not (selection_mode and self.request_number == 1 and self.metadata and 200 <= status < 300):
                return raw
            try:
                native = native_selection(raw, self.metadata, self.identity["trial_id"])
            except (TypeError, ValueError, KeyError):
                self.stop("CD_INVALID_STRUCTURED_SKILL_SELECTION")
            self.emit("cd_selection_normalized", wire_sha256=digest(raw), native_sha256=digest(native))
            return native

        def before_wire(self, payload, raw):
            fields = {"model", "temperature", "reasoning_effort", "max_completion_tokens",
                      "stream", "messages", "seed"}
            if selection_mode and self.request_number == 0 and self.metadata:
                if payload.get("response_format") != selection_format(self.metadata):
                    self.stop("CD_STRUCTURED_FORMAT_CHANGED")
                fields.add("response_format")
            if (not set(payload) <= fields
                    or payload.get("model") != target_model
                    or payload.get("max_completion_tokens") != budget["max_completion_tokens_per_request"]
                    or payload.get("temperature") != 0 or payload.get("reasoning_effort") != "none"
                    or type(payload.get("seed")) is not int or payload["seed"] != seed):
                self.stop("CD_MODEL_OR_PAIR_SEED")
            messages = payload.get("messages")
            if not messages or any(set(m) != {"role", "content"} or not isinstance(m["content"], str)
                                   for m in messages):
                self.stop("CD_REQUEST_SHAPE")
            texts = [normalize(m["content"]) for m in messages]
            combined = "\n".join(texts)
            if public not in combined or str(work) in combined or "/var/run/docker.sock" in combined:
                self.stop("CD_PUBLIC_CONTEXT_OR_PRIVATE_SCOPE")
            key = os.environ.get("ZHIZENGZENG_API_KEY")
            if key and key in combined:
                self.stop("CD_PROVIDER_CREDENTIAL_IN_BODY")
            assistant = [m["content"] for m in messages if m["role"] == "assistant"]
            if assistant != getattr(self, "_cd_history", []):
                self.stop("CD_CROSS_TRIAL_OR_CHANGED_HISTORY")
            super().before_wire(payload, raw)
            expected = [v["frame"] for v in self.observations.values()]
            if combined.count("<skill-use-v1-observation ") != len(expected):
                self.stop("CD_FOREIGN_OR_DUPLICATE_OBSERVATION")
            self.emit("cd_seed_verified", pair_seed=seed, requested_model=payload["model"])

        def after_wire(self, status, raw):
            if 200 <= status < 300:
                response = strict_json(raw)
                if response.get("model") != target_model:
                    self.stop("CD_INCORRECT_MODEL_RESPONSE")
                self.emit("cd_response_model", model=response["model"],
                          system_fingerprint=response.get("system_fingerprint"))
            super().after_wire(status, raw)
            self._cd_history = getattr(self, "_cd_history", []) + [self.wire_content]

    return CDGuard



def bank_metadata(stage):
    from harbor.agents.terminus_2.terminus_2 import Terminus2

    result = {}
    for file in sorted(stage.glob("*/SKILL.md")):
        values = Terminus2._parse_skill_frontmatter(file.read_text(encoding="utf-8"))
        if not values or not all(isinstance(values.get(k), str) and values[k] for k in ("name", "description")):
            raise ValueError(f"Invalid native Skill metadata: {file}")
        result[file.parent.name] = {k: values[k] for k in ("name", "description")}
    return result
