
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DeviceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=128)
    hostname: str = Field(min_length=1, max_length=255)
    operating_system: str = Field(min_length=1, max_length=128)


class DeviceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=128)
    hostname: str | None = Field(default=None, min_length=1, max_length=255)
    operating_system: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
    )


class DeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_id: int
    name: str
    hostname: str
    operating_system: str
    status: str
    last_seen: datetime | None
    created_at: datetime
