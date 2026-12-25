"""
Logs router — GET /api/logs · POST /api/logs/upload
"""

from fastapi import APIRouter, HTTPException, UploadFile, File
from models import LogCorpusEntry
from typing import List
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
import os
import psycopg
from psycopg import sql

router = APIRouter(tags=["Logs"])

def _push_to_supabase(rows, filename):
    database_url = os.environ.get("SUPABASE_DB_URL")
    if not database_url:
        raise RuntimeError("Can't find Supabase Database URL")
    LOG_FIELDS = ["timestamp", "event_id", "source_ip", "user_id", "department",
                  "seniority", "action", "resource", "status", "session_id"]

    insert_rows = []

    for row in rows:
        incomplete_entries = [f for f in LOG_FIELDS if f not in row]
        if incomplete_entries:
            raise HTTPException(
                status_code=400,
                detail=f"File '{filename}' is missing required fields: {incomplete_entries}. Must match chaos engine log format."
            )
        insert_rows.append(tuple(row[f] for f in LOG_FIELDS))

    with psycopg.connect(database_url) as conn:
        with conn.cursor() as cursor:
            # WARNING: This overwrites ALL existing data in Dummy_Data
            # Uploading a file replaces the entire dataset, including chaos engine generated logs.
            cursor.execute('DELETE FROM "Dummy_Data"')
            cursor.executemany(
                """
                INSERT INTO "Dummy_Data" (timestamp, event_id, source_ip, user_id, department,
                    seniority, action, resource, status, session_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                insert_rows,
            )
        conn.commit()

    return len(insert_rows)


@router.get("/logs", response_model=List[LogCorpusEntry])
def get_logs():
    database_url = os.environ.get("SUPABASE_DB_URL")
    if not database_url:
        raise HTTPException(status_code=503, detail="SUPABASE_DB_URL environment variable not set")

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cursor:
                cursor.execute('SELECT * FROM "Dummy_Data"')
                columns = [desc[0] for desc in cursor.description]
                rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {e}")

    return [
        LogCorpusEntry(
            id=str(uuid.uuid4()),
            timestamp=row.get("timestamp", ""),
            log_type="chaos_engine",
            source=row.get("source_ip", "unknown"),
            content=json.dumps(row),
            processed=True,
        )
        for row in rows
    ]


@router.post("/logs/upload")
async def upload_logs(file: UploadFile = File(...)):
    SUPPORTED_TYPES = {"application/json", "text/plain", "text/csv"}
    SUPPORTED_EXTENSIONS = {".json", ".jsonl", ".csv", ".txt", ".log"}
    MAX_SIZE_BYTES = 10 * 1024 * 1024  # 10MB

    file_extension = Path(file.filename or "").suffix.lower()

    if (
        file.content_type not in SUPPORTED_TYPES
        and file_extension not in SUPPORTED_EXTENSIONS
    ):
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type. Supported formats: CSV, JSON, TXT, LOG."
        )

    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not read file: {e}")

    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds the 10MB size limit."
        )

    try:
        text = contents.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=415,
            detail=f"File '{file.filename}' could not be read as text. Supported formats: CSV, JSON, TXT, LOG."
        )

    # Accept JSON array or JSONL (one object per line)
    rows = []
    try:
        # Attempt to read file as JSON array and parse it
        parsed_json_file = json.loads(text)
        rows = parsed_json_file if isinstance(parsed_json_file, list) else [parsed_json_file]
    except json.JSONDecodeError:
        # Attempt to read file as a JSONL
        for line in text.splitlines():
            line = line.strip()
            if line:
                try:
                    rows.append(json.loads(line))
                except json.JSONDecodeError:
                    pass

    if not rows:
        # Not a JSON file
        raise HTTPException(status_code=400, detail="No valid JSON entries found in file.")

    try:
        entries_added = _push_to_supabase(rows, file.filename or "unknown")
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    return {"status": "success", "entries_added": entries_added}