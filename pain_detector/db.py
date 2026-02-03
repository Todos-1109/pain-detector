"""
pain_detector/db.py
SQLite database operations.
"""
import sqlite3
import json
from pathlib import Path
from typing import Optional
from .models import RawSignal, FilteredSignal, PainPoint
from .config import settings


def get_connection() -> sqlite3.Connection:
    """Get database connection, creating db file if needed."""
    settings.db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS raw_signals (
            id TEXT PRIMARY KEY,
            title TEXT,
            text TEXT,
            url TEXT,
            score INTEGER,
            created_utc REAL,
            subreddit TEXT,
            signal_type TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS filtered_signals (
            id TEXT PRIMARY KEY,
            text TEXT,
            url TEXT,
            subreddit TEXT,
            pain_markers TEXT,
            marker_count INTEGER
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pain_points (
            id TEXT PRIMARY KEY,
            who TEXT,
            context TEXT,
            problem TEXT,
            current_solution TEXT,
            intensity TEXT,
            source_id TEXT,
            source_url TEXT,
            source_text TEXT,
            valid INTEGER,
            embedding TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clusters (
            id TEXT PRIMARY KEY,
            representative_id TEXT,
            member_ids TEXT,
            frequency INTEGER
        )
    """)
    
    conn.commit()
    conn.close()


def save_signals(signals: list[RawSignal]) -> int:
    """Save raw signals to database."""
    conn = get_connection()
    cursor = conn.cursor()
    saved = 0
    
    for signal in signals:
        try:
            cursor.execute("""
                INSERT OR IGNORE INTO raw_signals 
                (id, title, text, url, score, created_utc, subreddit, signal_type)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                signal.id, signal.title, signal.text, signal.url,
                signal.score, signal.created_utc, signal.subreddit, signal.signal_type
            ))
            if cursor.rowcount > 0:
                saved += 1
        except sqlite3.Error:
            continue
    
    conn.commit()
    conn.close()
    return saved


def get_signals(subreddit: Optional[str] = None) -> list[RawSignal]:
    """Get raw signals from database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    if subreddit:
        cursor.execute("SELECT * FROM raw_signals WHERE subreddit = ?", (subreddit,))
    else:
        cursor.execute("SELECT * FROM raw_signals")
    
    rows = cursor.fetchall()
    conn.close()
    
    return [RawSignal(**dict(row)) for row in rows]


def save_filtered_signals(signals: list[FilteredSignal]) -> int:
    """Save filtered signals to database."""
    conn = get_connection()
    cursor = conn.cursor()
    saved = 0
    
    for signal in signals:
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO filtered_signals 
                (id, text, url, subreddit, pain_markers, marker_count)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                signal.id, signal.text, signal.url, signal.subreddit,
                json.dumps(signal.pain_markers), signal.marker_count
            ))
            saved += 1
        except sqlite3.Error:
            continue
    
    conn.commit()
    conn.close()
    return saved


def get_filtered_signals() -> list[FilteredSignal]:
    """Get filtered signals from database."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM filtered_signals")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        FilteredSignal(
            id=row["id"],
            text=row["text"],
            url=row["url"],
            subreddit=row["subreddit"],
            pain_markers=json.loads(row["pain_markers"]),
            marker_count=row["marker_count"]
        )
        for row in rows
    ]


def save_pain_points(pains: list[PainPoint], embeddings: Optional[list] = None) -> int:
    """Save extracted pain points to database."""
    conn = get_connection()
    cursor = conn.cursor()
    saved = 0
    
    for i, pain in enumerate(pains):
        try:
            embedding_str = json.dumps(embeddings[i].tolist()) if embeddings and i < len(embeddings) else None
            cursor.execute("""
                INSERT OR REPLACE INTO pain_points 
                (id, who, context, problem, current_solution, intensity, 
                 source_id, source_url, source_text, valid, embedding)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pain.id, pain.who, pain.context, pain.problem, 
                pain.current_solution, pain.intensity, pain.source_id,
                pain.source_url, pain.source_text, int(pain.valid), embedding_str
            ))
            saved += 1
        except sqlite3.Error:
            continue
    
    conn.commit()
    conn.close()
    return saved


def get_pain_points(valid_only: bool = True) -> list[PainPoint]:
    """Get pain points from database."""
    conn = get_connection()
    cursor = conn.cursor()
    
    if valid_only:
        cursor.execute("SELECT * FROM pain_points WHERE valid = 1")
    else:
        cursor.execute("SELECT * FROM pain_points")
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        PainPoint(
            id=row["id"],
            who=row["who"],
            context=row["context"],
            problem=row["problem"],
            current_solution=row["current_solution"],
            intensity=row["intensity"],
            source_id=row["source_id"],
            source_url=row["source_url"],
            source_text=row["source_text"],
            valid=bool(row["valid"])
        )
        for row in rows
    ]


def get_signal_count() -> int:
    """Get total count of raw signals."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM raw_signals")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_filtered_count() -> int:
    """Get total count of filtered signals."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM filtered_signals")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_pain_count() -> int:
    """Get total count of valid pain points."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM pain_points WHERE valid = 1")
    count = cursor.fetchone()[0]
    conn.close()
    return count
