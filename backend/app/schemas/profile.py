import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ProfileResponse(BaseModel):
    id: uuid.UUID
    email: Optional[str] = None
    full_name: Optional[str] = Field(default=None, serialization_alias="fullName")
    role: str = "user"
    created_at: datetime = Field(..., serialization_alias="createdAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class UserStatsResponse(BaseModel):
    total_users: int = Field(default=0, description="Total registered users")
    new_today: int = Field(default=0, description="New users registered today (UTC)")
    new_last_7_days: int = Field(default=0, description="New users registered in the last 7 days")
    signed_in_today: int = Field(default=0, description="Users who signed in today (UTC)")
