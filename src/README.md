# Mergington High School Activities API

FastAPI application for managing extracurricular activity registrations.

## What Changed

The app now uses a persistent SQLite database instead of in-memory data.

### Core Domain Models

- `users`
- `clubs`
- `club_memberships`
- `events`
- `event_registrations`

### Migration Files

Database migrations are stored in `src/migrations/`.

- `001_initial_schema.sql` creates the initial domain tables.

At startup, the app applies pending `.sql` migrations and records them in `schema_migrations`.

### Seed Data

On first run only (when no events exist), the app seeds initial activities and participants from built-in seed data to preserve existing demo behavior.

## Run Locally

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

2. Start the API from the `src` directory:

   ```bash
   uvicorn app:app --reload
   ```

3. Open:

- App: http://localhost:8000/static/index.html
- API docs: http://localhost:8000/docs

## API Compatibility

Existing endpoints are still available:

- `GET /activities`
- `POST /activities/{activity_name}/signup?email=student@mergington.edu`
- `DELETE /activities/{activity_name}/unregister?email=student@mergington.edu`

## Notes

- SQLite file path: `src/school.db`
- Data now persists across restarts.
