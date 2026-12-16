"""Load the B2 GPT.GE credentials without modifying process-wide settings."""
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values


ENV_FILE = Path(__file__).resolve().parents[3] / ".env.gpt-ge"


@dataclass(frozen=True)
class ModelConfig:
    base_url: str
    model: str
    api_key: str = field(repr=False)


def load(chain: str, env_file: Path = ENV_FILE) -> ModelConfig:
    if chain not in ("upstream", "downstream"):
        raise ValueError("Invalid B2 model chain")
    values = dotenv_values(env_file, interpolate=False, encoding="utf-8-sig")
    prefix = "GPT_GE_" + chain.upper()
    names = ("GPT_GE_BASE_URL", f"{prefix}_MODEL", f"{prefix}_API_KEY")
    base_url, model, api_key = ((values.get(name) or "").strip() for name in names)
    missing = [name for name, value in zip(names, (base_url, model, api_key)) if not value]
    if missing:
        raise ValueError("Missing GPT.GE configuration: " + ", ".join(missing))
    base_url = base_url.rstrip("/")
    try:
        url = urlsplit(base_url)
    except ValueError:
        raise ValueError("Invalid GPT_GE_BASE_URL") from None
    if (url.scheme != "https" or url.hostname != "api.gpt.ge" or
            url.netloc != "api.gpt.ge" or url.path != "/v1" or url.query or url.fragment):
        raise ValueError("GPT_GE_BASE_URL must match the verified OpenAI console endpoint")
    if any(char.isspace() for char in model) or any(char.isspace() for char in api_key):
        raise ValueError("Invalid whitespace in GPT.GE model ID or credential")
    return ModelConfig(base_url, model, api_key)
