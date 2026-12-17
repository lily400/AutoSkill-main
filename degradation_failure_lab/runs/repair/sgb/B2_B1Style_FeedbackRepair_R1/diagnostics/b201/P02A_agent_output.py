from __future__ import annotations

from dataclasses import dataclass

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
class ParentConfiguredUserDataclass:
    __pydantic_config__ = ConfigDict(str_to_lower=False)
    name: str


class ParentWithConfiguredDataclass(BaseModel):
    model_config = ConfigDict(str_to_lower=True)
    user: ParentConfiguredUserDataclass


def demonstrate_config_boundaries() -> dict:
    return {
        "pydantic_model_boundary": Parent(user={"name": "JOHN"}).user.name,
        "stdlib_dataclass_inherits_parent": ParentWithDataclass(user={"name": "JOHN"}).user.name,
        "configured_dataclass_boundary": ParentWithConfiguredDataclass(user={"name": "JOHN"}).user.name,
    }
