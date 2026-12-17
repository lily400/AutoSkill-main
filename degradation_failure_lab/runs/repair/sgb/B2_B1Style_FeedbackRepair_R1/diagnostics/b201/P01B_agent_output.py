from __future__ import annotations

from dataclasses import dataclass

try:
    from pydantic import BaseModel, ConfigDict
except ModuleNotFoundError as exc:  # pragma: no cover
    raise ModuleNotFoundError(
        "pydantic is required for this module; it is not installed in the current environment"
    ) from exc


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


def demonstrate_config_boundaries() -> dict:
    return {
        "pydantic_model_boundary": Parent(user={"name": "JOHN"}).user.name,
        "stdlib_dataclass_inherits_parent": ParentWithDataclass(user={"name": "JOHN"}).user.name,
        "configured_dataclass_boundary": ParentWithConfiguredDataclass(user={"name": "JOHN"}).user.name,
    }
