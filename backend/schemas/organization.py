from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr


OrganizationRole = Literal["owner", "admin", "member", "viewer"]


class OrganizationMemberCreate(BaseModel):
    email: EmailStr
    role: Literal["admin", "member", "viewer"] = "member"


class OrganizationMemberRoleUpdate(BaseModel):
    role: OrganizationRole


class OrganizationMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    email: EmailStr
    role: OrganizationRole
    created_at: datetime
