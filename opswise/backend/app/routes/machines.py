"""Machines and their configuration revisions."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(prefix="/machines", tags=["Machines"])


def get_machine_or_404(db: Session, machine_id: str) -> models.Machine:
    machine = db.get(models.Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=404, detail=f"Machine '{machine_id}' not found")
    return machine


@router.post("", response_model=schemas.MachineOut, status_code=201)
def register_machine(data: schemas.MachineCreate, db: Session = Depends(get_db)):
    if db.get(models.Machine, data.id):
        raise HTTPException(status_code=409, detail=f"Machine '{data.id}' already exists")
    machine = models.Machine(**data.model_dump())
    db.add(machine)
    db.commit()
    db.refresh(machine)
    return machine


@router.get("", response_model=list[schemas.MachineOut])
def list_machines(db: Session = Depends(get_db)):
    return db.scalars(select(models.Machine).order_by(models.Machine.id)).all()


@router.get("/{machine_id}", response_model=schemas.MachineOut)
def get_machine(machine_id: str, db: Session = Depends(get_db)):
    return get_machine_or_404(db, machine_id)


@router.put("/{machine_id}", response_model=schemas.MachineOut)
def update_machine(machine_id: str, data: schemas.MachineUpdate, db: Session = Depends(get_db)):
    machine = get_machine_or_404(db, machine_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(machine, field, value)
    db.commit()
    db.refresh(machine)
    return machine


# ---------- Configuration revisions ----------
@router.post("/{machine_id}/configurations", response_model=schemas.ConfigurationOut, status_code=201)
def add_configuration(machine_id: str, data: schemas.ConfigurationCreate, db: Session = Depends(get_db)):
    """Add a new configuration revision. It becomes the machine's current one."""
    get_machine_or_404(db, machine_id)
    existing = db.scalars(
        select(models.Configuration).where(
            models.Configuration.machine_id == machine_id,
            models.Configuration.revision == data.revision,
        )
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Revision '{data.revision}' already exists for this machine")

    # the old current revision is no longer current
    for old in db.scalars(
        select(models.Configuration).where(
            models.Configuration.machine_id == machine_id, models.Configuration.is_current
        )
    ):
        old.is_current = False

    config = models.Configuration(machine_id=machine_id, is_current=True, **data.model_dump())
    db.add(config)
    db.commit()
    db.refresh(config)
    return config


@router.get("/{machine_id}/configurations", response_model=list[schemas.ConfigurationOut])
def list_configurations(machine_id: str, db: Session = Depends(get_db)):
    get_machine_or_404(db, machine_id)
    return db.scalars(
        select(models.Configuration)
        .where(models.Configuration.machine_id == machine_id)
        .order_by(models.Configuration.id)
    ).all()


@router.get("/{machine_id}/incidents", response_model=list[schemas.IncidentOut])
def machine_incident_history(machine_id: str, db: Session = Depends(get_db)):
    get_machine_or_404(db, machine_id)
    return db.scalars(
        select(models.Incident)
        .where(models.Incident.machine_id == machine_id)
        .order_by(models.Incident.id.desc())
    ).all()
