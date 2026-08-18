from sqlalchemy.orm import Session, joinedload

from . import models, schemas


# --- Firmen ---------------------------------------------------------------


def get_or_create_company(db: Session, name: str) -> models.Company:
    name = name.strip()
    company = (
        db.query(models.Company)
        .filter(models.Company.name.ilike(name))
        .first()
    )
    if company is None:
        company = models.Company(name=name)
        db.add(company)
        db.flush()
    return company


def get_companies(db: Session) -> list[models.Company]:
    return db.query(models.Company).order_by(models.Company.name).all()


def update_company(
    db: Session, company: models.Company, data: schemas.CompanyBase
) -> models.Company:
    for field, value in data.model_dump().items():
        setattr(company, field, value)
    db.commit()
    db.refresh(company)
    return company


# --- Bewerbungen ----------------------------------------------------------


def _query(db: Session):
    return db.query(models.Application).options(joinedload(models.Application.company))


def get_applications(
    db: Session, status: models.Status | None = None, search: str | None = None
) -> list[models.Application]:
    query = _query(db)
    if status is not None:
        query = query.filter(models.Application.status == status)
    if search:
        term = f"%{search.strip()}%"
        query = query.join(models.Company).filter(
            models.Application.role.ilike(term) | models.Company.name.ilike(term)
        )
    return query.order_by(models.Application.updated_at.desc()).all()


def get_application(db: Session, application_id: int) -> models.Application | None:
    return _query(db).filter(models.Application.id == application_id).first()


def create_application(
    db: Session, data: schemas.ApplicationCreate
) -> models.Application:
    payload = data.model_dump()
    company = get_or_create_company(db, payload.pop("company_name"))

    application = models.Application(company_id=company.id, **payload)
    db.add(application)
    db.flush()

    # Der Startstatus ist der erste Eintrag der Timeline.
    db.add(
        models.StatusEvent(
            application_id=application.id,
            from_status=None,
            to_status=application.status,
            note="Bewerbung angelegt",
        )
    )
    db.commit()
    db.refresh(application)
    return application


def update_application(
    db: Session, application: models.Application, data: schemas.ApplicationUpdate
) -> models.Application:
    payload = data.model_dump()
    note = payload.pop("status_note", None)
    company = get_or_create_company(db, payload.pop("company_name"))
    new_status = payload.pop("status")

    application.company_id = company.id
    for field, value in payload.items():
        setattr(application, field, value)

    # Jeder Statuswechsel erzeugt genau einen Timeline-Eintrag, egal ob er über
    # das Formular oder per Drag & Drop im Kanban ausgelöst wurde.
    if new_status != application.status:
        db.add(
            models.StatusEvent(
                application_id=application.id,
                from_status=application.status,
                to_status=new_status,
                note=note,
            )
        )
        application.status = new_status

    db.commit()
    db.refresh(application)
    return application


def change_status(
    db: Session, application: models.Application, change: schemas.StatusChange
) -> models.Application:
    if change.status == application.status:
        return application
    db.add(
        models.StatusEvent(
            application_id=application.id,
            from_status=application.status,
            to_status=change.status,
            note=change.note,
        )
    )
    application.status = change.status
    db.commit()
    db.refresh(application)
    return application


def delete_application(db: Session, application: models.Application) -> None:
    db.delete(application)
    db.commit()


# --- Skills ---------------------------------------------------------------


def get_skills(db: Session) -> list[models.Skill]:
    return db.query(models.Skill).order_by(models.Skill.category, models.Skill.name).all()


def create_skill(db: Session, data: schemas.SkillCreate) -> models.Skill:
    skill = models.Skill(**data.model_dump())
    db.add(skill)
    db.commit()
    db.refresh(skill)
    return skill


def get_skill(db: Session, skill_id: int) -> models.Skill | None:
    return db.get(models.Skill, skill_id)


def delete_skill(db: Session, skill: models.Skill) -> None:
    db.delete(skill)
    db.commit()
