"""Database tables: Machine, Configuration, Incident, Repair, Feedback."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String, primary_key=True)  # e.g. "P-101"
    name: Mapped[str] = mapped_column(String)
    machine_type: Mapped[str] = mapped_column(String)  # e.g. "pump"
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    configurations: Mapped[list["Configuration"]] = relationship(back_populates="machine")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="machine")


class Configuration(Base):
    """One revision of a machine's setup (parts, settings). Newest revision is_current=True."""

    __tablename__ = "configurations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"))
    revision: Mapped[str] = mapped_column(String)  # e.g. "R1", "R2"
    details: Mapped[str] = mapped_column(Text)  # e.g. "Cooling fan model X, coolant 20L"
    effective_date: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)

    machine: Mapped["Machine"] = relationship(back_populates="configurations")


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id"))
    config_revision: Mapped[str | None] = mapped_column(String, nullable=True)
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String)  # low / medium / high / critical
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String, default="open")  # open / pending_verification / resolved
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    machine: Mapped["Machine"] = relationship(back_populates="incidents")
    repairs: Mapped[list["Repair"]] = relationship(back_populates="incident")
    feedback: Mapped[list["Feedback"]] = relationship(back_populates="incident")


class Repair(Base):
    __tablename__ = "repairs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    root_cause: Mapped[str] = mapped_column(Text)
    steps: Mapped[str] = mapped_column(Text)
    outcome: Mapped[str] = mapped_column(String)  # worked / failed / partial
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    incident: Mapped["Incident"] = relationship(back_populates="repairs")


class Feedback(Base):
    """Technician's verdict on an AI recommendation."""

    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    incident_id: Mapped[int] = mapped_column(ForeignKey("incidents.id"))
    verdict: Mapped[str] = mapped_column(String)  # confirm / reject / correct
    correction: Mapped[str | None] = mapped_column(Text, nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    incident: Mapped["Incident"] = relationship(back_populates="feedback")
