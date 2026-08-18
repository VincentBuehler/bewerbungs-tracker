from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from .models import Status


class CompanyBase(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    website: Optional[str] = Field(default=None, max_length=255)
    location: Optional[str] = Field(default=None, max_length=120)
    industry: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = None


class CompanyCreate(CompanyBase):
    pass


class Company(CompanyBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class StatusEvent(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    from_status: Optional[Status]
    to_status: Status
    note: Optional[str]
    created_at: datetime


class ApplicationBase(BaseModel):
    role: str = Field(min_length=1, max_length=150)
    url: Optional[str] = Field(default=None, max_length=500)
    status: Status = Status.ENTWURF
    applied_on: Optional[date] = None
    deadline: Optional[date] = None
    notes: Optional[str] = None
    job_description: Optional[str] = None


class ApplicationCreate(ApplicationBase):
    #: Firma wird über den Namen angelegt oder wiederverwendet.
    company_name: str = Field(min_length=1, max_length=120)


class ApplicationUpdate(ApplicationBase):
    company_name: str = Field(min_length=1, max_length=120)
    status_note: Optional[str] = None


class Application(ApplicationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company: Company
    created_at: datetime
    updated_at: datetime


class ApplicationDetail(Application):
    events: list[StatusEvent] = []


class StatusChange(BaseModel):
    status: Status
    note: Optional[str] = None


class SkillBase(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: Optional[str] = Field(default=None, max_length=60)
    aliases: Optional[str] = Field(default=None, max_length=255)


class SkillCreate(SkillBase):
    pass


class Skill(SkillBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class SkillMatch(BaseModel):
    skill: str
    category: Optional[str]
    matched_term: str
    occurrences: int


class MatchResult(BaseModel):
    score: float
    matched: list[SkillMatch]
    missing: list[str]
    #: Häufige Begriffe der Anzeige, die in keinem Skill vorkommen.
    unknown_terms: list[str]
