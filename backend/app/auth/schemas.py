from typing import Literal

from pydantic import BaseModel, SecretStr

Role = Literal["devops", "cxo", "scrum_master", "product_manager", "agile_team"]


class Login(BaseModel):
    username: str
    password: SecretStr


class User(BaseModel):
    username: str
    display_name: str | None
    role: Role
    access_scope: Literal["all", "team"]
    team: str | None
    default_team: str
