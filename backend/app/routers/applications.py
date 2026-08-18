from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import crud, matching, schemas
from ..database import get_db
from ..models import STATUS_ORDER, Status

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=list[schemas.Application])
def list_applications(
    status: Status | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    return crud.get_applications(db, status=status, search=search)


@router.get("/board")
def kanban_board(db: Session = Depends(get_db)):
    """Bewerbungen nach Status gruppiert, in fester Spaltenreihenfolge."""
    applications = crud.get_applications(db)
    columns = []
    for status in STATUS_ORDER:
        items = [a for a in applications if a.status == status]
        columns.append(
            {
                "status": status.value,
                "count": len(items),
                "applications": [
                    schemas.Application.model_validate(a).model_dump(mode="json")
                    for a in items
                ],
            }
        )
    return columns


@router.post("", response_model=schemas.Application, status_code=201)
def create_application(
    application: schemas.ApplicationCreate, db: Session = Depends(get_db)
):
    return crud.create_application(db, application)


@router.get("/{application_id}", response_model=schemas.ApplicationDetail)
def get_application(application_id: int, db: Session = Depends(get_db)):
    application = crud.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden")
    return application


@router.put("/{application_id}", response_model=schemas.Application)
def update_application(
    application_id: int,
    data: schemas.ApplicationUpdate,
    db: Session = Depends(get_db),
):
    application = crud.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden")
    return crud.update_application(db, application, data)


@router.patch("/{application_id}/status", response_model=schemas.Application)
def change_status(
    application_id: int, change: schemas.StatusChange, db: Session = Depends(get_db)
):
    application = crud.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden")
    return crud.change_status(db, application, change)


@router.delete("/{application_id}", status_code=204)
def delete_application(application_id: int, db: Session = Depends(get_db)):
    application = crud.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden")
    crud.delete_application(db, application)


@router.get("/{application_id}/match", response_model=schemas.MatchResult)
def match_application(application_id: int, db: Session = Depends(get_db)):
    application = crud.get_application(db, application_id)
    if application is None:
        raise HTTPException(status_code=404, detail="Bewerbung nicht gefunden")
    if not application.job_description:
        raise HTTPException(
            status_code=400,
            detail="Für diese Bewerbung ist kein Stellenanzeigen-Text hinterlegt",
        )
    return matching.match_job_description(
        application.job_description, crud.get_skills(db)
    )
