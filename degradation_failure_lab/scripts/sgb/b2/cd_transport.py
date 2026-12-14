"""Bind B2 C/D outbound model parameters to the frozen pair and keep autonomous Skill-use-v1."""
import os

from downstream_eval.integration.skill_use import SkillUseGuard, normalize, strict_json


def guard_for_cd(seed, budget, task_path, work):
    public = normalize((work / task_path / "instruction.md").read_text(encoding="utf-8")).strip()

    class CDGuard(SkillUseGuard):
        def before_wire(self, payload, raw):
            if (not set(payload) <= {"model", "temperature", "reasoning_effort", "max_completion_tokens",
                                    "stream", "messages", "seed"}
                    or payload.get("model") != "gpt-5.4-mini-2026-03-17"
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
                if response.get("model") != "gpt-5.4-mini-2026-03-17":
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
