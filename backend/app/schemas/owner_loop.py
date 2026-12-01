# app/schemas/owner_loop.py

from pydantic import BaseModel, field_validator


class OwnerLoopTrigger(BaseModel):
    key: str
    record_type: str
    label: str
    description: str
    enabled: bool


class OwnerLoopSettingsResponse(BaseModel):
    triggers: list[OwnerLoopTrigger]


class OwnerLoopSettingsPatch(BaseModel):
    triggers: dict[str, bool]

    @field_validator("triggers")
    @classmethod
    def _size(cls, v: dict[str, bool]) -> dict[str, bool]:
        if len(v) > 50 or any(len(k) > 64 for k in v):
            raise ValueError("Too many trigger switches.")
        return v
