"""SQLite DB 관리 - 중복 자료 제거 및 수집 이력 저장."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional


DB_PATH = Path(__file__).parent / "papers.db"


def init_db() -> sqlite3.Connection:
    """DB 초기화 및 테이블 생성."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS papers (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            abstract TEXT,
            authors TEXT,
            url TEXT,
            published_date TEXT,
            relevance_score REAL,
            collected_at TEXT NOT NULL,
            passed_to_agent2 INTEGER DEFAULT 0
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_relevance ON papers(relevance_score)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_collected ON papers(collected_at)")
    conn.commit()
    return conn


def is_duplicate(conn: sqlite3.Connection, paper_id: str) -> bool:
    """이미 수집된 자료인지 확인."""
    row = conn.execute("SELECT 1 FROM papers WHERE id = ?", (paper_id,)).fetchone()
    return row is not None


def save_paper(conn: sqlite3.Connection, paper: dict) -> None:
    """자료 저장."""
    conn.execute(
        """
        INSERT OR IGNORE INTO papers
            (id, source, title, abstract, authors, url, published_date, relevance_score, collected_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            paper["id"],
            paper["source"],
            paper["title"],
            paper.get("abstract", ""),
            json.dumps(paper.get("authors", []), ensure_ascii=False),
            paper.get("url", ""),
            paper.get("published_date", ""),
            paper.get("relevance_score", 0.0),
            datetime.utcnow().isoformat(),
        ),
    )
    conn.commit()


def mark_passed_to_agent2(conn: sqlite3.Connection, paper_ids: list[str]) -> None:
    """Agent#2로 전달된 자료 표시."""
    conn.executemany(
        "UPDATE papers SET passed_to_agent2 = 1 WHERE id = ?",
        [(pid,) for pid in paper_ids],
    )
    conn.commit()


def get_today_stats(conn: sqlite3.Connection) -> dict:
    """오늘 수집 통계 반환."""
    today = datetime.utcnow().date().isoformat()
    rows = conn.execute(
        "SELECT COUNT(*), AVG(relevance_score), MAX(relevance_score) FROM papers WHERE collected_at LIKE ?",
        (f"{today}%",),
    ).fetchone()
    return {
        "total": rows[0] or 0,
        "avg_score": round(rows[1] or 0.0, 3),
        "max_score": round(rows[2] or 0.0, 3),
    }
