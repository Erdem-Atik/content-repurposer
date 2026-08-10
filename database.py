import sqlite3
import json
from datetime import datetime

DB_PATH = "app.db"

def init_db():
    # Create the history table if it doesn't already exist
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS repurpose_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT NOT NULL,
            youtube_url TEXT NOT NULL,
            response_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def save_repurpose_result(video_id: str, youtube_url: str, response: dict):
    # Persist one repurpose result as a JSON blob, with a timestamp
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO repurpose_history (video_id, youtube_url, response_json, created_at) "
        "VALUES (?, ?, ?, ?)",
        (video_id, youtube_url, json.dumps(response), datetime.utcnow().isoformat())
    )
    conn.commit()
    conn.close()

def get_history(limit: int = 20):
    # Return the most recent repurpose results, newest first
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, video_id, youtube_url, response_json, created_at "
        "FROM repurpose_history ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]