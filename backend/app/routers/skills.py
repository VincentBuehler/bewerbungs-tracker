from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import crud, matching, schemas
from ..database import get_db

router = APIRouter(prefix="/api", tags=["skills"])


@router.get("/skills", response_model=list[schemas.Skill])
def list_skills(db: Session = Depends(get_db)):
    return crud.get_skills(db)


@router.post("/skills", response_model=schemas.Skill, status_code=201)
def create_skill(skill: schemas.SkillCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_skill(db, skill)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Skill existiert bereits")


@router.delete("/skills/{skill_id}", status_code=204)
def delete_skill(skill_id: int, db: Session = Depends(get_db)):
    skill = crud.get_skill(db, skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail="Skill nicht gefunden")
    crud.delete_skill(db, skill)


class _MatchRequest(BaseModel):
    text: str


@router.post("/match", response_model=schemas.MatchResult)
def match_text(payload: _MatchRequest, db: Session = Depends(get_db)):
    """Anzeigentext ad-hoc prüfen, ohne ihn zu speichern."""
    return matching.match_job_description(payload.text, crud.get_skills(db))
