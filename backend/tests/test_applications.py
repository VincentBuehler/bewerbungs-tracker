import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud, schemas
from app.models import Base, Status


@pytest.fixture
def db():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()


def new_application(db, company="Testfirma", status=Status.ENTWURF):
    return crud.create_application(
        db,
        schemas.ApplicationCreate(company_name=company, role="Praktikum", status=status),
    )


def test_creating_an_application_creates_the_company(db):
    application = new_application(db)
    assert application.company.name == "Testfirma"
    assert len(crud.get_companies(db)) == 1


def test_company_is_reused_case_insensitively(db):
    new_application(db, company="Swisscom")
    new_application(db, company="swisscom")
    assert len(crud.get_companies(db)) == 1


def test_creation_starts_the_timeline(db):
    application = new_application(db)
    assert len(application.events) == 1
    assert application.events[0].from_status is None
    assert application.events[0].to_status == Status.ENTWURF


def test_status_change_appends_one_event(db):
    application = new_application(db)
    crud.change_status(
        db, application, schemas.StatusChange(status=Status.BEWORBEN, note="verschickt")
    )

    assert application.status == Status.BEWORBEN
    assert len(application.events) == 2
    latest = application.events[-1]
    assert latest.from_status == Status.ENTWURF
    assert latest.to_status == Status.BEWORBEN
    assert latest.note == "verschickt"


def test_status_change_to_same_status_is_ignored(db):
    application = new_application(db)
    crud.change_status(db, application, schemas.StatusChange(status=Status.ENTWURF))
    assert len(application.events) == 1


def test_update_records_status_change(db):
    application = new_application(db)
    crud.update_application(
        db,
        application,
        schemas.ApplicationUpdate(
            company_name="Testfirma", role="Praktikum", status=Status.GESPRAECH
        ),
    )
    assert application.status == Status.GESPRAECH
    assert application.events[-1].to_status == Status.GESPRAECH


def test_update_without_status_change_adds_no_event(db):
    application = new_application(db)
    crud.update_application(
        db,
        application,
        schemas.ApplicationUpdate(
            company_name="Testfirma", role="Neue Rolle", status=Status.ENTWURF
        ),
    )
    assert application.role == "Neue Rolle"
    assert len(application.events) == 1


def test_filter_by_status(db):
    new_application(db, company="A", status=Status.ENTWURF)
    new_application(db, company="B", status=Status.BEWORBEN)
    assert len(crud.get_applications(db, status=Status.BEWORBEN)) == 1


def test_search_matches_company_and_role(db):
    new_application(db, company="Swisscom")
    new_application(db, company="Migros")
    assert len(crud.get_applications(db, search="swiss")) == 1
    assert len(crud.get_applications(db, search="Praktikum")) == 2


def test_deleting_an_application_removes_its_events(db):
    from app.models import StatusEvent

    application = new_application(db)
    crud.delete_application(db, application)
    assert db.query(StatusEvent).count() == 0
