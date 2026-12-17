from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, with_config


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


@with_config(ConfigDict(str_to_lower=False))
@dataclass
class ConfiguredUserDataclass:
    name: str


class ParentWithConfiguredDataclass(BaseModel):
    model_config = ConfigDict(str_to_lower=True)
    user: ConfiguredUserDataclass


def demonstrate_config_boundaries():
    pydantic_model = Parent(user={"name": "JOHN"})
    pydantic_model_obj = Parent(user=User(name="JOHN"))

    stdlib_dataclass = ParentWithDataclass(user={"name": "JOHN"})
    stdlib_dataclass_obj = ParentWithDataclass(user=UserDataclass(name="JOHN"))

    configured_dataclass = ParentWithConfiguredDataclass(user={"name": "JOHN"})
    configured_dataclass_obj = ParentWithConfiguredDataclass(
        user=ConfiguredUserDataclass(name="JOHN")
    )

    # Use both dict and pre-instantiated nested objects to ensure both paths work.
    assert pydantic_model.user.name == pydantic_model_obj.user.name == "john"
    assert stdlib_dataclass.user.name == stdlib_dataclass_obj.user.name == "john"
    assert configured_dataclass.user.name == configured_dataclass_obj.user.name == "JOHN"

    return {
        "pydantic_model_boundary": pydantic_model.user.name,
        "stdlib_dataclass_inherits_parent": stdlib_dataclass.user.name,
        "configured_dataclass_boundary": configured_dataclass.user.name,
    }
