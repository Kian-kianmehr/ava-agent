import json
import sqlite3
from pathlib import Path
from typing import Any

from app.core.config import settings


class JobStore:
    """Small durable SQLite store for job requests, statuses, and completed results."""

    def __init__(self, database_path: str | None = None):
        self.database_path = database_path or settings.database_path
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=15)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS podcast_jobs (
                    job_id TEXT PRIMARY KEY,
                    request_json TEXT NOT NULL,
                    status_json TEXT NOT NULL,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_podcast_jobs_updated "
                "ON podcast_jobs(updated_at)"
            )

    def save(self, job_id: str, request: Any, status: Any, result: Any = None) -> None:
        request_json = request.model_dump_json()
        status_json = status.model_dump_json()
        result_json = result.model_dump_json() if result is not None else None
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO podcast_jobs
                    (job_id, request_json, status_json, result_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    request_json = excluded.request_json,
                    status_json = excluded.status_json,
                    result_json = excluded.result_json,
                    updated_at = excluded.updated_at
                """,
                (
                    job_id,
                    request_json,
                    status_json,
                    result_json,
                    status.created_at.isoformat(),
                    status.updated_at.isoformat(),
                ),
            )

    def load_all(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT job_id, request_json, status_json, result_json "
                "FROM podcast_jobs ORDER BY created_at"
            ).fetchall()
        return [
            {
                "job_id": row["job_id"],
                "request": json.loads(row["request_json"]),
                "status": json.loads(row["status_json"]),
                "result": json.loads(row["result_json"]) if row["result_json"] else None,
            }
            for row in rows
        ]
