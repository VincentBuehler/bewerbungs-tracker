"""Legt ein Skill-Profil und Beispiel-Bewerbungen an."""

from datetime import date, datetime, timedelta, timezone

from app.database import SessionLocal, engine
from app.models import Application, Base, Company, Skill, Status, StatusEvent

SKILLS = [
    ("Python", "Sprachen"),
    ("Java", "Sprachen"),
    ("JavaScript", "Sprachen"),
    ("HTML", "Frontend"),
    ("CSS", "Frontend"),
    ("SQL", "Datenbanken"),
    ("MySQL", "Datenbanken"),
    ("Git", "Werkzeuge"),
    ("OOP", "Konzepte"),
    ("Scrum", "Methoden"),
    ("Linux", "Systeme"),
    ("Netzwerktechnik", "Systeme"),
    ("Deutsch", "Sprachen"),
    ("Englisch", "Sprachen"),
]

JOB_AD_1 = """Praktikum Applikationsentwicklung (m/w/d)

Deine Aufgaben:
- Mitentwicklung von Webanwendungen mit Java und Spring Boot
- Arbeit mit relationalen Datenbanken (PostgreSQL, SQL)
- Umsetzung von REST-APIs
- Frontend-Anpassungen mit JavaScript, HTML und CSS
- Einsatz von Docker in der Entwicklungsumgebung

Dein Profil:
- Erste Erfahrung mit objektorientierter Programmierung (OOP)
- Kenntnisse in Git und agilen Methoden (Scrum)
- Interesse an Clean Code und Unit Tests
- Gute Deutsch- und Englischkenntnisse
"""

JOB_AD_2 = """Lernende/r Plattformentwicklung – Praktikum

Was dich erwartet:
- Betreuung von Linux-Servern und Netzwerktechnik
- Automatisierung mit Python und Bash
- Erste Schritte mit Docker und Kubernetes
- Monitoring und Fehleranalyse (DNS, TCP/IP, Firewall)
- Dokumentation im Team mit Git und Confluence

Das bringst du mit:
- Freude an IT-Support und Systemen
- Grundkenntnisse SQL
- Deutsch fliessend, Englisch von Vorteil
"""

JOB_AD_3 = """Praktikum Frontend Engineering

Aufgaben:
- Entwicklung moderner Oberflächen mit React und TypeScript
- Styling mit Tailwind und CSS
- Zusammenarbeit mit UX über Figma
- Testing mit Unit Tests, Code Reviews im Team
- Deployment über GitHub Actions

Anforderungen:
- Sicheres HTML, CSS, JavaScript
- Verständnis von REST-APIs
- Interesse an Barrierefreiheit und UI Design
"""

APPLICATIONS = [
    dict(
        company="Swisscom", role="Praktikum Applikationsentwicklung",
        status=Status.GESPRAECH, job_description=JOB_AD_1,
        applied_on=date.today() - timedelta(days=21),
        url="https://www.swisscom.ch/karriere",
        notes="Erstgespräch war gut, Zweitgespräch steht an.",
        history=[(Status.ENTWURF, Status.BEWORBEN, "Unterlagen abgeschickt"),
                 (Status.BEWORBEN, Status.GESPRAECH, "Einladung zum Erstgespräch")],
    ),
    dict(
        company="Post CH AG", role="Praktikum Plattformentwicklung",
        status=Status.BEWORBEN, job_description=JOB_AD_2,
        applied_on=date.today() - timedelta(days=9),
        deadline=date.today() + timedelta(days=2),
        history=[(Status.ENTWURF, Status.BEWORBEN, "Online-Formular ausgefüllt")],
    ),
    dict(
        company="Migros IT", role="Praktikum Frontend Engineering",
        status=Status.ENTWURF, job_description=JOB_AD_3,
        deadline=date.today() + timedelta(days=12),
        notes="Motivationsschreiben noch anpassen.",
        history=[],
    ),
    dict(
        company="SBB", role="Praktikum Software Engineering",
        status=Status.ABSAGE, job_description=JOB_AD_1,
        applied_on=date.today() - timedelta(days=45),
        history=[(Status.ENTWURF, Status.BEWORBEN, None),
                 (Status.BEWORBEN, Status.ABSAGE, "Absage nach Sichtung der Unterlagen")],
    ),
    dict(
        company="Zühlke", role="Praktikum Engineering",
        status=Status.ANGEBOT, job_description=JOB_AD_2,
        applied_on=date.today() - timedelta(days=30),
        history=[(Status.ENTWURF, Status.BEWORBEN, None),
                 (Status.BEWORBEN, Status.GESPRAECH, "Gespräch vor Ort"),
                 (Status.GESPRAECH, Status.ANGEBOT, "Zusage erhalten!")],
    ),
]


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(Application).count():
            print("Datenbank enthält bereits Daten – Seed übersprungen.")
            return

        db.add_all(Skill(name=name, category=category) for name, category in SKILLS)

        for data in APPLICATIONS:
            company = Company(name=data["company"])
            db.add(company)
            db.flush()

            application = Application(
                company_id=company.id,
                role=data["role"],
                status=data["status"],
                url=data.get("url"),
                applied_on=data.get("applied_on"),
                deadline=data.get("deadline"),
                notes=data.get("notes"),
                job_description=data["job_description"],
            )
            db.add(application)
            db.flush()

            # Ereignisse zeitlich staffeln, damit die Timeline realistisch wirkt.
            steps = len(data["history"]) + 1
            base = datetime.now(timezone.utc) - timedelta(days=7 * steps)

            db.add(
                StatusEvent(
                    application_id=application.id,
                    from_status=None,
                    to_status=Status.ENTWURF,
                    note="Bewerbung angelegt",
                    created_at=base,
                )
            )
            for step, (from_status, to_status, note) in enumerate(data["history"], start=1):
                db.add(
                    StatusEvent(
                        application_id=application.id,
                        from_status=from_status,
                        to_status=to_status,
                        note=note,
                        created_at=base + timedelta(days=7 * step),
                    )
                )

        db.commit()
        print(f"{len(SKILLS)} Skills und {len(APPLICATIONS)} Bewerbungen angelegt.")


if __name__ == "__main__":
    main()
