import enum
from datetime import date, datetime, timezone

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Status(str, enum.Enum):
    ENTWURF = "entwurf"
    BEWORBEN = "beworben"
    GESPRAECH = "gespraech"
    ANGEBOT = "angebot"
    ABSAGE = "absage"
    ZURUECKGEZOGEN = "zurueckgezogen"


#: Reihenfolge der Kanban-Spalten im Frontend.
STATUS_ORDER = [
    Status.ENTWURF,
    Status.BEWORBEN,
    Status.GESPRAECH,
    Status.ANGEBOT,
    Status.ABSAGE,
]


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    website = Column(String(255), nullable=True)
    location = Column(String(120), nullable=True)
    industry = Column(String(120), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    applications = relationship(
        "Application", back_populates="company", cascade="all, delete-orphan"
    )


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    role = Column(String(150), nullable=False)
    url = Column(String(500), nullable=True)
    status = Column(Enum(Status), nullable=False, default=Status.ENTWURF, index=True)
    applied_on = Column(Date, nullable=True)
    deadline = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)
    job_description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    company = relationship("Company", back_populates="applications")
    events = relationship(
        "StatusEvent",
        back_populates="application",
        cascade="all, delete-orphan",
        order_by="StatusEvent.created_at",
    )


class StatusEvent(Base):
    """Ein Statuswechsel einer Bewerbung – bildet die Timeline."""

    __tablename__ = "status_events"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(
        Integer, ForeignKey("applications.id"), nullable=False, index=True
    )
    from_status = Column(Enum(Status), nullable=True)
    to_status = Column(Enum(Status), nullable=False)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    application = relationship("Application", back_populates="events")


class Skill(Base):
    """Ein Eintrag im eigenen Skill-Profil, gegen das Stellenanzeigen geprüft werden."""

    __tablename__ = "skills"
    __table_args__ = (UniqueConstraint("name", name="uq_skill_name"),)

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), nullable=False)
    category = Column(String(60), nullable=True)
    #: Kommaseparierte Schreibvarianten, z.B. "js, ecmascript" für JavaScript.
    aliases = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
