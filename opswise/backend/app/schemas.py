"""Pydantic schemas: the JSON shapes the API accepts and returns."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Severity = Literal["low", "medium", "high", "critical"]
Status = Literal["open", "pending_verification", "resolved"]
Outcome = Literal["worked", "failed", "partial"]
Verdict = Literal["confirm", "reject", "correct"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---------- Machines ----------
class MachineCreate(BaseModel):
    id: str = Field(min_length=1, max_length=50, examples=["P-101"])
    name: str = Field(min_length=1, examples=["Cooling Water Pump"])
    machine_type: str = Field(min_length=1, examples=["pump"])
    location: str | None = None


class MachineUpdate(BaseModel):
    name: str | None = None
    machine_type: str | None = None
    location: str | None = None


class MachineOut(ORM):
    id: str
    name: str
    machine_type: str
    location: str | None
    created_at: datetime


# ---------- Configurations ----------
class ConfigurationCreate(BaseModel):
    revision: str = Field(min_length=1, examples=["R2"])
    details: str = Field(min_length=1, examples=["Cooling fan model X2, coolant 20L"])


class ConfigurationOut(ORM):
    id: int
    machine_id: str
    revision: str
    details: str
    effective_date: datetime
    is_current: bool


# ---------- Incidents ----------
class IncidentCreate(BaseModel):
    machine_id: str
    description: str = Field(min_length=5, examples=["Pump overheating after 20 minutes"])
    severity: Severity
    observations: str | None = None
    # Optional: if empty, the machine's current configuration revision is used
    config_revision: str | None = None


class IncidentOut(ORM):
    id: int
    machine_id: str
    config_revision: str | None
    description: str
    severity: str
    observations: str | None
    status: str
    created_at: datetime


# ---------- Repairs & Feedback ----------
class RepairCreate(BaseModel):
    root_cause: str = Field(min_length=3)
    steps: str = Field(min_length=3)
    outcome: Outcome


class RepairOut(ORM):
    id: int
    incident_id: int
    root_cause: str
    steps: str
    outcome: str
    created_at: datetime


class FeedbackCreate(BaseModel):
    verdict: Verdict
    correction: str | None = None  # use when verdict == "correct"
    comment: str | None = None


class FeedbackOut(ORM):
    id: int
    incident_id: int
    verdict: str
    correction: str | None
    comment: str | None
    created_at: datetime


# ---------- Analysis & dashboard ----------
class PastRepair(BaseModel):
    incident_id: int
    description: str
    root_cause: str
    steps: str
    outcome: str
    repair_config_revision: str | None
    config_changed: bool  # True if the machine's configuration changed since that repair


class AnalysisOut(BaseModel):
    incident_id: int
    current_config_revision: str | None
    past_repairs: list[PastRepair]
    warnings: list[str]
    recommendation: str
    needs_verification: bool
    source: str  # "placeholder" until Member 4's AI module is connected


class DashboardSummary(BaseModel):
    total_incidents: int
    open_incidents: int
    pending_verification: int
    resolved_incidents: int
    recurring_faults: list[dict]  # machines with more than one incident
