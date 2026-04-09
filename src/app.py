"""
High School Management System API

FastAPI app for viewing and signing up for extracurricular activities.
Now backed by a persistent SQLite database.
"""

from pathlib import Path
import os
import sqlite3
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "school.db"
MIGRATIONS_DIR = BASE_DIR / "migrations"

app = FastAPI(
    title="Mergington High School API",
    description="API for viewing and signing up for extracurricular activities",
)

app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")

SEED_ACTIVITIES = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"],
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"],
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"],
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"],
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"],
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"],
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"],
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"],
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"],
    },
}


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def apply_migrations(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    migration_files = sorted(MIGRATIONS_DIR.glob("*.sql"))
    for migration_file in migration_files:
        version = migration_file.name
        already_applied = connection.execute(
            "SELECT 1 FROM schema_migrations WHERE version = ?",
            (version,),
        ).fetchone()
        if already_applied:
            continue

        connection.executescript(migration_file.read_text(encoding="utf-8"))
        connection.execute(
            "INSERT INTO schema_migrations (version) VALUES (?)",
            (version,),
        )


def seed_initial_data(connection: sqlite3.Connection) -> None:
    existing_events = connection.execute("SELECT COUNT(1) AS count FROM events").fetchone()["count"]
    if existing_events > 0:
        return

    connection.execute(
        "INSERT INTO clubs (name, description, status) VALUES (?, ?, ?)",
        ("General Activities", "Default club for existing activities", "active"),
    )
    club_id = connection.execute("SELECT id FROM clubs WHERE name = ?", ("General Activities",)).fetchone()["id"]

    for activity_name, activity in SEED_ACTIVITIES.items():
        connection.execute(
            """
            INSERT INTO events (club_id, name, description, schedule_text, max_participants)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                club_id,
                activity_name,
                activity["description"],
                activity["schedule"],
                activity["max_participants"],
            ),
        )

        event_id = connection.execute(
            "SELECT id FROM events WHERE name = ?",
            (activity_name,),
        ).fetchone()["id"]

        for email in activity["participants"]:
            connection.execute(
                "INSERT OR IGNORE INTO users (email, role) VALUES (?, 'student')",
                (email,),
            )
            user_id = connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()["id"]
            connection.execute(
                """
                INSERT OR IGNORE INTO event_registrations (event_id, user_id, status)
                VALUES (?, ?, 'active')
                """,
                (event_id, user_id),
            )


def initialize_database() -> None:
    with get_connection() as connection:
        apply_migrations(connection)
        seed_initial_data(connection)
        connection.commit()


@app.on_event("startup")
def startup_event() -> None:
    initialize_database()


@app.get("/")
def root() -> RedirectResponse:
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities() -> dict[str, Any]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT
                e.id AS event_id,
                e.name,
                e.description,
                e.schedule_text,
                e.max_participants,
                u.email
            FROM events e
            LEFT JOIN event_registrations er
                ON er.event_id = e.id AND er.status = 'active'
            LEFT JOIN users u
                ON u.id = er.user_id
            ORDER BY e.name, u.email
            """
        ).fetchall()

    activities: dict[str, Any] = {}
    for row in rows:
        event_name = row["name"]
        if event_name not in activities:
            activities[event_name] = {
                "description": row["description"],
                "schedule": row["schedule_text"],
                "max_participants": row["max_participants"],
                "participants": [],
            }
        if row["email"] is not None:
            activities[event_name]["participants"].append(row["email"])

    return activities


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(activity_name: str, email: str) -> dict[str, str]:
    with get_connection() as connection:
        event = connection.execute(
            "SELECT id, max_participants FROM events WHERE name = ?",
            (activity_name,),
        ).fetchone()
        if event is None:
            raise HTTPException(status_code=404, detail="Activity not found")

        existing_registration = connection.execute(
            """
            SELECT 1
            FROM event_registrations er
            JOIN users u ON u.id = er.user_id
            WHERE er.event_id = ? AND er.status = 'active' AND u.email = ?
            """,
            (event["id"], email),
        ).fetchone()
        if existing_registration:
            raise HTTPException(status_code=400, detail="Student is already signed up")

        current_count = connection.execute(
            "SELECT COUNT(1) AS count FROM event_registrations WHERE event_id = ? AND status = 'active'",
            (event["id"],),
        ).fetchone()["count"]
        if current_count >= event["max_participants"]:
            raise HTTPException(status_code=400, detail="Activity is full")

        connection.execute("INSERT OR IGNORE INTO users (email, role) VALUES (?, 'student')", (email,))
        user_id = connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()["id"]

        connection.execute(
            "INSERT INTO event_registrations (event_id, user_id, status) VALUES (?, ?, 'active')",
            (event["id"], user_id),
        )
        connection.commit()

    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(activity_name: str, email: str) -> dict[str, str]:
    with get_connection() as connection:
        event = connection.execute("SELECT id FROM events WHERE name = ?", (activity_name,)).fetchone()
        if event is None:
            raise HTTPException(status_code=404, detail="Activity not found")

        user = connection.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if user is None:
            raise HTTPException(status_code=400, detail="Student is not signed up for this activity")

        deleted_rows = connection.execute(
            "DELETE FROM event_registrations WHERE event_id = ? AND user_id = ? AND status = 'active'",
            (event["id"], user["id"]),
        ).rowcount

        if deleted_rows == 0:
            raise HTTPException(status_code=400, detail="Student is not signed up for this activity")

        connection.commit()

    return {"message": f"Unregistered {email} from {activity_name}"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
