from pydantic import BaseModel, ConfigDict, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class UserCreate(BaseModel):
    email: str
    password: str
    organization_name: str | None = Field(
        default=None,
        min_length=1,
        max_length=128,
    )
