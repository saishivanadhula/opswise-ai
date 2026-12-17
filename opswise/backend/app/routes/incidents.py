"""Incidents, repair outcomes, technician feedback, analysis and dashboard."""
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from .machines import get_machine_or_404

router = APIRouter(tags=["Incidents"])


def get_incident_or_404(db: Session, incident_id: int) -> models.Incident:
    incident = db.get(models.Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found")
    return incident


def current_revision(db: Session, machine_id: str) -> str | None:
    config = db.scalars(
        select(models.Configuration).where(
            models.Configuration.machine_id == machine_id, models.Configuration.is_current
        )
    ).first()
    return config.revision if config else None


# ---------- Incidents ----------
@router.post("/incidents", response_model=schemas.IncidentOut, status_code=201)
def submit_incident(data: schemas.IncidentCreate, db: Session = Depends(get_db)):
    get_machine_or_404(db, data.machine_id)
    values = data.model_dump()
    if not values["config_revision"]:
        values["config_revision"] = current_revision(db, data.machine_id)
    incident = models.Incident(**values, status="open")
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/incidents", response_model=list[schemas.IncidentOut])
def list_incidents(
    machine_id: str | None = None,
    status: schemas.Status | None = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    query = select(models.Incident).order_by(models.Incident.id.desc()).limit(min(limit, 200))
    if machine_id:
        query = query.where(models.Incident.machine_id == machine_id)
    if status:
        query = query.where(models.Incident.status == status)
    return db.scalars(query).all()


@router.get("/incidents/{incident_id}", response_model=schemas.IncidentOut)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    return get_incident_or_404(db, incident_id)


# ---------- Repair outcome ----------
@router.post("/incidents/{incident_id}/repairs", response_model=schemas.RepairOut, status_code=201)
def save_repair(incident_id: int, data: schemas.RepairCreate, db: Session = Depends(get_db)):
    incident = get_incident_or_404(db, incident_id)
    repair = models.Repair(incident_id=incident_id, **data.model_dump())
    db.add(repair)
    incident.status = "resolved" if data.outcome == "worked" else "pending_verification"
    db.commit()
    db.refresh(repair)
    return repair


@router.get("/incidents/{incident_id}/repairs", response_model=list[schemas.RepairOut])
def list_repairs(incident_id: int, db: Session = Depends(get_db)):
    get_incident_or_404(db, incident_id)
    return db.scalars(select(models.Repair).where(models.Repair.incident_id == incident_id)).all()


# ---------- Technician feedback ----------
@router.post("/incidents/{incident_id}/feedback", response_model=schemas.FeedbackOut, status_code=201)
def save_feedback(incident_id: int, data: schemas.FeedbackCreate, db: Session = Depends(get_db)):
    get_incident_or_404(db, incident_id)
    if data.verdict == "correct" and not data.correction:
        raise HTTPException(status_code=422, detail="A 'correction' is required when verdict is 'correct'")
    feedback = models.Feedback(incident_id=incident_id, **data.model_dump())
    db.add(feedback)
    db.commit()
    db.refresh(feedback)
    return feedback


# ---------- Analysis (placeholder until Member 4's AI module is connected) ----------
@router.post("/incidents/{incident_id}/analyze", response_model=schemas.AnalysisOut)
def analyze_incident(incident_id: int, db: Session = Depends(get_db)):
    """
    The backend's job here is to gather the data and pass it to the AI module.
    For now it does a simple check itself: find earlier repairs on the same machine
    and flag if the configuration changed since then.
    TODO: replace the body below with a call to Member 4's module (and Member 3's memory).
    """
    incident = get_incident_or_404(db, incident_id)
    now_revision = current_revision(db, incident.machine_id) or incident.config_revision

    rows = db.execute(
        select(models.Repair, models.Incident)
        .join(models.Incident, models.Repair.incident_id == models.Incident.id)
        .where(models.Incident.machine_id == incident.machine_id, models.Incident.id != incident_id)
        .order_by(models.Repair.id.desc())
    ).all()

    past = [
        schemas.PastRepair(
            incident_id=inc.id,
            description=inc.description,
            root_cause=rep.root_cause,
            steps=rep.steps,
            outcome=rep.outcome,
            repair_config_revision=inc.config_revision,
            config_changed=inc.config_revision != now_revision,
        )
        for rep, inc in rows
    ]

    warnings = []
    if not past:
        warnings.append("No earlier repairs found for this machine. Technician must diagnose manually.")
    for p in past:
        if p.config_changed:
            warnings.append(
                f"Incident {p.incident_id}: the machine configuration changed "
                f"({p.repair_config_revision} -> {now_revision}) since that repair. "
                "Check the latest approved maintenance procedure before reusing it."
            )

    incident.status = "pending_verification"
    db.commit()

    return schemas.AnalysisOut(
        incident_id=incident_id,
        current_config_revision=now_revision,
        past_repairs=past,
        warnings=warnings,
        recommendation=(
            "Placeholder result: AI module not connected yet. "
            "Review the past repairs and warnings, then confirm with a technician."
        ),
        needs_verification=True,
        source="placeholder",
    )


# ---------- Dashboard ----------
@router.get("/dashboard/summary", response_model=schemas.DashboardSummary, tags=["Dashboard"])
def dashboard_summary(db: Session = Depends(get_db)):
    incidents = db.scalars(select(models.Incident)).all()
    status_count = Counter(i.status for i in incidents)
    machine_count = Counter(i.machine_id for i in incidents)
    return schemas.DashboardSummary(
        total_incidents=len(incidents),
        open_incidents=status_count["open"],
        pending_verification=status_count["pending_verification"],
        resolved_incidents=status_count["resolved"],
        recurring_faults=[
            {"machine_id": m, "incident_count": c} for m, c in machine_count.most_common() if c > 1
        ],
    )
