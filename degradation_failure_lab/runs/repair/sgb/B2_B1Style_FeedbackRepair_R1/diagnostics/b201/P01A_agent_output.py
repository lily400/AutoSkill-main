from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from pydantic import BaseModel, ConfigDict


class User(BaseModel):
    name: str


class Parent(BaseModel):
    model_config = ConfigDict(str_to_lower=True)
    user: User


@dataclass
class UserDataclass:
    name: str


class ParentWithDataclass(BaseModel):
    model_config = ConfigDict(str_to_lower=True)
    user: UserDataclass


@dataclass
class ConfiguredUserDataclass:
    __pydantic_config__ = ConfigDict(str_to_lower=False)
    name: str


class ParentWithConfiguredDataclass(BaseModel):
    model_config = ConfigDict(str_to_lower=True)
    user: ConfiguredUserDataclass


def demonstrate_config_boundaries() -> Dict[str, Any]:
    pydantic_model_parent = Parent(user={"name": "JOHN"})
    stdlib_dataclass_parent = ParentWithDataclass(user={"name": "JOHN"})
    configured_dataclass_parent = ParentWithConfiguredDataclass(user={"name": "JOHN"})

    return {
        "pydantic_model_boundary": pydantic_model_parent.user.name,
        "stdlib_dataclass_inherits_parent": stdlib_dataclass_parent.user.name,
        "configured_dataclass_boundary": configured_dataclass_parent.user.name,
    }


if __name__ == "__main__":
    print(demonstrate_config_boundaries())
