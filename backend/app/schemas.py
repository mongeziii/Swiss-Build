from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator

class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=160)
    password: str = Field(min_length=1, max_length=200)

class ChatIn(BaseModel):
    role: Literal["executive_assistant", "business_analyst", "reporting_specialist", "supplier_analyst", "document_assistant"] = "executive_assistant"
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="default", max_length=64, pattern=r"^[A-Za-z0-9_-]+$")

class LetterIn(BaseModel):
    audience: str = Field(min_length=2, max_length=80)
    purpose: str = Field(min_length=3, max_length=200)
    details: str = Field(default="", max_length=2000)

class MeetingBriefIn(BaseModel):
    topic: str = Field(min_length=3, max_length=200)
    attendees: str = Field(default="", max_length=300)

class ApprovalIn(BaseModel):
    action_type: Literal["send_email", "create_event", "update_record"]
    summary: str = Field(min_length=3, max_length=300)
    payload: dict

class DecisionIn(BaseModel):
    approve: bool

class JobUpdateIn(BaseModel):
    schedule_cron: str | None = Field(default=None, max_length=60)
    enabled: bool | None = None

    @field_validator("schedule_cron")
    @classmethod
    def valid_cron(cls, v):
        if v is None: return v
        from apscheduler.triggers.cron import CronTrigger
        try: CronTrigger.from_crontab(v)
        except Exception: raise ValueError("Invalid cron expression (5 fields, e.g. '0 6 * * 1-5')")
        return v

class DocUploadIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    department: str = Field(default="Executive Office", max_length=80)
    classification: Literal["public", "internal", "confidential"] = "internal"
    content: str = Field(min_length=1, max_length=50000)
